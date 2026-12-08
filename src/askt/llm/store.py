"""Load/save persisted LLM Profile (user llm.json)."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from askt.llm.paths import llm_config_path

SCHEMA_VERSION = "1.0.0"


class StoreError(ValueError):
    """Invalid or unreadable LLM profile store."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_profile(path: Path | None = None) -> dict[str, Any] | None:
    target = path or llm_config_path()
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StoreError(f"Invalid LLM config JSON in {target}: {exc}") from exc
    if not isinstance(data, dict):
        raise StoreError(f"LLM config root must be an object: {target}")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise StoreError(
            f"Unsupported schema_version {data.get('schema_version')!r} in {target}"
        )
    for key in ("base_url", "api_key", "model", "verified_at", "updated_at"):
        if key not in data:
            raise StoreError(f"LLM config missing required field {key!r}: {target}")
    return data


def save_profile(
    *,
    base_url: str,
    api_key: str,
    model: str,
    verified_at: str | None,
    path: Path | None = None,
) -> Path:
    target = path or llm_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "base_url": base_url.rstrip("/"),
        "api_key": api_key,
        "model": model,
        "verified_at": verified_at,
        "updated_at": _now_iso(),
    }
    fd, tmp_name = tempfile.mkstemp(
        prefix=".llm.",
        suffix=".json.tmp",
        dir=str(target.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, target)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target
