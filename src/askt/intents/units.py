"""Sentence-level chunking with anaphora coalescing for intent extraction.

Pipeline grounded in requirements demarcation (Abualhaija et al., EMSE 2020)
and decontextualized sentence units (Choi et al., TACL 2021):
1. Structural & technical noise filtering: exclude headings, code blocks, HTML
   blocks, table headers, metadata scalars, linter/license comments, regexes,
   paths/URLs, and non-prose literals while retaining them in Stage 1 inventory.
2. Markdown inline normalization with raw-offset mapping so emphasis, inline
   code, and links do not fragment sentence boundaries or confuse parsing.
3. Faithful sentence segmentation with abbreviation, technical-dot, inline-code,
   and quote protection — never splitting or rewriting inside a sentence.
4. Anaphora and discourse coalescing: keep adjacent sentences in the same block
   together when a follow-up depends on prior context (unbound 3rd-person
   pronouns/demonstratives with Binding Principle B, discourse cues, or
   diagnostic + remediation pairs), gated by a ClausIE-style predicate check.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

# Short imperatives can be misparsed as noun phrases by small English models.
COMMANDS = frozenset(
    """accept add allow answer ask build cache check clean collect compare compute
configure convert copy create decode decrypt delete deploy describe detect
disable display download edit email emit enable encode encrypt ensure execute
exit export extract fetch filter find format generate get handle import
include index inspect install invoke keep launch list load log match merge
monitor notify open output overwrite package paraphrase parse pass patch pause print
process produce prompt provide publish query quit read record recover redact
redirect refresh register reject relay reload remove render repair replace
report request require reset resolve restore resume retrieve retry return run
save scan schedule search select send serve set show skip sleep sort split
start stop store stream submit summarize support sync tag terminate test
throttle track transform translate trigger trim truncate update upload use
validate verify wait warn watch write""".split()
)

# Non-prose structural block kinds kept in the inventory only.
BLOCKS = frozenset({"heading", "code_block", "fence", "html_block", "field"})

# YAML/JSON keys that carry prose declarations rather than technical metadata.
_PROSE_SCALAR_KEYS = frozenset(
    """behavior behaviors capability capabilities constraint constraints
description goal goals instruction instructions label prompt purpose
requirement requirements rule rules summary task tasks trigger triggers usage
when_to_use""".split()
)

# YAML/JSON keys that hold identity, packaging, or runtime configuration.
_METADATA_SCALAR_KEYS = frozenset(
    """arch author authors bin bugs categories category color commit created
cwd date dependencies devdependencies dir displayname email emoji encoding
engines env exports file files format formula homepage host icon id key
keywords kind lang language license locale main model module name
optionaldependencies os owner package path peerdependencies port provider
publishedat region repository retries schema schema_version scripts slug tags
timeout timestamp type types uid updated uri url uuid version""".split()
)

# Code APIs whose string arguments are technical patterns, queries, or commands.
_TECHNICAL_CALLS = frozenset(
    """call check_call check_output compile decode delete dumps encode
endswith execute executemany fetch findall finditer format fullmatch get
getenv join loads match open patch path popen post put query queryselector
queryselectorall regexp replace request run search split startswith strftime
strptime sub system""".split()
)

_TECHNICAL_KEYWORDS = frozenset(
    """choices classname default dest dtype encoding end file filename flags
fmt format headers href id key metavar method mode name path pattern sep src
style type uri url""".split()
)

_PRAGMA_RE = re.compile(
    r"^(?:"
    r"noqa\b|type:\s*ignore|pyright:|mypy:|pylint:|ruff:|fmt:|isort:|"
    r"pragma:|nosec\b|coverage:|eslint-|@ts-|prettier-ignore|noinspection|"
    r"spdx-license-identifier:|copyright\b|\(c\)|licensed under\b|"
    r"all rights reserved\b|coding[:=]\s*|-\*-"
    r")",
    re.IGNORECASE,
)

_DOCSTRING_SECTION_RE = re.compile(
    r"^\s*(?:args|arguments|parameters|params|returns?|raises|yields|"
    r"attributes|examples?|usage|see also|references)\s*:\s*$",
    re.IGNORECASE,
)

_REGEX_HINT_RE = re.compile(
    r"\\[swdbSWDB]|\(\?:|\(\?[=!<]|\[[a-zA-Z0-9_-]{2,}\][+*?]"
)

_CODE_LINE_RE = re.compile(
    r"^(?:"
    r"(?:from\s+\S+\s+)?import\s+\S+|"
    r"(?:async\s+)?(?:def|class|function)\s+\w+|"
    r"(?:const|let|var)\s+\w+\s*=|"
    r"return\s+[^A-Z]|"
    r"(?:pip3?\s+(?:install|uninstall|freeze|list|check)|"
    r"python3?\s+-m\s+\S+|"
    r"(?:npm|pnpm|yarn)\s+(?:install|i|ci|run|test|build|exec)\b|"
    r"npx\s+\S+|uv\s+(?:pip|run|sync|venv)\b|"
    r"git\s+(?:clone|pull|push|commit|checkout|switch|status|diff|log|add)\b|"
    r"(?:curl|wget)\s+(?:-|https?://)|"
    r"docker\s+(?:run|build|compose|pull|push|exec)\b|"
    r"askt\s+(?:extract|generate|doctor|--version|-V)\b)|"
    r"(?:select|insert\s+into|update|delete\s+from|create\s+table)\s+.+\s+"
    r"(?:from|set|values|where)\b|"
    r"[a-z_][a-z0-9_.]*\s*=\s*['\"\[\{\(\d]"
    r")",
    re.IGNORECASE,
)

_ERROR_FRAGMENT_RE = re.compile(
    r"^(?:invalid|unknown|missing|unexpected|unreadable|unsupported|empty)\b",
    re.IGNORECASE,
)

_URL_OR_PATH_RE = re.compile(
    r"^(?:https?://\S+|mailto:\S+|file://\S+|(?:\.{0,2}/|~/)\S+|"
    r"[a-z0-9_.-]+(?:/[a-z0-9_.-]+)+)$",
    re.IGNORECASE,
)

_ABBREV_END_RE = re.compile(
    r"(?:\b(?:e\.g|i\.e|vs|etc|fig|sec|eq|no|dr|mr|mrs|ms|st|al|approx|"
    r"ref|cf|inc|ltd|corp|dept|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|"
    r"dec)|v?\d+(?:\.\d+)+)\.$",
    re.IGNORECASE,
)

_TECHNICAL_DOT_RE = re.compile(
    r"(?:\.[a-z0-9]{1,5}|\b[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*)$",
    re.IGNORECASE,
)

_LEADING_GUARD_RE = re.compile(
    r"^((?:if|when|whenever|unless|while|after|before|once|where)\b.+?,\s+)(.+)$",
    re.IGNORECASE,
)

_TRAILING_GUARD_RE = re.compile(
    r"\s+(?:if|when|whenever|unless|while|after|before|once)\s+.+$",
    re.IGNORECASE,
)

_CONTINUATION_RE = re.compile(
    r"^(?:"
    r"otherwise|instead|therefore|thus|hence|consequently|accordingly|"
    r"alternatively|furthermore|moreover|in\s+addition|in\s+that\s+case|"
    r"in\s+such\s+cases?|if\s+so|if\s+not|for\s+this\s+reason|as\s+a\s+result|"
    r"then"
    r")(?:\s*,|\s+\S)",
    re.IGNORECASE,
)

_DUMMY_IT_RE = re.compile(
    r"^it\s+(?:is|was|may\s+be|might\s+be|must\s+be|should\s+be|would\s+be|"
    r"can\s+be)\s+(?:not\s+)?(?:\S+\s+){1,3}(?:to\s+\w|that\s+\w)",
    re.IGNORECASE,
)

_DIAGNOSTIC_LEAD_RE = re.compile(
    r"^(?:error|warning|warn|fatal|failed|failure)\s*:",
    re.IGNORECASE,
)

_ANAPHORIC_PRONOUNS = frozenset(
    {"it", "its", "itself", "they", "them", "their", "theirs", "themselves"}
)

_DEMONSTRATIVES = frozenset({"this", "that", "these", "those"})

_SELF_REFERENTIAL_HEADS = frozenset(
    {"skill", "agent", "assistant", "repository", "repo", "project", "document", "guide", "section"}
)

_MAX_COALESCED_SENTS = 3
_MAX_COALESCED_CHARS = 400


@lru_cache(maxsize=1)
def parser():
    import en_core_web_sm

    return en_core_web_sm.load(disable=["ner"])


@lru_cache(maxsize=1)
def verb_lemmas():
    """Check lexical plausibility before forcing a fragment into a verb slot."""
    lookup = parser().get_pipe("lemmatizer").lookups
    return frozenset(lookup.get_table("lemma_index", {}).get("verb", ()))


@lru_cache(maxsize=1)
def _markdown():
    from markdown_it import MarkdownIt

    return MarkdownIt()


def split_guard(text: str) -> tuple[str, str, str]:
    leading = _LEADING_GUARD_RE.match(text)
    if leading:
        return leading[1], leading[2], ""
    trailing = _TRAILING_GUARD_RE.search(text)
    if trailing:
        return "", text[: trailing.start()], trailing[0]
    return "", text, ""


def _strip_parens(text: str) -> str:
    return re.sub(r"\([^)]*\)", "", text).strip()


def _is_prose_like(text: str) -> bool:
    """Reject technical literals, code snippets, regexes, URLs, and word lists."""
    stripped = text.strip()
    if not stripped:
        return False
    # Placeholder-only templates like "{...}: {...}".
    without_placeholders = re.sub(r"\{\.\.\.\}", "", stripped)
    words = re.findall(r"[A-Za-z][A-Za-z0-9'’-]*", without_placeholders)
    alpha_words = [w for w in words if any(c.isalpha() for c in w)]
    if len(alpha_words) < 2:
        return False
    if stripped.endswith(":"):
        return False
    if _URL_OR_PATH_RE.match(stripped):
        return False
    if _REGEX_HINT_RE.search(stripped):
        return False
    if _CODE_LINE_RE.match(stripped):
        return False
    if any(tok in stripped for tok in ("===", "!==", "=>", "&&", "||", "```")):
        return False
    # Reject bare CLI flag sequences like "--quiet -v --output file".
    tokens = stripped.split()
    if tokens and all(t.startswith("-") for t in tokens[:2]):
        return False
    # Require prose character ratio (avoid symbol/digit/escape-heavy strings).
    non_space = [c for c in without_placeholders if not c.isspace()]
    if not non_space:
        return False
    prose_chars = sum(
        1 for c in non_space if c.isalpha() or c in ".,!?;:'\"-–—()/"
    )
    if prose_chars / len(non_space) < 0.6:
        return False
    # Reject unpunctuated space-separated word lists (e.g. lexicons, CSS classes).
    if len(tokens) >= 12 and not any(ch in stripped for ch in ".,!?;:"):
        func_words = {
            "a", "an", "the", "to", "of", "in", "on", "for", "with", "from",
            "by", "as", "at", "is", "are", "be", "must", "should", "shall",
            "can", "will", "not", "if", "when", "and", "or", "that", "this",
        }
        if not any(t.lower() in func_words for t in tokens):
            return False
    return True


def _has_clause_predicate(sentence: str) -> bool:
    """ClausIE-style gate: a sentence candidate must carry a verbal predicate."""
    core = _strip_parens(sentence)
    if not core:
        return False
    # Strip discourse lead-in label like "Note: Always validate..."
    core_no_label = re.sub(
        r"^(?:note|tip|warning|important|caution)\s*:\s+",
        "",
        core,
        flags=re.IGNORECASE,
    )
    doc = parser()(core_no_label)
    if not doc:
        return False
    has_aux_predicate = any(
        t.pos_ == "AUX"
        and (
            t.dep_ == "ROOT"
            or any(
                c.dep_ in {"acomp", "attr", "oprd", "prep", "advmod", "xcomp", "ccomp"}
                for c in t.children
            )
            or t.head.pos_ in {"VERB", "ADJ", "NOUN", "PROPN"}
        )
        for t in doc
    )
    if has_aux_predicate:
        return True
    # Bare error labels like "Invalid units row" or "Missing {...} checkpoint".
    if _ERROR_FRAGMENT_RE.match(core_no_label):
        return any(
            t.pos_ == "VERB"
            and t.tag_ in {"VBZ", "VBP", "VBD"}
            and any(c.dep_ in {"nsubj", "nsubjpass", "expl"} and c.i < t.i for c in t.children)
            and any(c.dep_ in {"dobj", "prep", "xcomp", "ccomp", "acomp"} for c in t.children)
            for t in doc
        )
    for t in doc:
        if t.pos_ != "VERB" or t.dep_ in {"amod", "compound"}:
            continue
        # Bare gerunds ("Missing checkpoint", "Running tests") need an auxiliary.
        if t.tag_ == "VBG":
            if any(c.pos_ == "AUX" for c in t.children):
                return True
            continue
        # Past-tense / past-participle forms without a preceding subject or AUX
        # are prenominal modifiers ("saved llm.json", "expected outcomes").
        if t.tag_ in {"VBD", "VBN"}:
            has_subj = any(
                c.dep_ in {"nsubj", "nsubjpass", "expl"} and c.i < t.i
                for c in t.children
            )
            has_aux = any(c.pos_ == "AUX" for c in t.children)
            if has_subj or has_aux:
                return True
            continue
        # Skip hyphenated noun/adjective compounds misparsed as verbs.
        if t.i + 1 < len(doc) and doc[t.i + 1].text == "-":
            continue
        return True
    # Imperative / capability recovery for short commands misparsed as noun phrases
    # (e.g. "Fetch YouTube metadata", "Install tool", "Error: ... Set API_KEY.").
    for sent in doc.sents:
        if len(sent) < 2:
            continue
        first = sent[0]
        if not (first.is_alpha and not first.is_upper and sent[1].text != "-"):
            continue
        lower = first.lower_
        if lower in COMMANDS:
            return True
        sent_text = sent.text.strip()
        if first.lemma_.lower() in COMMANDS and first.tag_ == "NNS":
            trial = parser()(
                "This skill " + sent_text[:1].lower() + sent_text[1:]
            )
            if len(trial) >= 4 and trial[2].tag_ == "VBZ" and any(
                t.dep_ in {"dobj", "pobj", "acomp", "advmod", "xcomp", "ccomp"}
                for t in trial[3:]
            ):
                return True
        if (
            first.tag_ not in {"DT", "PRP", "PRP$", "IN", "CC", "JJ", "JJR", "JJS", "NNS"}
            and lower in verb_lemmas()
        ):
            trial = parser()("You must " + sent_text[:1].lower() + sent_text[1:])
            if len(trial) >= 4 and trial[2].tag_ == "VB" and any(
                t.dep_ in {"dobj", "pobj", "acomp", "advmod", "xcomp", "ccomp"}
                for t in trial[3:]
            ):
                return True
    return False


def _is_candidate_span(span: dict) -> bool:
    """Keep structural blocks, metadata, and technical literals in inventory only."""
    kind = span.get("kind", "")
    value = span.get("text", "")
    if not value.strip():
        return False
    if kind in BLOCKS:
        return False
    if kind == "inline" and span.get("role") == "table_header":
        return False
    if kind == "comment":
        if span.get("line") == 1 and value.startswith("!/"):
            return False
        first_line = value.splitlines()[0].strip()
        if _PRAGMA_RE.match(first_line):
            return False
        return True
    if kind == "scalar":
        path = span.get("path") or []
        keys = [k for k in path if isinstance(k, str)]
        if keys:
            lower_keys = [k.casefold() for k in keys]
            leaf = lower_keys[-1]
            if leaf not in _PROSE_SCALAR_KEYS:
                if leaf in _METADATA_SCALAR_KEYS:
                    return False
                if any(
                    k in {
                        "dependencies",
                        "devdependencies",
                        "peerdependencies",
                        "optionaldependencies",
                        "scripts",
                        "engines",
                        "requires",
                        "exports",
                    }
                    for k in lower_keys
                ):
                    return False
            if (
                "install" in lower_keys
                and leaf in {"id", "kind", "bins", "package", "formula", "os", "arch"}
                and span.get("has_label")
            ):
                return False
        if " " not in value.strip():
            return False
        return True
    if kind in {"string", "template_string"}:
        syntax = span.get("syntax", "")
        if syntax == "jsx_attribute":
            return False
        if syntax in {"list", "array"} and value.startswith("-"):
            return False
        keyword = (span.get("keyword") or "").casefold()
        if keyword in _TECHNICAL_KEYWORDS:
            return False
        call = (span.get("call") or "").split(".")[-1].casefold()
        if call in _TECHNICAL_CALLS:
            return False
        if " " not in value.strip():
            return False
        return True
    return True


def _normalize_markdown(
    raw: str,
) -> tuple[str, list[int], list[tuple[int, int]]] | None:
    """Strip inline Markdown markup while tracking exact raw character offsets.

    Returns ``(clean, char_map, code_ranges)`` or ``None`` when the span is
    purely non-prose (a bare link/TOC entry, standalone inline code, or badges).
    """
    parsed = _markdown().parseInline(raw, {})
    children = parsed[0].children if parsed and parsed[0].children else []
    if not children:
        return raw, list(range(len(raw))), []

    # Detect pure non-prose inline spans (pure code, pure link/TOC, pure badges).
    meaningful = [
        t
        for t in children
        if t.type
        not in {
            "softbreak",
            "hardbreak",
            "strong_open",
            "strong_close",
            "em_open",
            "em_close",
            "s_open",
            "s_close",
        }
        and not (t.type == "text" and not t.content.strip())
    ]
    if not meaningful:
        return None
    if all(t.type == "code_inline" for t in meaningful):
        return None
    if all(t.type == "image" for t in meaningful):
        return None
    # A standalone link (e.g. TOC item "[Install](#install)" or badge link).
    if meaningful[0].type == "link_open" and meaningful[-1].type == "link_close":
        depth = 0
        single_link = True
        for i, tok in enumerate(meaningful):
            if tok.type == "link_open":
                depth += 1
            elif tok.type == "link_close":
                depth -= 1
                if depth == 0 and i < len(meaningful) - 1:
                    single_link = False
                    break
        if single_link:
            return None

    out_chars: list[str] = []
    char_map: list[int] = []
    code_ranges: list[tuple[int, int]] = []
    cursor = 0
    raw_len = len(raw)

    def append_piece(piece: str, *, search: bool = True, is_code: bool = False) -> None:
        nonlocal cursor
        if not piece:
            return
        start_pos = len(out_chars)
        if search:
            idx = raw.find(piece, cursor)
            if idx != -1:
                for offset, ch in enumerate(piece):
                    out_chars.append(ch)
                    char_map.append(idx + offset)
                cursor = idx + len(piece)
                if is_code:
                    code_ranges.append((start_pos, len(out_chars)))
                return
        anchor = min(cursor, raw_len - 1) if raw_len else 0
        for ch in piece:
            out_chars.append(ch)
            char_map.append(anchor)
        if is_code:
            code_ranges.append((start_pos, len(out_chars)))

    for tok in children:
        if tok.type == "text":
            append_piece(tok.content, search=True)
        elif tok.type == "code_inline":
            append_piece(tok.content, search=True, is_code=True)
        elif tok.type == "softbreak":
            append_piece(" ", search=False)
        elif tok.type == "hardbreak":
            append_piece("\n", search=False)
        elif tok.type == "html_inline":
            if re.match(r"^<br\s*/?>$", tok.content, re.IGNORECASE):
                append_piece("\n", search=False)
        elif tok.type == "image":
            alt_pos = raw.find("![", cursor)
            if alt_pos != -1:
                close_pos = raw.find(")", alt_pos)
                if close_pos != -1:
                    cursor = close_pos + 1

    clean = "".join(out_chars)
    checkbox = re.match(r"^\[[ xX]\]\s+", clean)
    if checkbox:
        shift = checkbox.end()
        clean = clean[shift:]
        char_map = char_map[shift:]
        code_ranges = [
            (max(0, a - shift), b - shift)
            for a, b in code_ranges
            if b > shift
        ]
    if not clean.strip():
        return None
    return clean, char_map, code_ranges


def _normalize_plain(
    raw: str, *, is_docstring: bool = False
) -> list[tuple[str, list[int], list[tuple[int, int]]]]:
    """Split multi-line plain/code text into clean paragraphs with offset maps."""
    paragraphs: list[tuple[str, list[int], list[tuple[int, int]]]] = []
    lines = raw.splitlines(keepends=True)
    buf_chars: list[str] = []
    buf_map: list[int] = []
    offset = 0
    in_ignored_section = False

    def flush() -> None:
        if buf_chars:
            text = "".join(buf_chars)
            if text.strip():
                paragraphs.append((text, list(buf_map), []))
            buf_chars.clear()
            buf_map.clear()

    for line in lines:
        stripped = line.strip()
        line_start = offset
        offset += len(line)
        if not stripped:
            flush()
            continue
        if is_docstring and _DOCSTRING_SECTION_RE.match(stripped):
            flush()
            in_ignored_section = True
            continue
        if is_docstring and in_ignored_section:
            continue
        if stripped.startswith(">>>"):
            flush()
            continue
        leading_ws = len(line) - len(line.lstrip())
        content = stripped
        if buf_chars:
            buf_chars.append(" ")
            buf_map.append(min(line_start + leading_ws, len(raw) - 1))
        for i, ch in enumerate(content):
            buf_chars.append(ch)
            buf_map.append(line_start + leading_ws + i)
    flush()
    return paragraphs


def _map_slice(char_map: list[int], start: int, end: int, raw_len: int) -> tuple[int, int]:
    """Map a half-open slice in normalized text back to valid raw offsets."""
    if not char_map or start >= end:
        return 0, max(1, raw_len)
    s_idx = min(max(start, 0), len(char_map) - 1)
    e_idx = min(max(end - 1, s_idx), len(char_map) - 1)
    raw_start = char_map[s_idx]
    raw_end = min(raw_len, max(raw_start + 1, char_map[e_idx] + 1))
    return raw_start, raw_end


def _inside_ranges(pos: int, ranges: list[tuple[int, int]]) -> bool:
    return any(a < pos < b for a, b in ranges)


def _split_sentences(
    clean: str, code_ranges: list[tuple[int, int]] = ()
) -> list[tuple[int, int, str]]:
    """Segment normalized prose into ``(start, end, clean_sentence)`` tuples."""
    protected = list(code_ranges) + [
        (m.start(), m.end())
        for m in re.finditer(r'"[^"\n]{1,160}"|“[^”\n]{1,160}”', clean)
    ]
    spans: list[tuple[int, int, str]] = []
    for segment_match in re.finditer(r"[^\n]+", clean):
        seg_start = segment_match.start()
        seg_text = segment_match.group()
        doc = parser()(seg_text)
        merged: list[tuple[int, int]] = []
        for sent in doc.sents:
            raw_s = sent.text
            if not raw_s.strip():
                continue
            lead = len(raw_s) - len(raw_s.lstrip())
            trail = len(raw_s) - len(raw_s.rstrip())
            a = seg_start + sent.start_char + lead
            b = seg_start + sent.end_char - trail
            if merged:
                prev_a, prev_b = merged[-1]
                prev_txt = clean[prev_a:prev_b]
                next_first = clean[a : a + 1]
                # Never split inside an inline code or quoted span.
                if _inside_ranges(prev_b, protected) or _inside_ranges(a, protected):
                    merged[-1] = (prev_a, b)
                    continue
                if _ABBREV_END_RE.search(prev_txt) or (
                    _TECHNICAL_DOT_RE.search(prev_txt) and next_first.islower()
                ):
                    merged[-1] = (prev_a, b)
                    continue
                # Never split mid-sentence when there is no terminal punctuation
                # and the continuation starts with a lowercase word.
                if next_first.islower() and prev_txt[-1:] not in ".!?;:":
                    merged[-1] = (prev_a, b)
                    continue
            merged.append((a, b))

        # Recover sentence breaks right after path-ending periods like "skills/. Prefer...".
        refined: list[tuple[int, int]] = []
        for a, b in merged:
            text = clean[a:b]
            slash_breaks = [
                m
                for m in re.finditer(r"/\.\s+(?=[A-Z])", text)
                if not _inside_ranges(a + m.start() + 2, protected)
            ]
            if slash_breaks:
                pos = 0
                for m in slash_breaks:
                    cut = m.start() + 2
                    refined.append((a + pos, a + cut))
                    pos = m.end()
                if pos < len(text):
                    refined.append((a + pos, b))
            else:
                refined.append((a, b))

        seg_spans = [(a, b, clean[a:b]) for a, b in refined]
        spans.extend(_coalesce_sentences(clean, seg_spans))
    return spans


def _governing_verb(tok):
    """Walk up the dependency tree to the nearest governing verbal head."""
    cur = tok.head
    visited = {tok.i}
    while cur.i not in visited:
        if cur.pos_ in {"VERB", "AUX"}:
            return cur
        visited.add(cur.i)
        cur = cur.head
    return None


def _needs_prior_context(sentence: str, prev_sentence: str) -> bool:
    """Return True when ``sentence`` depends on ``prev_sentence`` to stand alone.

    Detects (1) discourse continuation cues ('Otherwise', 'Instead', 'Then'),
    (2) diagnostic lead-in + short remediation ('Error: ... Please install ...'),
    and (3) unbound referential 3rd-person pronouns or demonstratives
    ('it', 'they', 'them', 'this', 'that', etc.) with no valid intra-sentence
    antecedent (enforcing Binding Principle B for non-reflexive object pronouns).
    """
    stripped = sentence.strip()
    if not stripped:
        return False
    if _CONTINUATION_RE.match(stripped):
        return True
    if _DIAGNOSTIC_LEAD_RE.match(prev_sentence.strip()) and len(stripped.split()) <= 15:
        return True

    doc = parser()(stripped)
    if not doc:
        return False

    preceding_nominals: list = []
    dummy_it = bool(_DUMMY_IT_RE.match(stripped))
    prev_lemmas: set[str] | None = None

    def has_valid_antecedent(tok) -> bool:
        if not preceding_nominals:
            return False
        # Binding Principle B: a non-reflexive object/oblique pronoun ('it', 'them',
        # 'this', 'that', etc.) cannot corefer with the subject of its own clause
        # ("The agent summarizes it.", "The agent must not skip that.").
        if tok.lower_ in ({"it", "them"} | _DEMONSTRATIVES) and tok.dep_ in {
            "dobj",
            "iobj",
            "pobj",
            "attr",
            "oprd",
        }:
            gov = _governing_verb(tok)
            if gov is not None:
                return any(
                    not (
                        n.dep_ in {"nsubj", "nsubjpass"}
                        and _governing_verb(n) == gov
                    )
                    for n in preceding_nominals
                )
        return True

    for tok in doc:
        low = tok.lower_
        if low in _ANAPHORIC_PRONOUNS and tok.pos_ == "PRON":
            if tok.dep_ == "expl":
                continue
            if dummy_it and tok.i == 0 and low == "it":
                continue
            if not has_valid_antecedent(tok):
                return True
        elif low in _DEMONSTRATIVES:
            # Bare demonstrative pronoun ("Do not do that.", "This requires ...").
            if tok.pos_ == "PRON" and tok.tag_ == "DT" and tok.dep_ != "mark":
                if not has_valid_antecedent(tok):
                    return True
            # Demonstrative determiner ("This flag...", "Do not edit this file.").
            elif tok.pos_ == "DET" and tok.dep_ == "det":
                head_lemma = tok.head.lemma_.lower()
                if head_lemma not in _SELF_REFERENTIAL_HEADS:
                    if tok.i == 0:
                        return True
                    if not preceding_nominals:
                        if prev_lemmas is None:
                            prev_lemmas = {
                                t.lemma_.lower()
                                for t in parser()(prev_sentence)
                                if t.pos_ in {"NOUN", "PROPN"}
                            }
                        if head_lemma in prev_lemmas:
                            return True

        # Track genuine intra-sentence nominal antecedents (ignoring imperative
        # verbs at index 0 that small models sometimes mistag as PROPN/NOUN).
        if tok.pos_ in {"NOUN", "PROPN"} and not (
            tok.i == 0 and low in COMMANDS
        ):
            preceding_nominals.append(tok)
    return False


def _coalesce_sentences(
    clean: str, seg_spans: list[tuple[int, int, str]]
) -> list[tuple[int, int, str]]:
    """Coalesce adjacent anaphoric or discourse-dependent sentences within a block."""
    if len(seg_spans) <= 1:
        return seg_spans
    groups: list[list] = []
    for a, b, text in seg_spans:
        if groups:
            prev_a, _, prev_text, count = groups[-1]
            if (
                count < _MAX_COALESCED_SENTS
                and (b - prev_a) <= _MAX_COALESCED_CHARS
                and _needs_prior_context(text, prev_text)
            ):
                groups[-1][1] = b
                groups[-1][2] = clean[prev_a:b].strip()
                groups[-1][3] = count + 1
                continue
        groups.append([a, b, text, 1])
    return [(a, b, text) for a, b, text, _ in groups]


def sentences(span: dict):
    """Yield ``(start, end)`` sentence offsets in ``span['text']`` for candidates."""
    value = span["text"]
    if len(value) > 10000:
        raise ValueError(
            "Text span exceeds 10000 characters, inspect the text checkpoint"
        )
    if not _is_candidate_span(span):
        return
    for clean, char_map, code_ranges in _normalized_blocks(span):
        for s_start, s_end, sent_text in _split_sentences(clean, code_ranges):
            if not _is_prose_like(sent_text) or not _has_clause_predicate(sent_text):
                continue
            yield _map_slice(char_map, s_start, s_end, len(value))


def _normalized_blocks(
    span: dict,
) -> list[tuple[str, list[int], list[tuple[int, int]]]]:
    value = span["text"]
    if span.get("kind") == "inline":
        norm = _normalize_markdown(value)
        return [norm] if norm is not None else []
    is_docstring = (
        span.get("role") == "docstring"
        or span.get("syntax") == "expression_statement"
    )
    return _normalize_plain(value, is_docstring=is_docstring)


def segment(span: dict):
    """Segment a Stage 1 text span into clean sentence-level intent candidates."""
    value = span["text"]
    if len(value) > 10000:
        raise ValueError(
            "Text span exceeds 10000 characters, inspect the text checkpoint"
        )
    if not _is_candidate_span(span):
        return
    raw_len = len(value)
    for clean, char_map, code_ranges in _normalized_blocks(span):
        for s_start, s_end, sent_text in _split_sentences(clean, code_ranges):
            if not _is_prose_like(sent_text) or not _has_clause_predicate(sent_text):
                continue
            raw_start, raw_end = _map_slice(char_map, s_start, s_end, raw_len)
            yield {
                "sentence": [raw_start, raw_end],
                "target": [raw_start, raw_end],
                "text": sent_text,
            }


_QUOTE_DASH_TABLE = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
    }
)


def normalize_key(text: str) -> str:
    """Canonical string key for exact-candidate deduplication."""
    norm = unicodedata.normalize("NFKC", text).translate(_QUOTE_DASH_TABLE)
    norm = " ".join(norm.split()).casefold()
    return norm.rstrip(".!;,:")


def deduplicate_units(report: dict, units: list[dict]) -> list[dict]:
    """Drop exact duplicate candidate units while preserving first-seen order."""
    seen: set[str] = set()
    unique: list[dict] = []
    for unit in units:
        key = normalize_key(render_unit(report, unit))
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(unit)
    return unique


def render_unit(report: dict, unit: dict) -> str:
    """Return the self-contained sentence text for classification and reporting."""
    if "text" in unit:
        return unit["text"]
    span = report["text"][unit["span"]]
    text = span["text"]
    start, end = unit["sentence"]
    a, b = unit["target"]
    if (a, b) != (start, end):
        return f"{text[start:a]}⟦{text[a:b]}⟧{text[b:end]}"
    if span.get("path") and not any(c.isspace() for c in text):
        return ".".join(map(str, span["path"])) + " = " + text
    return text[start:end]


segment.version = 6
