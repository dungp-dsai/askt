"""Named extract engine registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from askt.skill.models import SkillPackage


@dataclass
class ExtractEngine:
    name: str
    version: str
    requires_llm: bool
    default: bool
    extract: Callable[..., dict]


_REGISTRY: dict[str, ExtractEngine] = {}
_DEFAULT: str | None = None


def register(engine: ExtractEngine) -> None:
    global _DEFAULT
    _REGISTRY[engine.name] = engine
    if engine.default:
        _DEFAULT = engine.name


def get(name: str | None = None) -> ExtractEngine:
    ensure_builtins()
    key = name or _DEFAULT
    if key is None or key not in _REGISTRY:
        known = ", ".join(sorted(_REGISTRY)) or "(none)"
        raise KeyError(f"Unknown extract engine {name!r}. Known: {known}")
    return _REGISTRY[key]


def list_engines() -> list[ExtractEngine]:
    ensure_builtins()
    return sorted(_REGISTRY.values(), key=lambda e: (not e.default, e.name))


def format_list() -> str:
    lines = ["Extract engines:"]
    for engine in list_engines():
        mark = " (default)" if engine.default else ""
        llm = " [requires LLM]" if engine.requires_llm else ""
        lines.append(f"  - {engine.name} v{engine.version}{mark}{llm}")
    return "\n".join(lines)


def ensure_builtins() -> None:
    if _REGISTRY:
        return
    from askt.extract import deterministic as det
    from askt.extract import llm_enrich

    register(
        ExtractEngine(
            name=det.ENGINE_NAME,
            version=det.ENGINE_VERSION,
            requires_llm=False,
            default=True,
            extract=lambda skill, llm_config=None, **options: det.extract(
                skill, **options
            ),
        )
    )
    register(
        ExtractEngine(
            name=llm_enrich.ENGINE_NAME,
            version=llm_enrich.ENGINE_VERSION,
            requires_llm=True,
            default=False,
            extract=lambda skill, llm_config=None, **options: llm_enrich.extract(
                skill, llm_config=llm_config, **options
            ),
        )
    )
