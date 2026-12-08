"""Deterministic generate engine: dual-class declarative candidates."""

from __future__ import annotations

from askt.classify.checkability import classify_intent
from askt.skill.models import intent_from_dict

ENGINE_NAME = "deterministic"
ENGINE_VERSION = "0.1.0"


def generate(extract_payload: dict) -> dict:
    intents_raw = extract_payload.get("intents") or []
    candidates: list[dict] = []
    classifications: dict[str, str] = {}
    script_n = 0
    live_n = 0
    t_idx = 1
    l_idx = 1

    for raw in intents_raw:
        intent = intent_from_dict(raw)
        # Re-affirm classification for recording
        checkability, rule = classify_intent(intent.statement)
        # Prefer stored checkability if already set
        checkability = intent.checkability or checkability
        classifications[intent.id] = checkability

        if checkability in ("script-checkable", "both"):
            cid = f"T{t_idx}"
            t_idx += 1
            candidates.append(
                {
                    "id": cid,
                    "intent_ids": [intent.id],
                    "purpose": f"Script-check: {intent.statement}",
                    "class": "script-checkable",
                    "inputs": {"skill_path": extract_payload.get("skill", {}).get("path")},
                    "expectations": [
                        f"Skill satisfies intent {intent.id}",
                    ],
                    "assertions": [
                        f"Observable behavior matches: {intent.statement}",
                    ],
                }
            )
            script_n += 1

        if checkability in ("live-agent", "both"):
            cid = f"L{l_idx}"
            l_idx += 1
            candidates.append(
                {
                    "id": cid,
                    "intent_ids": [intent.id],
                    "purpose": f"Live-agent: {intent.statement}",
                    "class": "live-agent",
                    "prompt": (
                        f"Exercise the skill against intent {intent.id}: "
                        f"{intent.statement}"
                    ),
                    "expected_output": intent.expected_result
                    or "Agent response addresses the intent",
                    "assertions": [
                        "Response is relevant to the intent statement",
                    ],
                }
            )
            live_n += 1

        _ = rule  # classification_rule already on intent; keep for future refine

    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "source_extract": {
            "engine": extract_payload.get("engine"),
            "schema_version": extract_payload.get("schema_version"),
        },
        "skill": extract_payload.get("skill"),
        "candidates": candidates,
        "counts": {"script_checkable": script_n, "live_agent": live_n},
        "intent_classifications": classifications,
    }
