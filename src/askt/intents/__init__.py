"""Replayable, offline intent experiments."""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

from .labels import classify
from .text import collect
from .units import deduplicate_units, render_unit, segment

STAGES = ("text", "units", "labels")
PACKAGES = {
    "text": (
        "tree-sitter",
        "tree-sitter-javascript",
        "tree-sitter-python",
        "tree-sitter-typescript",
        "markdown-it-py",
        "PyYAML",
    ),
    "units": ("spacy", "en-core-web-sm"),
    "labels": ("spacy", "en-core-web-sm"),
}


def validate(report, upto):
    if (
        not isinstance(report, dict)
        or report.get("schema") not in (1, 2)
        or not isinstance(report.get("methods"), dict)
    ):
        raise ValueError("Invalid intent report")
    if not isinstance(report.get("notes"), list) or not all(
        isinstance(note, str) for note in report["notes"]
    ):
        raise ValueError("Invalid diagnostics")
    for stage in STAGES[:upto]:
        if not isinstance(report.get(stage), list) or stage not in report["methods"]:
            raise ValueError(f"Missing {stage} checkpoint")
        for row in report[stage]:
            if not isinstance(row, dict):
                raise ValueError(f"Invalid {stage} row")
            if stage == "units":
                index = row.get("span")
                if type(index) is not int or not 0 <= index < len(report["text"]):
                    raise ValueError("Invalid span reference")
                has_offsets = "sentence" in row or "target" in row
                if has_offsets:
                    lo, hi = 0, len(report["text"][index]["text"])
                    for field in ("sentence", "target"):
                        pair = row.get(field)
                        if not (
                            isinstance(pair, list)
                            and len(pair) == 2
                            and all(type(v) is int for v in pair)
                            and lo <= pair[0] < pair[1] <= hi
                        ):
                            raise ValueError(f"Invalid {field} offsets")
                        lo, hi = pair
                if "text" in row:
                    if not isinstance(row["text"], str) or not row["text"].strip():
                        raise ValueError("Invalid units row")
                elif not has_offsets:
                    raise ValueError("Invalid units row")
                continue
            if not isinstance(row.get("text"), str) or not row["text"].strip():
                raise ValueError(f"Invalid {stage} row")
            if stage == "text":
                if (
                    not all(isinstance(row.get(k), str) for k in ("file", "kind"))
                    or type(row.get("line")) is not int
                    or row["line"] < 1
                ):
                    raise ValueError("Invalid source")
            elif type(row.get("span")) is not int or not 0 <= row["span"] < len(
                report["text"]
            ):
                raise ValueError("Invalid span reference")


def experiment(
    bundle=None,
    *,
    replay=None,
    start=None,
    stop=None,
    exclude=(),
    reader=collect,
    splitter=segment,
    classifier=None,
):
    """Replace any stage with a callable. Replay never reads source paths."""
    if (bundle is None) == (replay is None) or (start and replay is None):
        raise ValueError("Choose a bundle or a replay checkpoint")
    if start not in (None, "units", "labels"):
        raise ValueError("Unknown replay stage")

    first = 0
    if replay is not None:
        if not isinstance(replay, dict):
            raise ValueError("Invalid intent report")
        default = "labels" if "units" in replay and classifier is not None else "units"
        first = STAGES.index(start or default)
    if stop is None:
        stop = "labels" if classifier is not None else "units"
    if stop == "labels" and classifier is None:
        raise ValueError("Provide a classifier to label units")
    if stop != "labels" and classifier is not None:
        raise ValueError("Classification requires the labels stage")
    last = STAGES.index(stop)
    if first > last:
        raise ValueError("Cannot stop before replay starts")
    if replay is None:
        out = {"schema": 2, "methods": {}}
    else:
        validate(replay, first)
        out = {
            "schema": 2,
            "methods": {k: replay["methods"][k] for k in STAGES[:first]},
            "notes": replay["notes"],
            **{k: replay[k] for k in STAGES[:first]},
        }
    for i in range(first, last + 1):
        stage = STAGES[i]
        method = (reader, splitter, classifier)[i]
        identity = method if hasattr(method, "__qualname__") else type(method)
        info = {
            "name": identity.__module__ + "." + identity.__qualname__,
            "version": getattr(method, "version", 1),
        }
        if method is (collect, segment, classify)[i]:
            info["packages"] = {name: version(name) for name in PACKAGES[stage]}
        if hasattr(method, "metadata"):
            info.update(method.metadata)
        out["methods"][stage] = info
        if stage == "text":
            out["text"], out["notes"] = (
                reader(Path(bundle), exclude=exclude)
                if reader is collect
                else reader(Path(bundle))
            )
        elif stage == "units":
            units = [
                {"span": n, "text": t} if isinstance(t, str) else {**t, "span": n}
                for n, s in enumerate(out["text"])
                for t in splitter(s)
            ]
            out["units"] = deduplicate_units(out, units)
        else:
            out["labels"] = []
            for n, unit in enumerate(out["units"]):
                yes, rule = classifier(
                    render_unit(out, unit), out["text"][unit["span"]]["kind"]
                )
                if type(yes) is not bool or not isinstance(rule, str):
                    raise ValueError("Expected (bool, rule name)")
                out["labels"].append({"unit": n, "intent": yes, "rule": rule})
        if i < 2:
            validate(out, i + 1)
    return out
