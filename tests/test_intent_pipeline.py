"""Offline integration tests. CI installs the optional extra and English model."""

import json

import pytest

from askt.intents import experiment
from askt.intents.labels import classify
from askt.intents.units import segment

pytest.importorskip("en_core_web_sm")
pytest.importorskip("tree_sitter_javascript")


@pytest.fixture
def skill(tmp_path):
    root = tmp_path / "accounting"
    root.mkdir()
    (root / "SKILL.md").write_text(
        "---\nname: ledger\ndescription: Validate invoices.\n---\n# Export\n\n- If records exist, fetch records and return JSON.\n- Request failed.\n",
        encoding="utf8",
    )
    (root / "references").mkdir()
    (root / "references" / "policy.yaml").write_text(
        "rule: Never expose customer names.", encoding="utf8"
    )
    (root / "actions.py").write_text(
        '"""Create invoices."""\n# Send a receipt.\nraise RuntimeError("Invalid account")\nprint(f"Verify café {account}")',
        encoding="utf8",
    )
    (root / "panel.tsx").write_text(
        "const x = <div>Review invoices.</div>", encoding="utf8"
    )
    (root / "queue.ts").write_text(
        "const job: string = `Validate José ${id}`; // Retry the job.", encoding="utf8"
    )
    (root / "notify.js").write_text(
        '/* Do not delete files. */ console.log("Notify the user.");', encoding="utf8"
    )
    return root


def test_bundle(skill):
    result = experiment(skill, classifier=classify)
    assert not result["notes"]
    spans = result["text"]
    assert {s["file"] for s in spans} == {
        "SKILL.md",
        "actions.py",
        "references/policy.yaml",
        "queue.ts",
        "notify.js",
        "panel.tsx",
    }
    assert {s["text"] for s in spans} >= {
        "Validate José {...}",
        "Verify café {...}",
        "Review invoices.",
        "Retry the job.",
        "Send a receipt.",
        "Never expose customer names.",
    }
    labels = {
        u["text"]: label["intent"]
        for u, label in zip(result["units"], result["labels"], strict=True)
    }
    for text in [
        "Create invoices.",
        "Do not delete files.",
        "Notify the user.",
        "Validate invoices.",
        "If records exist, return JSON.",
    ]:
        assert labels[text]
    for text in ["Request failed.", "ledger", "Export", "Invalid account"]:
        assert not labels[text]
    assert next(s for s in spans if s["text"].startswith("If records"))["line"] == 7
    assert experiment(classifier=classify, replay=result, start="units") == result
    assert experiment(classifier=classify, replay=result) == result


@pytest.mark.parametrize(
    "text,expected",
    [
        (
            "If processing fails, retry and notify the user.",
            ["If processing fails, retry", "If processing fails, notify the user."],
        ),
        (
            "The agent must display an error and terminate the process.",
            [
                "The agent must display an error",
                "The agent must terminate the process.",
            ],
        ),
        (
            "Save files and notify users when ready.",
            ["Save files when ready.", "notify users when ready."],
        ),
        ("Do not save files and folders.", ["Do not save files and folders."]),
        ("Return CSV or JSON.", ["Return CSV or JSON."]),
        ("Fetch reports. Send receipts.", ["Fetch reports.", "Send receipts."]),
        (
            "Download and summarize the transcript.",
            ["Download and summarize the transcript."],
        ),
    ],
)
def test_units(text, expected):
    assert list(segment({"text": text, "kind": "inline"})) == expected


@pytest.mark.parametrize(
    "text,yes",
    [
        ("The assistant must preserve formatting.", True),
        ("Never delete backups.", True),
        ("Report generated.", False),
        ("Paraphrase complex passages for a non-expert audience", True),
        (
            "This skill is primarily live-agent oriented; it has little or no local scripting.",
            False,
        ),
        ("Job failed.", False),
        ("Can I retry?", False),
        ("If the queue is full, retry later.", True),
        ("Send a receipt.", True),
        ("The agent can translate messages.", True),
        ("xyz", False),
    ],
)
def test_labels(text, yes):
    assert classify(text, "string")[0] is yes


def test_boundaries(skill, tmp_path):
    (skill / "broken.ts").write_text("const missing = ;")
    (skill / "invalid.txt").write_bytes(b"\xff")
    (skill / "large.md").write_bytes(b"x" * 1000001)
    (skill / "data.json").write_text('{"task":"Generate charts."}')
    (skill / ".askt").mkdir()
    (skill / ".askt" / "ignored.md").write_text("ignored")
    outside = tmp_path / "private.txt"
    outside.write_text("private")
    (skill / "linked.txt").symlink_to(outside)
    (skill / "sub").symlink_to(tmp_path, target_is_directory=True)
    report = experiment(skill, stop="text")
    assert {n.split(":")[0] for n in report["notes"]} == {
        "broken.ts",
        "invalid.txt",
        "linked.txt",
        "large.md",
    }
    texts = {s["text"] for s in report["text"]}
    assert "Generate charts." in texts
    assert not texts & {"private", "ignored"}


def test_integrated_extract(skill, tmp_path):
    from importlib.resources import files

    from askt.cli import main
    from askt.intents.supervised import Supervised

    def load(name):
        return json.loads((skill / ".askt" / f"{name}.json").read_text())

    assert main(["intents", str(skill)]) == 2
    assert main(["extract", str(skill), "--intents-only", "--behaviors-only"]) == 2
    assert main(["extract", str(skill), "--intents-only"]) == 0
    partial = load("intents")
    assert "behaviors" not in partial and "undeclared" not in partial
    assert not (skill / ".askt" / "extract.json").exists()
    assert main(["extract", str(skill), "--behaviors-only"]) == 0
    assert "intent_pipeline" not in load("behaviors") and "intents" not in load(
        "behaviors"
    )
    legacy = {**partial, "intents": []}
    del legacy["intent_pipeline"]
    (skill / ".askt" / "extract.json").write_text(json.dumps(legacy))
    assert main(["generate", str(skill)]) == 0
    full = load("extract")
    assert full["intents"] == partial["intents"]
    assert full["behaviors"] == load("behaviors")["behaviors"]
    assert any(i["source"]["file"].endswith(".ts") for i in full["intents"])
    checkpoint = full["intent_pipeline"]
    model = Supervised(
        json.loads(files("askt.intents").joinpath("starter.json").read_text())
    )
    skill.rename(tmp_path / "moved")
    replay = experiment(replay=checkpoint, classifier=model)
    assert [x["intent"] for x in replay["labels"]] == [
        x["intent"] for x in checkpoint["labels"]
    ]
    with pytest.raises(ValueError):
        experiment(replay={**checkpoint, "schema": 2}, classifier=model)


def test_supervised(skill):
    from askt.intents.supervised import Supervised

    rows = [
        {"text": "Export drawings.", "intent": True},
        {"text": "Drawing unavailable.", "intent": False},
    ]
    units = experiment(skill)
    assert "labels" not in units
    model = Supervised(rows)
    assert model("Export drawings.", "string")[0]
    assert not model("Drawing unavailable.", "string")[0]
    a = experiment(replay=units, classifier=model)
    assert a == experiment(replay=units, classifier=Supervised(rows[::-1]))
    assert a["methods"]["labels"]["examples"] == 2
    assert all(label["rule"] == "linear-svm" for label in a["labels"])
    with pytest.raises(ValueError, match="training"):
        experiment(skill, stop="labels")
    for invalid in [rows[:1], rows * 2, [{"text": "x", "intent": "no"}], {}]:
        with pytest.raises(ValueError):
            Supervised(invalid)


def test_training_and_output_are_not_evidence(skill):
    from askt.extract.api import run_extract

    training = skill / "labels.json"
    training.write_text(
        json.dumps(
            [
                {"text": "Notify the user.", "intent": True},
                {"text": "Request failed.", "intent": False},
            ]
        )
    )
    output = skill / "results"
    full, path = run_extract(skill, training=training, output=output)
    assert full["intent_pipeline"]["methods"]["labels"]["source"] == "custom"
    assert all(
        span["file"] != "labels.json" for span in full["intent_pipeline"]["text"]
    )
    before = path.read_bytes()
    run_extract(skill, scope="intents", training=training, output=output)
    run_extract(skill, scope="behaviors", output=output)
    assert path.read_bytes() == before
    assert run_extract(skill, training=training, output=output)[0] == full


def test_behaviors_without_parser(skill, monkeypatch):
    from askt.extract import deterministic
    from askt.extract.api import run_extract

    monkeypatch.setattr(
        deterministic, "Supervised", lambda *_: pytest.fail("unexpected model load")
    )
    assert "intents" not in run_extract(skill, scope="behaviors")[0]
