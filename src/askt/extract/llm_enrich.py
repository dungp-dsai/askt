"""LLM-backed extract engine (OpenAI-compatible enrichment)."""

from __future__ import annotations

import json
from typing import Any

from askt.extract import deterministic as det
from askt.llm.client import chat_completion
from askt.llm.config import LLMConfig
from askt.skill.models import SkillPackage

ENGINE_NAME = "llm"
ENGINE_VERSION = "0.2.0"


def extract(skill: SkillPackage, *, llm_config: Any = None, **options) -> dict:
    if not isinstance(llm_config, LLMConfig):
        raise ValueError("LLM extract requires a valid LLMConfig")

    base = det.extract(skill, **options)
    doc = skill.skill_doc.read_text(encoding="utf-8")[:8000]
    prompt = (
        "You refine skill intent extraction. Given SKILL.md content and a JSON "
        "extract, return JSON with key 'intents' as a list of objects with fields "
        "id, statement, expected_result (optional). Keep ids stable when possible.\n\n"
        f"SKILL.md:\n{doc}\n\nCurrent extract intents:\n"
        f"{json.dumps(base.get('intents', []), indent=2)}\n"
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
        raise RuntimeError(f"LLM extract returned invalid JSON: {exc}") from exc

    if isinstance(refined, dict) and isinstance(refined.get("intents"), list):
        # Merge statements onto existing classified intents when ids match
        by_id = {i["id"]: i for i in base["intents"] if isinstance(i, dict)}
        merged = []
        for item in refined["intents"]:
            if (
                not isinstance(item, dict)
                or "id" not in item
                or "statement" not in item
            ):
                continue
            existing = by_id.get(str(item["id"]))
            if existing:
                updated = dict(existing)
                updated["statement"] = str(item["statement"])
                if item.get("expected_result"):
                    updated["expected_result"] = str(item["expected_result"])
                merged.append(updated)
            else:
                from askt.classify.checkability import classify_intent
                from askt.skill.models import Intent, SourceRef

                statement = str(item["statement"])
                checkability, rule = classify_intent(statement)
                intent = Intent(
                    id=str(item["id"]),
                    statement=statement,
                    source=SourceRef(file="SKILL.md", section="llm"),
                    checkability=checkability,
                    classification_rule=rule,
                    expected_result=(
                        str(item["expected_result"])
                        if item.get("expected_result")
                        else None
                    ),
                )
                merged.append(intent.to_dict())
        if merged:
            base["intents"] = merged

    base["mode"] = "llm"
    base["engine"] = {"name": ENGINE_NAME, "version": ENGINE_VERSION}
    return base
