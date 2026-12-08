"""Readiness report for LLM / mode configuration."""

from __future__ import annotations

from askt.llm.config import (
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MODEL,
    ENV_PRIVACY_ACK,
    load_llm_config,
    missing_fields,
)


def readiness_lines() -> list[str]:
    lines = [
        "askt doctor — LLM / mode readiness",
        "",
        "Deterministic extract/generate: available (no network required)",
    ]
    cfg = load_llm_config()
    if cfg is None:
        missing = missing_fields()
        lines.append("LLM-assisted mode (--llm): NOT ready")
        lines.append(f"  Missing: {', '.join(missing)}")
        lines.append(
            f"  Set {ENV_BASE_URL}, {ENV_API_KEY}, {ENV_MODEL} "
            "(OpenAI-compatible; NVIDIA Build–style endpoints work the same)"
        )
    else:
        lines.append("LLM-assisted mode (--llm): ready")
        lines.append(f"  base_url: {cfg.base_url}")
        lines.append(f"  model: {cfg.model}")
        lines.append("  api_key: set")
        if cfg.privacy_ack:
            lines.append(f"  privacy warning: suppressed ({ENV_PRIVACY_ACK})")
        else:
            lines.append(
                f"  privacy warning: will show on --llm "
                f"(set {ENV_PRIVACY_ACK}=1 to suppress)"
            )
    return lines


def doctor_report() -> str:
    return "\n".join(readiness_lines()) + "\n"
