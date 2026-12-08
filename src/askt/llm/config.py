"""OpenAI-compatible LLM configuration from environment."""

from __future__ import annotations

import os
from dataclasses import dataclass

ENV_BASE_URL = "ASKT_LLM_BASE_URL"
ENV_API_KEY = "ASKT_LLM_API_KEY"
ENV_MODEL = "ASKT_LLM_MODEL"
ENV_PRIVACY_ACK = "ASKT_LLM_PRIVACY_ACK"

# Also accept OpenAI-compatible aliases
_ALIASES = {
    ENV_BASE_URL: ("OPENAI_BASE_URL", "OPENAI_API_BASE"),
    ENV_API_KEY: ("OPENAI_API_KEY",),
    ENV_MODEL: ("OPENAI_MODEL",),
}


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    privacy_ack: bool = False


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    if value:
        return value
    for alias in _ALIASES.get(name, ()):
        value = os.environ.get(alias)
        if value:
            return value
    return None


def load_llm_config() -> LLMConfig | None:
    """Return config if all three required fields are present; else None."""
    base_url = _env(ENV_BASE_URL)
    api_key = _env(ENV_API_KEY)
    model = _env(ENV_MODEL)
    if not (base_url and api_key and model):
        return None
    ack = os.environ.get(ENV_PRIVACY_ACK, "").strip() in {"1", "true", "yes", "on"}
    return LLMConfig(
        base_url=base_url.rstrip("/"),
        api_key=api_key,
        model=model,
        privacy_ack=ack,
    )


def missing_fields() -> list[str]:
    missing: list[str] = []
    if not _env(ENV_BASE_URL):
        missing.append(ENV_BASE_URL)
    if not _env(ENV_API_KEY):
        missing.append(ENV_API_KEY)
    if not _env(ENV_MODEL):
        missing.append(ENV_MODEL)
    return missing


def require_llm_config() -> LLMConfig:
    cfg = load_llm_config()
    if cfg is None:
        missing = ", ".join(missing_fields())
        raise ValueError(
            "LLM configuration incomplete. Set OpenAI-compatible env vars: "
            f"{ENV_BASE_URL}, {ENV_API_KEY}, {ENV_MODEL}. Missing: {missing}"
        )
    return cfg
