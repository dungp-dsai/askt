"""Deterministic extract engine: bundle-wide intents + AST script behaviors."""

from __future__ import annotations

import ast
import json
import re
from importlib.resources import files
from pathlib import Path

from askt.classify.checkability import classify_intent
from askt.intents import experiment
from askt.intents.supervised import Supervised
from askt.skill.models import Behavior, Intent, SkillPackage, SourceRef

ENGINE_NAME = "deterministic"
ENGINE_VERSION = "0.2.0"


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_]+", text.lower()) if len(t) > 2}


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


def extract(skill: SkillPackage, *, scope="full", training=None, exclude=()) -> dict:
    payload = {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "mode": "deterministic",
        "scope": scope,
        "skill": {"path": str(skill.path), "name": skill.path.name},
    }
    if scope != "behaviors":
        annotations = training or files("askt.intents").joinpath("starter.json")
        try:
            classifier = Supervised(json.loads(annotations.read_text(encoding="utf-8")))
            excluded = set(exclude)
            if training:
                excluded.add(training.resolve())
            report = experiment(skill.path, classifier=classifier, exclude=excluded)
        except ImportError as exc:
            raise ValueError(
                f"{exc}. Install the English model as described in README.md."
            ) from exc
        except OSError as exc:
            raise ValueError(f"Cannot read training annotations: {exc}") from exc
        report["methods"]["labels"]["source"] = (
            "custom" if training else "synthetic-starter"
        )
        payload["intent_pipeline"] = report
        intents = []
        for label in report["labels"]:
            if not label["intent"]:
                continue
            unit = report["units"][label["unit"]]
            span = report["text"][unit["span"]]
            check, rule = classify_intent(unit["text"])
            intent = Intent(
                id=f"I{len(intents) + 1}",
                statement=unit["text"],
                source=SourceRef(file=span["file"], line=span["line"]),
                checkability=check,
                classification_rule=rule,
            )
            intents.append(intent)
            label["intent_id"] = intent.id
        payload["intents"] = [i.to_dict() for i in intents]
    if scope != "intents":
        behaviors = _extract_behaviors(skill)
        payload["behaviors"] = [b.to_dict() for b in behaviors]
        if scope == "full":
            payload["undeclared"] = _undeclared(intents, behaviors)
    return payload
