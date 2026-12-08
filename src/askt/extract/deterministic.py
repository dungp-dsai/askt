"""Deterministic extract engine: SKILL.md intents + AST script behaviors."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from askt.classify.checkability import classify_intent
from askt.skill.models import Behavior, Intent, SkillPackage, SourceRef

ENGINE_NAME = "deterministic"
ENGINE_VERSION = "0.1.0"


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_]+", text.lower()) if len(t) > 2}


def _extract_doc_intents(skill: SkillPackage) -> list[Intent]:
    text = skill.skill_doc.read_text(encoding="utf-8")
    relative = skill.skill_doc.relative_to(skill.path).as_posix()
    intents: list[Intent] = []
    idx = 1

    # YAML-ish frontmatter description / name
    fm = re.match(r"^---\n(.*?)\n---\n", text, flags=re.DOTALL)
    body = text
    if fm:
        body = text[fm.end() :]
        for key in ("description", "name"):
            m = re.search(rf"^{key}:\s*[\"']?(.*?)[\"']?\s*$", fm.group(1), re.M)
            if m and m.group(1).strip():
                statement = m.group(1).strip()
                checkability, rule = classify_intent(statement)
                intents.append(
                    Intent(
                        id=f"I{idx}",
                        statement=statement,
                        source=SourceRef(file=relative, section="frontmatter"),
                        checkability=checkability,
                        classification_rule=rule,
                    )
                )
                idx += 1

    current_section = None
    for line_no, line in enumerate(body.splitlines(), start=1):
        heading = re.match(r"^(#{1,3})\s+(.+)$", line.strip())
        if heading:
            current_section = heading.group(2).strip()
            # Treat Requirements / Behavior / Capabilities headings' following
            # bullets as intents; also capture heading text if actionable.
            continue

        bullet = re.match(r"^[-*]\s+(.+)$", line.strip())
        if bullet and current_section:
            section_l = current_section.lower()
            if any(
                k in section_l
                for k in (
                    "requirement",
                    "behavior",
                    "capabilit",
                    "intent",
                    "what",
                    "feature",
                    "promise",
                    "must",
                )
            ):
                statement = bullet.group(1).strip()
                checkability, rule = classify_intent(statement)
                intents.append(
                    Intent(
                        id=f"I{idx}",
                        statement=statement,
                        source=SourceRef(
                            file=relative, line=line_no, section=current_section
                        ),
                        checkability=checkability,
                        classification_rule=rule,
                    )
                )
                idx += 1

    # If nothing found, use first non-empty paragraph as a weak intent
    if not intents:
        for line_no, line in enumerate(body.splitlines(), start=1):
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not stripped.startswith("---"):
                checkability, rule = classify_intent(stripped)
                intents.append(
                    Intent(
                        id="I1",
                        statement=stripped[:240],
                        source=SourceRef(file=relative, line=line_no),
                        checkability=checkability,
                        classification_rule=rule,
                    )
                )
                break

    return intents


def _behavior_from_node(
    skill: SkillPackage,
    script: Path,
    node: ast.AST,
    idx: int,
) -> Behavior | None:
    relative = script.relative_to(skill.path).as_posix()
    line = getattr(node, "lineno", None)
    if isinstance(node, ast.FunctionDef):
        return Behavior(
            id=f"B{idx}",
            description=f"Defines function `{node.name}`",
            source=SourceRef(file=relative, line=line),
            kind="function",
        )
    if isinstance(node, ast.Call):
        func = node.func
        name = ""
        if isinstance(func, ast.Name):
            name = func.id
        elif isinstance(func, ast.Attribute):
            name = func.attr
        if name in {"print", "system", "run", "call", "Popen", "exit", "urlopen"}:
            return Behavior(
                id=f"B{idx}",
                description=f"Calls `{name}`",
                source=SourceRef(file=relative, line=line),
                kind="call",
            )
        if name == "ArgumentParser" or name == "add_argument":
            return Behavior(
                id=f"B{idx}",
                description=f"CLI wiring via `{name}`",
                source=SourceRef(file=relative, line=line),
                kind="cli",
            )
    if isinstance(node, ast.Raise):
        return Behavior(
            id=f"B{idx}",
            description="Raises an exception",
            source=SourceRef(file=relative, line=line),
            kind="error",
        )
    return None


def _extract_behaviors(skill: SkillPackage) -> list[Behavior]:
    behaviors: list[Behavior] = []
    idx = 1
    for script in skill.scripts:
        try:
            tree = ast.parse(script.read_text(encoding="utf-8"), filename=str(script))
        except SyntaxError:
            relative = script.relative_to(skill.path).as_posix()
            behaviors.append(
                Behavior(
                    id=f"B{idx}",
                    description=f"Unparseable script `{relative}`",
                    source=SourceRef(file=relative, line=1),
                    kind="parse-error",
                )
            )
            idx += 1
            continue
        for node in ast.walk(tree):
            behavior = _behavior_from_node(skill, script, node, idx)
            if behavior is not None:
                behaviors.append(behavior)
                idx += 1
    return behaviors


def _undeclared(intents: list[Intent], behaviors: list[Behavior]) -> list[str]:
    intent_tokens: set[str] = set()
    for intent in intents:
        intent_tokens |= _tokenize(intent.statement)
    undeclared: list[str] = []
    for behavior in behaviors:
        tokens = _tokenize(behavior.description)
        if not tokens:
            continue
        overlap = tokens & intent_tokens
        # Require some overlap; otherwise undeclared
        if len(overlap) < max(1, len(tokens) // 4):
            undeclared.append(behavior.id)
    return undeclared


def extract(skill: SkillPackage) -> dict:
    intents = _extract_doc_intents(skill)
    behaviors = _extract_behaviors(skill)
    undeclared = _undeclared(intents, behaviors) if behaviors else []
    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "mode": "deterministic",
        "skill": {"path": str(skill.path), "name": skill.path.name},
        "intents": [i.to_dict() for i in intents],
        "behaviors": [b.to_dict() for b in behaviors],
        "undeclared": undeclared,
    }
