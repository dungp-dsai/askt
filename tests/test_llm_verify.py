"""Verification unit tests."""

from __future__ import annotations

import pytest

from askt.llm.config import LLMConfig
from askt.llm.verify import verify_connectivity


def test_verify_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "askt.llm.verify.chat_completion",
        lambda *a, **k: "ok",
    )
    cfg = LLMConfig(
        base_url="https://api.example.com/v1",
        api_key="sk",
        model="m",
    )
    result = verify_connectivity(cfg)
    assert result.ok is True
    assert result.error is None
    assert result.checked_at


def test_verify_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    from askt.llm.client import LLMClientError

    def boom(*a, **k):
        raise LLMClientError("down")

    monkeypatch.setattr("askt.llm.verify.chat_completion", boom)
    cfg = LLMConfig(
        base_url="https://api.example.com/v1",
        api_key="sk",
        model="m",
    )
    result = verify_connectivity(cfg)
    assert result.ok is False
    assert "down" in (result.error or "")
