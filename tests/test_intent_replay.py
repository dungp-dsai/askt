"""These API tests must also work without the optional parser libraries."""

import json

import pytest

from askt.intents import experiment


def test_swap_and_replay():
    def reader(root):
        return [
            {"file": "x.md", "line": 1, "kind": "inline", "text": "Bake bread."}
        ], []

    def splitter(span):
        yield span["text"]

    def baseline(text, kind):
        return False, "baseline"

    def alternate(text, kind):
        return text.startswith("Bake"), "candidate"

    first = experiment(".", reader=reader, splitter=splitter, classifier=baseline)
    saved = json.dumps(first)
    second = experiment(replay=json.loads(saved), classifier=alternate)
    assert first["units"] == second["units"]
    assert first["labels"][0]["intent"] is False
    assert second["labels"] == [{"unit": 0, "intent": True, "rule": "candidate"}]
    assert first["methods"]["labels"] != second["methods"]["labels"]
    assert json.dumps(first) == saved
    second["units"][0]["span"] = -1
    with pytest.raises(ValueError, match="span reference"):
        experiment(replay=second, classifier=baseline)


def test_replay_requires_prerequisites():
    with pytest.raises(ValueError, match="Missing units"):
        experiment(
            replay={"schema": 1, "notes": [], "methods": {"text": {}}, "text": []},
            start="labels",
            classifier=lambda text, kind: (False, "constant"),
        )
    with pytest.raises(ValueError, match="bundle or a replay"):
        experiment(".", start="units")


def test_legacy_text_units_replay_without_parser():
    checkpoint = {
        "schema": 1,
        "methods": {"text": {}, "units": {}},
        "notes": [],
        "text": [
            {
                "file": "x.md",
                "line": 1,
                "kind": "inline",
                "text": "Open and read files.",
            }
        ],
        "units": [{"span": 0, "text": "Open files."}],
    }
    result = experiment(
        replay=checkpoint, classifier=lambda t, k: (t == "Open files.", "legacy")
    )
    assert result["labels"][0]["intent"]
