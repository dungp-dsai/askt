"""English dependency-based clause segmentation with conservative coordination rules."""

import re
from functools import lru_cache

# Short commands can be parsed as noun phrases. Keep the fallback explicit.
COMMANDS = set(
    """accept add allow answer ask build check convert create delete email display
download ensure exit export extract fetch generate handle import include keep list
load notify paraphrase parse preserve print process provide read reject remove report request
retrieve retry return run save send show store summarize translate update use
validate verify watch write""".split()
)


@lru_cache(maxsize=1)
def parser():
    import en_core_web_sm

    return en_core_web_sm.load(disable=["ner"])


def split_guard(text):
    leading = re.match(
        r"((?:if|when|unless|while|after|before|once)\b.+?,\s+)(.+)",
        text,
        re.IGNORECASE,
    )
    if leading:
        return leading[1], leading[2], ""
    trailing = re.search(
        r"\s+(?:if|when|unless|while|after|before)\s+.+$", text, re.IGNORECASE
    )
    if trailing:
        return "", text[: trailing.start()], trailing[0]
    return "", text, ""


# Boundaries are candidates only. Verify that they introduce new predicates.
_BOUNDARY = re.compile(r",\s+(?:(?:and|or)\s+)?|\s+(?:and|or)\s+", re.IGNORECASE)


@lru_cache(maxsize=1)
def verb_lemmas():
    """Check lexical plausibility before forcing a fragment into a verb slot."""
    lookup = parser().get_pipe("lemmatizer").lookups
    return frozenset(lookup.get_table("lemma_index", {}).get("verb", ()))


def _predicate(phrase, *, initial=False):
    """Return the predicate offset and whether it takes an explicit object."""
    doc = parser()(phrase)
    if not doc:
        return None
    # Prefer the innermost infinitive over its governing verb (shared context).
    verbs = [
        t
        for t in doc
        if t.pos_ == "VERB" and t.dep_ in {"ROOT", "xcomp", "advcl", "ccomp", "relcl"}
    ]
    if initial and verbs:
        infinitives = [v for v in verbs if v.i and doc[v.i - 1].tag_ == "TO"]
        verb = infinitives[-1] if infinitives else verbs[0]
        if verb.i and doc[0].lower_ in COMMANDS and not infinitives:
            verb = doc[0]
    elif doc[0].pos_ == "VERB":
        verb = doc[0]
    elif doc[0].lower_ in COMMANDS:
        verb = doc[0]
    else:
        # A constrained reparse recovers nominal readings of short commands.
        # Require grammatical evidence before accepting an unfamiliar verb.
        if not initial and doc[0].lower_ not in verb_lemmas():
            return None
        if (
            not doc[0].is_alpha
            or doc[0].is_upper
            or len(doc) < 2
            or doc[0].tag_ in {"DT", "PRP", "IN", "CC", "NNS"}
        ):
            return None
        trial = parser()("You must " + phrase[:1].lower() + phrase[1:])
        if trial[2].tag_ != "VB" or not any(t.dep_ == "dobj" for t in trial):
            return None
        verb = doc[0]
    return verb.idx, any(t.dep_ == "dobj" for t in doc[verb.i + 1 :])


def _ranges(text, boundaries):
    starts = [0, *(m.end() for m in boundaries)]
    ends = [*(m.start() for m in boundaries), len(text)]
    return list(zip(starts, ends, strict=True))


def _purposes(body):
    match = re.fullmatch(
        r"(?:(.+?)\s+to\s+)?(?:enable|support|allow|facilitate)\s+(.+)", body, re.I
    )
    if not match:
        return None
    goals = match[2]
    items = _ranges(goals, list(_BOUNDARY.finditer(goals)))
    if len(items) < 2 or not all(
        re.fullmatch(r"[\w -]+", goals[a:b]) for a, b in items
    ):
        return None
    if any(t.pos_ in {"VERB", "AUX"} and t.tag_ != "VBG" for t in parser()(goals)):
        return None
    # The governing action occurs only once. Each purpose points into its list.
    main = [match.span(1)] if match[1] else []
    return main + [(match.start(2) + a, match.start(2) + b) for a, b in items]


def _actions(body):
    boundaries = list(_BOUNDARY.finditer(body))
    if not boundaries or len(boundaries) > 32:
        return None
    ranges = _ranges(body, boundaries)
    if any(not body[a:b].strip() for a, b in ranges):
        return None
    doc = parser()(body)
    first = _predicate(body[: ranges[0][1]], initial=True)
    # A single imperative may look adjectival without its coordinated verb.
    if (
        first is None
        and doc[0].pos_ == "VERB"
        and doc[0].idx + len(doc[0]) == ranges[0][1]
    ):
        first = (doc[0].idx, False)
    if first is None:
        return None
    # A noun compound can look imperative in isolation.
    nominal_starts = {
        t.idx
        for t in doc
        if len(boundaries) == 1
        and (
            (
                t.dep_ == "compound"
                and t.head.dep_ == "conj"
                and t.head.pos_ in {"NOUN", "PROPN"}
            )
            or (t.dep_ == "conj" and t.pos_ == "NOUN" and t.head.tag_ == "VBZ")
        )
    }
    result = [(first[0], ranges[0][1])]
    for a, b in ranges[1:]:
        predicate = _predicate(body[a:b])
        if a in nominal_starts or predicate is None:
            return None
        result.append((a, b))
    # For "open and inspect the file", both targets share the trailing object.
    initial = body[slice(*result[0])]
    if (
        len(initial.split()) == 1
        and initial.lower() not in {"retry", "exit"}
        and predicate[1]
    ):
        a, b = result[-1]
        result[-1] = (a, a + len(body[a:b].split()[0]))
    return result


def targets(sentence):
    """Return half-open focus ranges. All qualifiers stay in the parent."""
    whole = [(0, len(sentence))]
    if not re.search(r"\b(?:and|or)\b", sentence, re.I) or re.search(
        r"\b(?:nor|never|not|except|without|only|either|neither)\b|n't\b",
        sentence,
        re.I,
    ):
        return whole
    lead, body, tail = split_guard(sentence)
    if (
        tail
        and body.lower() == "use"
        and re.search(r"\bto\s+\w+.*\b(?:and|or)\b", tail, re.I)
    ):
        body += tail
    body = body.rstrip(".!?").rstrip()
    if any(c in body for c in '`"()[]'):
        return whole
    parts = _purposes(body) or _actions(body)
    if not parts:
        return whole
    return [(len(lead) + a, len(lead) + b) for a, b in parts]


def _candidate(span, value):
    """Keep structural tokens in the inventory, outside the proposition stream."""
    kind = span["kind"]
    if kind == "comment" and span.get("line") == 1 and value.startswith("!/"):
        return None
    if kind == "field":
        return None
    if kind == "scalar" and span.get("path"):
        keys = [k for k in span["path"] if isinstance(k, str)]
        if not keys:
            return value
        field = keys[-1].casefold()
        if [k.casefold() for k in keys[-2:]] == ["requires", "bins"]:
            return value
        if field in {
            "name",
            "author",
            "version",
            "owner",
            "slug",
            "displayname",
            "publishedat",
            "commit",
            "emoji",
        }:
            return None
        if (
            "install" in keys
            and field in {"id", "kind", "bins", "package", "formula"}
            and span.get("has_label")
        ):
            return None
    if kind in {"string", "template_string"}:
        call = span.get("call", "").split(".")[-1]
        if span.get("syntax") in {"list", "array"} and value.startswith("-"):
            return None
        if (
            " " not in value
            and span.get("syntax") != "expression_statement"
            and call not in {"print", "log", "warn", "error", "alert", "info"}
        ):
            return None
    return value


def sentences(span):
    """Return source offsets without flattening whitespace or rewriting text."""
    value = span["text"]
    if len(value) > 10000:
        raise ValueError(
            "Text span exceeds 10000 characters, inspect the text checkpoint"
        )
    if not _candidate(span, value):
        return
    if span["kind"] in BLOCKS:
        yield 0, len(value)
        return
    for sent in parser()(value).sents:
        if sent.text.strip():
            yield (
                sent.start_char + len(sent.text) - len(sent.text.lstrip()),
                sent.start_char + len(sent.text.rstrip()),
            )


BLOCKS = {"heading", "code_block", "fence", "html_block"}


def segment(span):
    for start, end in sentences(span):
        text = span["text"][start:end]
        ranges = [(0, len(text))] if span["kind"] in BLOCKS else targets(text)
        for a, b in ranges:
            yield {"sentence": [start, end], "target": [start + a, start + b]}


def render_unit(report, unit):
    """Render context for string-based consumers only, never for storage in units."""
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


segment.version = 4
