"""Domain models for skill packages, intents, behaviors, and candidates."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

Checkability = Literal["script-checkable", "live-agent", "both"]
CandidateClass = Literal["script-checkable", "live-agent"]
ExtractMode = Literal["deterministic", "llm"]


@dataclass(frozen=True)
class SourceRef:
    file: str
    line: int | None = None
    section: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"file": self.file}
        if self.line is not None:
            data["line"] = self.line
        if self.section is not None:
            data["section"] = self.section
        return data


@dataclass
class Intent:
    id: str
    statement: str
    source: SourceRef
    checkability: Checkability
    classification_rule: str
    expected_result: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "statement": self.statement,
            "source": self.source.to_dict(),
            "checkability": self.checkability,
            "classification_rule": self.classification_rule,
        }
        if self.expected_result is not None:
            data["expected_result"] = self.expected_result
        return data


@dataclass
class Behavior:
    id: str
    description: str
    source: SourceRef
    kind: str = "command"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "source": self.source.to_dict(),
            "kind": self.kind,
        }


@dataclass
class TestCaseCandidate:
    id: str
    intent_ids: list[str]
    purpose: str
    class_: CandidateClass
    inputs: dict[str, Any] | None = None
    expectations: list[str] | None = None
    assertions: list[str] | None = None
    prompt: str | None = None
    expected_output: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "intent_ids": list(self.intent_ids),
            "purpose": self.purpose,
            "class": self.class_,
        }
        if self.class_ == "script-checkable":
            if self.inputs is not None:
                data["inputs"] = self.inputs
            if self.expectations is not None:
                data["expectations"] = self.expectations
            if self.assertions is not None:
                data["assertions"] = self.assertions
        else:
            if self.prompt is not None:
                data["prompt"] = self.prompt
            if self.expected_output is not None:
                data["expected_output"] = self.expected_output
            if self.assertions is not None:
                data["assertions"] = self.assertions
        return data


@dataclass
class SkillPackage:
    path: Path
    skill_doc: Path
    scripts: list[Path] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "name": self.path.name,
            "skill_doc": str(self.skill_doc),
            "scripts": [str(p) for p in self.scripts],
        }


def intent_from_dict(data: dict[str, Any]) -> Intent:
    src = data.get("source") or {}
    return Intent(
        id=str(data["id"]),
        statement=str(data["statement"]),
        source=SourceRef(
            file=str(src.get("file", "")),
            line=src.get("line"),
            section=src.get("section"),
        ),
        checkability=data["checkability"],
        classification_rule=str(data.get("classification_rule", "unknown")),
        expected_result=data.get("expected_result"),
    )


def behavior_from_dict(data: dict[str, Any]) -> Behavior:
    src = data.get("source") or {}
    return Behavior(
        id=str(data["id"]),
        description=str(data["description"]),
        source=SourceRef(
            file=str(src.get("file", "")),
            line=src.get("line"),
        ),
        kind=str(data.get("kind", "command")),
    )


def candidate_from_dict(data: dict[str, Any]) -> TestCaseCandidate:
    return TestCaseCandidate(
        id=str(data["id"]),
        intent_ids=[str(x) for x in data.get("intent_ids", [])],
        purpose=str(data["purpose"]),
        class_=data["class"],
        inputs=data.get("inputs"),
        expectations=data.get("expectations"),
        assertions=data.get("assertions"),
        prompt=data.get("prompt"),
        expected_output=data.get("expected_output"),
    )


def model_as_dict(obj: Any) -> dict[str, Any]:
    if hasattr(obj, "to_dict"):
        return obj.to_dict()  # type: ignore[no-any-return]
    return asdict(obj)
