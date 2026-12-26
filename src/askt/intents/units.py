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


def propositions(sentence):
    if not re.search(r"\b(?:and|or)\b", sentence, re.I) or re.search(
        r"\b(?:nor|never|not|except|without|only|either|neither)\b|n't\b",
        sentence,
        re.I,
    ):
        yield sentence
        return
    lead, body, tail = split_guard(sentence)
    # A subordinate purpose can itself contain coordinated predicates.
    if tail and re.search(r"\bto\s+\w+.*\b(?:and|or)\b", tail, re.I):
        body += tail
        tail = ""
    if any(c in body for c in '`"()[]'):
        yield sentence
        return
    boundaries = list(_BOUNDARY.finditer(body))
    if not boundaries or len(boundaries) > 32:
        yield sentence
        return
    pieces = _BOUNDARY.split(body)
    if not all(p.strip() for p in pieces):
        yield sentence
        return
    first = _predicate(pieces[0], initial=True)
    if first is None:
        yield sentence
        return
    offset, _ = first
    prefix = lead + body[:offset]
    pieces[0] = pieces[0][offset:]
    clauses = [pieces[0]]
    for boundary, piece in zip(boundaries, pieces[1:]):
        predicate = _predicate(piece)
        if predicate is None:
            # A noun enumeration can end with an ambiguous noun/verb pair.
            # Do not force the final item into a predicate after a noun sibling.
            if len(boundaries) > 1 and boundary.group().startswith(","):
                yield sentence
                return
            clauses[-1] += boundary.group() + piece
            continue
        # Carry a shared direct object over bare coordinated verbs. Do not
        # promote alternative verbs with one object into two obligations.
        if len(clauses[-1].split()) == 1 and clauses[-1].lower() not in {
            "retry",
            "exit",
        }:
            if "or" in boundary.group().lower() or not predicate[1]:
                clauses[-1] += boundary.group() + piece
                continue
            obj = piece.partition(" ")[2].rstrip(".!?")
            if not obj:
                yield sentence
                return
            clauses[-1] += " " + obj
        clauses.append(piece)
    if len(clauses) == 1:
        yield sentence
        return
    for clause in clauses:
        yield prefix + clause + tail


def segment(span):
    value = " ".join(span["text"].split())
    if len(value) > 10000:
        raise ValueError(
            "Text span exceeds 10000 characters, inspect the text checkpoint"
        )
    if span["kind"] in {"heading", "code_block", "fence", "html_block"}:
        yield value
        return
    for sentence in parser()(value).sents:
        yield from propositions(sentence.text.strip())


segment.version = 2
