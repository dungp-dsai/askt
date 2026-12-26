"""Replayable, offline intent experiments."""

from __future__ import annotations

import json
import sys
from importlib.metadata import version
from pathlib import Path

from .labels import classify
from .text import collect
from .units import segment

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
        or report.get("schema") != 1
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
            if (
                not isinstance(row, dict)
                or not isinstance(row.get("text"), str)
                or not row["text"].strip()
            ):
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
    reader=collect,
    splitter=segment,
    classifier=None,
):
    """Replace any stage with a callable. Replay never reads source paths."""
    if (bundle is None) == (replay is None) or (start and replay is None):
        raise ValueError("Choose a bundle or a replay checkpoint")
    if start not in (None, "units", "labels"):
        raise ValueError("Unknown replay stage")
    from .supervised import Supervised

    first = 0
    if replay is not None:
        if not isinstance(replay, dict):
            raise ValueError("Invalid intent report")
        default = "labels" if "units" in replay and classifier is not None else "units"
        first = STAGES.index(start or default)
    if stop is None:
        stop = "labels" if classifier is not None else "units"
    if stop == "labels" and classifier is None:
        raise ValueError("Choose --training or --baseline to classify units")
    if stop != "labels" and classifier is not None:
        raise ValueError("Classification requires the labels stage")
    last = STAGES.index(stop)
    if first > last:
        raise ValueError("Cannot stop before replay starts")
    if replay is None:
        out = {"schema": 1, "methods": {}}
    else:
        validate(replay, first)
        out = {
            "schema": 1,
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
        if isinstance(method, Supervised):
            info.update(method.metadata)
        out["methods"][stage] = info
        if stage == "text":
            out["text"], out["notes"] = reader(Path(bundle))
        elif stage == "units":
            out["units"] = [
                {"span": n, "text": t}
                for n, s in enumerate(out["text"])
                for t in splitter(s)
            ]
        else:
            out["labels"] = []
            for n, unit in enumerate(out["units"]):
                yes, rule = classifier(unit["text"], out["text"][unit["span"]]["kind"])
                if type(yes) is not bool or not isinstance(rule, str):
                    raise ValueError("Expected (bool, rule name)")
                out["labels"].append({"unit": n, "intent": yes, "rule": rule})
        if i < 2:
            validate(out, i + 1)
    return out


def run_cli(ns):
    try:
        report = None
        if ns.replay:
            report = json.loads(Path(ns.replay).read_text(encoding="utf8"))
            if not isinstance(report, dict):
                raise ValueError("Expected a JSON object")
        classifier = classify if ns.baseline else None
        if ns.training:
            from .supervised import Supervised

            classifier = Supervised(
                json.loads(Path(ns.training).read_text(encoding="utf8"))
            )
        out = experiment(
            ns.bundle,
            classifier=classifier,
            replay=report,
            start=ns.from_stage,
            stop=ns.stop_after,
        )
        print(json.dumps(out, indent=2, sort_keys=True))
        return 0
    except ImportError as exc:
        print(
            f"{exc}. Install askt[intents] and en_core_web_sm (see docs/intent-pipeline.md)",
            file=sys.stderr,
        )
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Intent extraction failed: {exc}", file=sys.stderr)
    return 2
