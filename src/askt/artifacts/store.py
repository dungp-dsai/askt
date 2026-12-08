"""Read/write versioned extract.json and generate.json envelopes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from askt.artifacts.schema import SCHEMA_VERSION


class ArtifactError(ValueError):
    """Malformed or unsupported artifact."""


def _ensure_engine(payload: dict[str, Any]) -> None:
    engine = payload.get("engine")
    if not isinstance(engine, dict) or "name" not in engine or "version" not in engine:
        raise ArtifactError("Artifact missing required engine.name/engine.version")


def write_json(path: Path, payload: dict[str, Any]) -> Path:
    if "schema_version" not in payload:
        payload = {**payload, "schema_version": SCHEMA_VERSION}
    _ensure_engine(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return path


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ArtifactError(f"Artifact not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ArtifactError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ArtifactError(f"Artifact root must be an object: {path}")
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ArtifactError(
            f"Unsupported schema_version {version!r} in {path}; "
            f"expected {SCHEMA_VERSION}"
        )
    _ensure_engine(data)
    return data


def write_extract(path: Path, payload: dict[str, Any]) -> Path:
    return write_json(path, payload)


def write_generate(path: Path, payload: dict[str, Any]) -> Path:
    return write_json(path, payload)


def read_extract(path: Path) -> dict[str, Any]:
    return read_json(path)


def read_generate(path: Path) -> dict[str, Any]:
    return read_json(path)
