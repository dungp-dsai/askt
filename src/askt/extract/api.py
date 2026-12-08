"""Extractor protocol and run_extract orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from askt.artifacts.paths import extract_path
from askt.artifacts.schema import SCHEMA_VERSION
from askt.artifacts.store import write_extract
from askt.extract import registry
from askt.skill.loader import load_skill
from askt.skill.models import SkillPackage


class Extractor(Protocol):
    name: str
    version: str
    requires_llm: bool

    def extract(self, skill: SkillPackage, *, llm_config: object | None = None) -> dict: ...


def run_extract(
    skill_path: str | Path,
    *,
    engine_name: str | None = None,
    output: Path | None = None,
    llm_config: object | None = None,
) -> tuple[dict, Path]:
    skill = load_skill(skill_path)
    engine = registry.get(engine_name)
    if engine.requires_llm and llm_config is None:
        raise ValueError(
            f"Extract engine {engine.name!r} requires LLM configuration "
            "(pass --llm with base URL, API key, and model configured)"
        )
    payload = engine.extract(skill, llm_config=llm_config)
    payload.setdefault("schema_version", SCHEMA_VERSION)
    payload.setdefault(
        "engine",
        {"name": engine.name, "version": engine.version},
    )
    out = extract_path(skill.path, output)
    write_extract(out, payload)
    return payload, out
