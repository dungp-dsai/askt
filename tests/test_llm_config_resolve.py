"""Effective LLM config resolution tests."""

from __future__ import annotations

import pytest

from askt.llm import store as llm_store
from askt.llm.config import (
    is_local_host,
    load_llm_config,
    validate_profile,
)


def test_env_overrides_file(isolated_config_home, monkeypatch: pytest.MonkeyPatch) -> None:
    llm_store.save_profile(
        base_url="https://file.example.com/v1",
        api_key="sk-file",
        model="file-model",
        verified_at=None,
    )
    monkeypatch.setenv("ASKT_LLM_BASE_URL", "https://env.example.com/v1")
    monkeypatch.setenv("ASKT_LLM_API_KEY", "sk-env")
    monkeypatch.setenv("ASKT_LLM_MODEL", "env-model")
    cfg = load_llm_config()
    assert cfg is not None
    assert cfg.source == "environment"
    assert cfg.model == "env-model"
    assert cfg.base_url == "https://env.example.com/v1"


def test_file_only_ready(isolated_config_home, monkeypatch: pytest.MonkeyPatch) -> None:
    llm_store.save_profile(
        base_url="https://file.example.com/v1",
        api_key="sk-file",
        model="file-model",
        verified_at="2026-12-08T00:00:00+00:00",
    )
    cfg = load_llm_config()
    assert cfg is not None
    assert cfg.source == "user-config"
    assert cfg.verification == "verified"
    assert cfg.model == "file-model"


def test_local_empty_key_allowed() -> None:
    validate_profile("http://127.0.0.1:11434/v1", "", "llama")
    assert is_local_host("http://localhost:8000/v1")


def test_remote_empty_key_rejected() -> None:
    with pytest.raises(ValueError, match="api_key"):
        validate_profile("https://api.openai.com/v1", "", "gpt")


def test_incomplete_not_ready(isolated_config_home, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASKT_LLM_BASE_URL", "https://api.example.com/v1")
    # missing key + model → not a complete env profile; no file
    assert load_llm_config() is None
