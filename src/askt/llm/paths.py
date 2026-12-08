"""Resolve user-level LLM config file path."""

from __future__ import annotations

import os
from pathlib import Path


def config_home() -> Path:
    override = os.environ.get("ASKT_CONFIG_HOME")
    if override:
        return Path(override).expanduser().resolve()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg).expanduser().resolve() / "askt"
    return Path.home() / ".config" / "askt"


def llm_config_path() -> Path:
    return config_home() / "llm.json"
