"""CLI doctor tests."""

from __future__ import annotations

import pytest

from askt.cli import main
from support import run_askt


def test_doctor_missing_config(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "ASKT_LLM_BASE_URL",
        "ASKT_LLM_API_KEY",
        "ASKT_LLM_MODEL",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "OPENAI_MODEL",
        "OPENAI_API_BASE",
    ):
        monkeypatch.delenv(key, raising=False)
    result = run_askt("doctor")
    assert result.returncode == 0
    assert "NOT ready" in result.stdout or "Missing" in result.stdout
    assert "Deterministic" in result.stdout


def test_doctor_ready(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("ASKT_LLM_BASE_URL", "https://api.example.com/v1")
    monkeypatch.setenv("ASKT_LLM_API_KEY", "sk-test")
    monkeypatch.setenv("ASKT_LLM_MODEL", "gpt-test")
    code = main(["doctor"])
    out = capsys.readouterr().out
    assert code == 0
    assert "ready" in out.lower()
    assert "gpt-test" in out
