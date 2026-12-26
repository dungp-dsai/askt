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


def propositions(sentence):
    lead, body, tail = split_guard(sentence)
    if not re.search(r"\s+and\s+", body, re.IGNORECASE) or re.search(
        r"\b(or|nor|never|not|except|without|only)\b|n't\b", body, re.IGNORECASE
    ):
        yield sentence
        return
    # Short coordinated commands can have nominal parses.
    halves = re.split(r"\s+and\s+", body, flags=re.IGNORECASE)
    if len(halves) == 2 and all(
        h.strip() and h.split()[0].lower() in COMMANDS for h in halves
    ):
        if len(halves[0].split()) > 1 or halves[0].lower() in {"retry", "exit"}:
            for half in halves:
                yield lead + half + tail
            return
    doc = parser()(body)
    root = next((t for t in doc if t.dep_ == "ROOT"), None)
    # Imperative fragments often receive nominal parses. A synthetic subject
    # provides syntactic context only and never appears in output.
    prefix = ""
    if root is None or root.pos_ != "VERB":
        prefix = "You must "
        doc = parser()(prefix + body[:1].lower() + body[1:])
        root = next((t for t in doc if t.dep_ == "ROOT"), None)
    if root is None or root.pos_ != "VERB":
        yield sentence
        return
    shared = body[: max(0, root.idx - len(prefix))]
    chunks = []
    start = root.idx
    for token in doc:
        if token.dep_ != "cc" or token.lower_ != "and" or token.i + 1 >= len(doc):
            continue
        verb = doc[token.i + 1]
        if verb.pos_ != "VERB" or verb.dep_ != "conj" or verb not in root.conjuncts:
            continue
        chunk = body[start - len(prefix) : token.idx - len(prefix)].strip(" ,")
        if " " not in chunk:
            # An apparent shared object may instead belong only to the last verb.
            yield sentence
            return
        chunks.append(chunk)
        start = verb.idx
    if not chunks:
        yield sentence
        return
    chunks.append(body[start - len(prefix) :])
    for chunk in chunks:
        yield lead + shared + chunk + tail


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
