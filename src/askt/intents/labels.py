"""Binary English requirements identification baseline."""

import re

from .units import COMMANDS, parser, split_guard


def classify(text, kind):
    if kind in {"heading", "code_block", "fence", "html_block"}:
        return False, "structural"
    _, body, _ = split_guard(text)
    if body.endswith("?"):
        return False, "question"
    if re.match(r"^(?:please\s+)?(?:do not|don't|never)\s+", body, re.IGNORECASE):
        return True, "prohibition"
    if re.search(
        r"\b(?:must|shall|should|required to|may not)\s+\w", body, re.IGNORECASE
    ):
        return True, "normative"
    doc = parser()(body)
    if not doc:
        return False, "empty"
    if re.match(
        r"^(?:the |this )?(?:agent|skill|tool|service|system|assistant|command)\s+",
        body,
        re.IGNORECASE,
    ) and any(
        t.tag_ in {"VBZ", "VBP", "MD"}
        and t.lemma_ not in {"be", "have"}
        and t.dep_ in {"ROOT", "aux"}
        for t in doc
    ):
        return True, "capability"
    if len([t for t in doc if not t.is_punct]) == 1 and doc[0].lower_ not in COMMANDS:
        return False, "isolated-token"
    if doc[0].dep_ == "ROOT" and doc[0].tag_ == "VB":
        return True, "imperative"
    if doc[0].lower_ in COMMANDS and not any(
        t.tag_ in {"VBD", "VBN"} and t.dep_ == "ROOT" for t in doc
    ):
        return True, "command-fallback"
    if doc[0].tag_ == "VBZ" and doc[0].lemma_ != "be":
        return True, "capability-fragment"
    return False, "no-declaration"
