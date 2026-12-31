"""Extractor protocol and run_extract orchestration."""

from __future__ import annotations

from collections.abc import Sequence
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

    def extract(
        self, skill: SkillPackage, *, llm_config: object | None = None
    ) -> dict: ...


def run_extract(
    skill_path: str | Path,
    *,
    scope: str = "full",
    model: str | None = None,
    engine_name: str | None = None,
    output: Path | None = None,
    llm_config: object | None = None,
    exclude: Sequence[str | Path] = (),
) -> tuple[dict, Path]:
    skill = load_skill(skill_path)
    engine = registry.get(engine_name)
    if engine.requires_llm and llm_config is None:
        raise ValueError(
            f"Extract engine {engine.name!r} requires LLM configuration "
            "(pass --llm with base URL, API key, and model configured)"
        )
    if scope not in {"full", "intents", "behaviors"}:
        raise ValueError("Invalid extraction scope")
    if scope == "behaviors" and (model or engine.requires_llm):
        raise ValueError("Behavior analysis cannot use a model or LLM enrichment")
    options: dict = {}
    excluded: list[str | Path] = list(exclude)
    if output and scope != "behaviors":
        excluded.extend(
            output.expanduser().resolve() / name
            for name in (
                "extract.json",
                "generate.json",
                "intents.json",
                "behaviors.json",
            )
        )
    if excluded:
        options["exclude"] = tuple(excluded)
    if scope != "full":
        options["scope"] = scope
    if model and not engine.requires_llm:
        options["model"] = model
    payload = engine.extract(skill, llm_config=llm_config, **options)
    payload.setdefault("schema_version", SCHEMA_VERSION)
    payload.setdefault(
        "engine",
        {"name": engine.name, "version": engine.version},
    )
    out = extract_path(skill.path, output)
    if scope != "full":
        out = out.with_name(f"{scope}.json")
    write_extract(out, payload)
    return payload, out
