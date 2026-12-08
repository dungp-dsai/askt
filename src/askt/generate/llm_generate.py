"""LLM-backed generate engine."""

from __future__ import annotations

import json
from typing import Any

from askt.generate import deterministic as det
from askt.llm.client import chat_completion
from askt.llm.config import LLMConfig

ENGINE_NAME = "llm"
ENGINE_VERSION = "0.1.0"


def generate(extract_payload: dict, *, llm_config: Any = None) -> dict:
    if not isinstance(llm_config, LLMConfig):
        raise ValueError("LLM generate requires a valid LLMConfig")

    base = det.generate(extract_payload)
    prompt = (
        "Refine these test case candidates. Return JSON with key 'candidates' "
        "as a list. Keep id, intent_ids, purpose, and class. For script-checkable "
        "ensure inputs/expectations/assertions; for live-agent ensure prompt.\n\n"
        f"{json.dumps(base.get('candidates', []), indent=2)[:12000]}\n"
    )
    content = chat_completion(
        llm_config,
        messages=[
            {"role": "system", "content": "Return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
    )
    try:
        refined = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"LLM generate returned invalid JSON: {exc}") from exc

    if isinstance(refined, dict) and isinstance(refined.get("candidates"), list):
        cleaned = []
        for item in refined["candidates"]:
            if not isinstance(item, dict):
                continue
            if not item.get("intent_ids") or not item.get("id") or not item.get("class"):
                continue
            cleaned.append(item)
        if cleaned:
            base["candidates"] = cleaned
            script_n = sum(1 for c in cleaned if c.get("class") == "script-checkable")
            live_n = sum(1 for c in cleaned if c.get("class") == "live-agent")
            base["counts"] = {"script_checkable": script_n, "live_agent": live_n}

    base["engine"] = {"name": ENGINE_NAME, "version": ENGINE_VERSION}
    return base
