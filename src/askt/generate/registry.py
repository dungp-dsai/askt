"""Named generate engine registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class GenerateEngine:
    name: str
    version: str
    requires_llm: bool
    default: bool
    generate: Callable[..., dict]


_REGISTRY: dict[str, GenerateEngine] = {}
_DEFAULT: str | None = None


def register(engine: GenerateEngine) -> None:
    global _DEFAULT
    _REGISTRY[engine.name] = engine
    if engine.default:
        _DEFAULT = engine.name


def get(name: str | None = None) -> GenerateEngine:
    ensure_builtins()
    key = name or _DEFAULT
    if key is None or key not in _REGISTRY:
        known = ", ".join(sorted(_REGISTRY)) or "(none)"
        raise KeyError(f"Unknown generate engine {name!r}. Known: {known}")
    return _REGISTRY[key]


def list_engines() -> list[GenerateEngine]:
    ensure_builtins()
    return sorted(_REGISTRY.values(), key=lambda e: (not e.default, e.name))


def format_list() -> str:
    lines = ["Generate engines:"]
    for engine in list_engines():
        mark = " (default)" if engine.default else ""
        llm = " [requires LLM]" if engine.requires_llm else ""
        lines.append(f"  - {engine.name} v{engine.version}{mark}{llm}")
    return "\n".join(lines)


def ensure_builtins() -> None:
    if _REGISTRY:
        return
    from askt.generate import deterministic as det
    from askt.generate import llm_generate

    register(
        GenerateEngine(
            name=det.ENGINE_NAME,
            version=det.ENGINE_VERSION,
            requires_llm=False,
            default=True,
            generate=lambda extract_payload, llm_config=None: det.generate(
                extract_payload
            ),
        )
    )
    register(
        GenerateEngine(
            name=llm_generate.ENGINE_NAME,
            version=llm_generate.ENGINE_VERSION,
            requires_llm=True,
            default=False,
            generate=lambda extract_payload, llm_config=None: llm_generate.generate(
                extract_payload, llm_config=llm_config
            ),
        )
    )
