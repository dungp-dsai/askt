"""Lightweight LLM connectivity verification."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from askt.llm.client import LLMClientError, chat_completion
from askt.llm.config import LLMConfig


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    error: str | None
    checked_at: str


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def verify_connectivity(config: LLMConfig, *, timeout: float = 20.0) -> VerificationResult:
    checked_at = _now_iso()
    try:
        chat_completion(
            config,
            messages=[
                {"role": "user", "content": "Reply with the single word: ok"},
            ],
            timeout=timeout,
        )
    except LLMClientError as exc:
        return VerificationResult(ok=False, error=str(exc), checked_at=checked_at)
    return VerificationResult(ok=True, error=None, checked_at=checked_at)
