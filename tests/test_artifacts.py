"""Artifact store unit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from askt.artifacts.schema import SCHEMA_VERSION
from askt.artifacts.store import ArtifactError, read_extract, write_extract


def test_roundtrip_extract(tmp_path: Path) -> None:
    path = tmp_path / "extract.json"
    payload = {
        "schema_version": SCHEMA_VERSION,
        "engine": {"name": "deterministic", "version": "0.1.0"},
        "skill": {"path": "/tmp/s", "name": "s"},
        "mode": "deterministic",
        "intents": [],
        "behaviors": [],
        "undeclared": [],
    }
    write_extract(path, payload)
    loaded = read_extract(path)
    assert loaded["engine"]["name"] == "deterministic"
    assert loaded["schema_version"] == SCHEMA_VERSION


def test_missing_engine_rejected(tmp_path: Path) -> None:
    path = tmp_path / "extract.json"
    with pytest.raises(ArtifactError):
        write_extract(path, {"schema_version": SCHEMA_VERSION, "intents": []})
