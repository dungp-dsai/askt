"""Human-readable terminal summaries and privacy warning."""

from __future__ import annotations

import sys
from typing import TextIO


PRIVACY_WARNING = (
    "Warning: --llm may send skill-derived content to the configured remote "
    "endpoint. Set ASKT_LLM_PRIVACY_ACK=1 to suppress this warning."
)


def emit_privacy_warning(*, privacy_ack: bool, stream: TextIO | None = None) -> None:
    if privacy_ack:
        return
    print(PRIVACY_WARNING, file=stream or sys.stderr)


def print_extract_summary(
    payload: dict, artifact: str, stream: TextIO | None = None
) -> None:
    out = stream or sys.stdout
    intents = payload.get("intents") or []
    behaviors = payload.get("behaviors") or []
    undeclared = payload.get("undeclared") or []
    engine = payload.get("engine") or {}
    print(f"Extract complete ({payload.get('mode', 'deterministic')})", file=out)
    print(
        f"  engine: {engine.get('name', '?')} v{engine.get('version', '?')}",
        file=out,
    )
    if "intents" in payload:
        print(f"  intents: {len(intents)}", file=out)
        for intent in intents[:20]:
            print(
                f"    - {intent.get('id')}: {intent.get('statement')} "
                f"[{intent.get('checkability')}]",
                file=out,
            )
    if "behaviors" in payload:
        print(f"  behaviors: {len(behaviors)}", file=out)
    if "undeclared" in payload:
        if behaviors:
            print(f"  undeclared: {len(undeclared)}", file=out)
        else:
            print("  undeclared: no code scanned", file=out)
    print(f"  artifact: {artifact}", file=out)


def print_generate_summary(
    payload: dict, artifact: str, stream: TextIO | None = None
) -> None:
    out = stream or sys.stdout
    counts = payload.get("counts") or {}
    engine = payload.get("engine") or {}
    classifications = payload.get("intent_classifications") or {}
    print("Generate complete", file=out)
    print(
        f"  engine: {engine.get('name', '?')} v{engine.get('version', '?')}",
        file=out,
    )
    print(
        f"  candidates: script-checkable={counts.get('script_checkable', 0)} "
        f"live-agent={counts.get('live_agent', 0)}",
        file=out,
    )
    if classifications:
        print("  intent classifications:", file=out)
        for intent_id, klass in classifications.items():
            print(f"    - {intent_id}: {klass}", file=out)
    print(f"  artifact: {artifact}", file=out)
