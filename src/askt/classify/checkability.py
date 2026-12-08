"""Deterministic intent checkability classification rules."""

from __future__ import annotations

import re

from askt.skill.models import Checkability

_LIVE_PATTERNS = (
    r"\bsummariz",
    r"\banswer\b",
    r"\bexplain\b",
    r"\bquestion\b",
    r"\bconvers",
    r"\bdialog",
    r"\breply\b",
    r"\bagent\b",
    r"\bchat\b",
    r"\breason\b",
    r"\buser[- ]facing\b",
    r"\bnarrative\b",
    r"\bparaphras",
)

_SCRIPT_PATTERNS = (
    r"\bcli\b",
    r"\bcommand\b",
    r"\bscript\b",
    r"\binstall\b",
    r"\bexit\b",
    r"\berror\b",
    r"\bfile\b",
    r"\bdownload\b",
    r"\bparse\b",
    r"\bhttp\b",
    r"\bapi\b",
    r"\bjson\b",
    r"\benv\b",
    r"\bpath\b",
    r"\brun\b",
    r"\bexecut",
    r"\bsubprocess\b",
    r"\bargument\b",
    r"\bflag\b",
    r"\bstdout\b",
    r"\bstderr\b",
)


def classify_intent(statement: str) -> tuple[Checkability, str]:
    """Return (checkability, classification_rule) for an intent statement."""
    text = statement.lower()
    live = any(re.search(p, text) for p in _LIVE_PATTERNS)
    script = any(re.search(p, text) for p in _SCRIPT_PATTERNS)

    if live and script:
        return "both", "mixed-live-script-keywords"
    if live:
        return "live-agent", "live-agent-keywords"
    if script:
        return "script-checkable", "script-checkable-keywords"
    # Default: treat undocumented promises as live-agent (agent skill domain)
    return "live-agent", "default-live-agent"
