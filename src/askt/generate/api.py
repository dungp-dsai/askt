"""Generator protocol and run_generate orchestration (auto-extract / refresh)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from askt.artifacts.paths import extract_path, generate_path
from askt.artifacts.schema import SCHEMA_VERSION
from askt.artifacts.store import read_extract, write_generate
from askt.extract.api import run_extract
from askt.generate import registry
from askt.skill.loader import load_skill


class Generator(Protocol):
    name: str
    version: str
    requires_llm: bool

    def generate(
        self, extract_payload: dict, *, llm_config: object | None = None
    ) -> dict: ...


def run_generate(
    skill_path: str | Path,
    *,
    engine_name: str | None = None,
    extractor_name: str | None = None,
    output: Path | None = None,
    model: str | None = None,
    refresh: bool = False,
    llm_config: object | None = None,
    use_llm_for_extract: bool = False,
    exclude: Sequence[str | Path] = (),
) -> tuple[dict, Path]:
    """Generate candidates for a skill path; auto-extract or reuse extract.json."""
    skill = load_skill(skill_path)
    extract_file = extract_path(skill.path, output)

    need_extract = (
        refresh or bool(model) or bool(exclude) or not extract_file.is_file()
    )
    if not need_extract:
        extract_payload = read_extract(extract_file)
        need_extract = extract_payload.get(
            "scope"
        ) != "full" or "provider" not in extract_payload.get("intent_pipeline", {}).get(
            "methods", {}
        ).get("labels", {})
    if need_extract:
        extract_engine = extractor_name
        extract_llm = llm_config if use_llm_for_extract else None
        if use_llm_for_extract and extract_engine is None:
            extract_engine = "llm"
        extract_payload, _ = run_extract(
            skill.path,
            engine_name=extract_engine,
            model=model,
            output=output,
            llm_config=extract_llm,
            exclude=exclude,
        )

    engine = registry.get(engine_name)
    if engine.requires_llm and llm_config is None:
        raise ValueError(
            f"Generate engine {engine.name!r} requires LLM configuration "
            "(pass --llm with base URL, API key, and model configured)"
        )

    payload = engine.generate(extract_payload, llm_config=llm_config)
    payload.setdefault("schema_version", SCHEMA_VERSION)
    payload.setdefault(
        "engine",
        {"name": engine.name, "version": engine.version},
    )
    out = generate_path(skill.path, output)
    write_generate(out, payload)
    return payload, out
