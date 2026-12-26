"""OpenAI-compatible LLM configuration: env overrides user file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlparse

from askt.llm import store as llm_store
from askt.llm.paths import llm_config_path

ENV_BASE_URL = "ASKT_LLM_BASE_URL"
ENV_API_KEY = "ASKT_LLM_API_KEY"
ENV_MODEL = "ASKT_LLM_MODEL"
ENV_PRIVACY_ACK = "ASKT_LLM_PRIVACY_ACK"

_ALIASES = {
    ENV_BASE_URL: ("OPENAI_BASE_URL", "OPENAI_API_BASE"),
    ENV_API_KEY: ("OPENAI_API_KEY",),
    ENV_MODEL: ("OPENAI_MODEL",),
}

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})

ConfigSource = Literal["environment", "user-config"]
VerificationState = Literal["verified", "unverified", "n/a"]


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    privacy_ack: bool = False
    source: ConfigSource = "environment"
    verification: VerificationState = "unverified"
    config_path: str | None = None


def _env_raw(name: str) -> str | None:
    """Return env value if the variable (or alias) is set, including empty string."""
    if name in os.environ:
        return os.environ[name]
    for alias in _ALIASES.get(name, ()):
        if alias in os.environ:
            return os.environ[alias]
    return None


def _env_nonempty(name: str) -> str | None:
    value = _env_raw(name)
    if value is None or value == "":
        return None
    return value


def normalize_base_url(url: str) -> str:
    return url.strip().rstrip("/")


def host_of(base_url: str) -> str:
    parsed = urlparse(base_url if "://" in base_url else f"https://{base_url}")
    return (parsed.hostname or "").lower()


def is_local_host(base_url: str) -> bool:
    return host_of(base_url) in LOCAL_HOSTS


def validate_base_url(base_url: str) -> str:
    url = normalize_base_url(base_url)
    if not url:
        raise ValueError("base_url is required")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("base_url must start with http:// or https://")
    if not parsed.hostname:
        raise ValueError("base_url must include a host")
    return url


def validate_profile(base_url: str, api_key: str, model: str) -> None:
    url = validate_base_url(base_url)
    if not model.strip():
        raise ValueError("model is required")
    if not api_key and not is_local_host(url):
        raise ValueError(
            "api_key is required for non-local base_url "
            "(empty key allowed only for localhost / 127.0.0.1 / ::1)"
        )


def privacy_ack_from_env() -> bool:
    return os.environ.get(ENV_PRIVACY_ACK, "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _env_complete() -> bool:
    return (
        _env_raw(ENV_BASE_URL) is not None
        and _env_raw(ENV_MODEL) is not None
        and _env_raw(ENV_API_KEY) is not None
    )


def load_from_env() -> LLMConfig | None:
    if not _env_complete():
        return None
    base_url = normalize_base_url(_env_raw(ENV_BASE_URL) or "")
    api_key = _env_raw(ENV_API_KEY) or ""
    model = (_env_raw(ENV_MODEL) or "").strip()
    try:
        validate_profile(base_url, api_key, model)
    except ValueError:
        return None
    return LLMConfig(
        base_url=base_url,
        api_key=api_key,
        model=model,
        privacy_ack=privacy_ack_from_env(),
        source="environment",
        verification="unverified",
        config_path=None,
    )


def load_from_file() -> LLMConfig | None:
    try:
        data = llm_store.load_profile()
    except llm_store.StoreError:
        return None
    if data is None:
        return None
    base_url = normalize_base_url(str(data["base_url"]))
    api_key = str(data.get("api_key", ""))
    model = str(data["model"]).strip()
    try:
        validate_profile(base_url, api_key, model)
    except ValueError:
        return None
    verified = data.get("verified_at")
    verification: VerificationState = "verified" if verified else "unverified"
    return LLMConfig(
        base_url=base_url,
        api_key=api_key,
        model=model,
        privacy_ack=privacy_ack_from_env(),
        source="user-config",
        verification=verification,
        config_path=str(llm_config_path()),
    )


def load_llm_config() -> LLMConfig | None:
    """Effective config: full env profile else user file."""
    env_cfg = load_from_env()
    if env_cfg is not None:
        return env_cfg
    return load_from_file()


def missing_fields() -> list[str]:
    if load_llm_config() is not None:
        return []
    return [ENV_BASE_URL, ENV_API_KEY, ENV_MODEL]


def require_llm_config(model: str | None = None) -> LLMConfig:
    if model and _env_raw(ENV_BASE_URL):
        url = normalize_base_url(_env_raw(ENV_BASE_URL) or "")
        key = _env_raw(ENV_API_KEY) or ""
        validate_profile(url, key, model)
        return LLMConfig(
            base_url=url, api_key=key, model=model, privacy_ack=privacy_ack_from_env()
        )
    cfg = load_llm_config()
    if cfg is None:
        missing = ", ".join(missing_fields())
        raise ValueError(
            "LLM configuration incomplete. Run `askt doctor` for interactive "
            "setup, or set OpenAI-compatible env vars: "
            f"{ENV_BASE_URL}, {ENV_API_KEY}, {ENV_MODEL}. Missing: {missing}"
        )
    if model:
        from dataclasses import replace

        return replace(cfg, model=model)
    return cfg


def mask_api_key(api_key: str) -> str:
    if not api_key:
        return "(empty)"
    if len(api_key) <= 4:
        return "****"
    return f"****{api_key[-4:]}"
