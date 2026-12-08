"""Checkability classifier unit tests."""

from __future__ import annotations

from askt.classify.checkability import classify_intent


def test_script_keywords() -> None:
    klass, rule = classify_intent("Provide a CLI command that writes JSON to stdout")
    assert klass == "script-checkable"
    assert "script" in rule


def test_live_keywords() -> None:
    klass, rule = classify_intent("Summarize documents and answer user questions")
    assert klass == "live-agent"
    assert "live" in rule


def test_both_keywords() -> None:
    klass, _ = classify_intent("CLI script that can also summarize and explain answers")
    assert klass == "both"
