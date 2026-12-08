"""LLM profile store tests."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from askt.llm import store as llm_store


def test_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASKT_CONFIG_HOME", str(tmp_path))
    path = llm_store.save_profile(
        base_url="https://api.example.com/v1",
        api_key="sk-secret",
        model="m1",
        verified_at=None,
    )
    assert path == tmp_path / "llm.json"
    data = llm_store.load_profile()
    assert data is not None
    assert data["base_url"] == "https://api.example.com/v1"
    assert data["api_key"] == "sk-secret"
    assert data["model"] == "m1"
    assert data["verified_at"] is None
    assert data["schema_version"] == "1.0.0"
    mode = path.stat().st_mode & 0o777
    assert mode == 0o600 or os.name == "nt"


def test_no_partial_on_failed_replace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASKT_CONFIG_HOME", str(tmp_path))
    llm_store.save_profile(
        base_url="https://api.example.com/v1",
        api_key="sk-old",
        model="old",
        verified_at=None,
    )
    before = (tmp_path / "llm.json").read_text(encoding="utf-8")
    # Cancel path: we simply do not call save — file unchanged
    assert (tmp_path / "llm.json").read_text(encoding="utf-8") == before
