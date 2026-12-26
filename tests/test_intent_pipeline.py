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
    for text in ["Request failed.", "Export", "Invalid account"]:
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
            ["Download the transcript", "summarize the transcript."],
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

    from askt.cli import main
    from askt.intents.zero_shot import NLI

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
    model = NLI()
    skill.rename(tmp_path / "moved")
    replay = experiment(replay=checkpoint, classifier=model)
    assert [x["intent"] for x in replay["labels"]] == [
        x["intent"] for x in checkpoint["labels"]
    ]
    with pytest.raises(ValueError):
        experiment(replay={**checkpoint, "schema": 2}, classifier=model)


def test_output_is_not_evidence(skill):
    from askt.extract.api import run_extract

    output = skill / "results"
    full, path = run_extract(skill, output=output)
    assert full["intent_pipeline"]["methods"]["labels"]["provider"] == "nli"
    before = path.read_bytes()
    run_extract(skill, scope="intents", output=output)
    run_extract(skill, scope="behaviors", output=output)
    assert path.read_bytes() == before
    assert run_extract(skill, output=output)[0] == full


def test_behaviors_without_parser(skill, monkeypatch):
    from askt.extract import deterministic
    from askt.extract.api import run_extract

    monkeypatch.setattr(
        deterministic, "NLI", lambda *_: pytest.fail("unexpected model load")
    )
    assert "intents" not in run_extract(skill, scope="behaviors")[0]


def test_usage_list_keeps_shared_condition():
    def split(text):
        return list(segment({"text": text, "kind": "inline"}))

    prefix = "Use when you need to "
    assert split(prefix + "create a chart, filter records, or export data.") == [
        prefix + "create a chart",
        prefix + "filter records",
        prefix + "export data.",
    ]
    text = prefix + "return JSON or CSV."
    assert split(text) == [text]


def test_hub_download_and_labels(nli_fixture, monkeypatch):
    import huggingface_hub
    from huggingface_hub.errors import EntryNotFoundError

    from askt.intents.zero_shot import NLI, entailment_index

    calls = []

    def download(repo_id, filename, revision):
        calls.append((repo_id, filename, revision))
        if not (nli_fixture / filename).exists():
            raise EntryNotFoundError("Missing")
        return str(nli_fixture / filename)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", download)
    classifier = NLI("example/model")
    assert classifier("Organize the folders", "inline")[0]
    assert calls[0] == ("example/model", "config.json", None)
    assert calls[-1] == ("example/model", "tokenizer.json", nli_fixture.name)
    assert entailment_index({"id2label": {"0": "ENTAILMENT", "1": "neutral"}}) == 0
    with pytest.raises(ValueError, match="entailment"):
        entailment_index({"id2label": {"0": "LABEL_0"}})


def test_chat_override_and_invalid_reply(tmp_path, monkeypatch):
    from askt.cli import main
    from askt.extract import registry
    from askt.extract.llm_enrich import extract
    from askt.intents import zero_shot

    monkeypatch.setattr(registry.get("llm"), "extract", extract)
    monkeypatch.setenv("ASKT_LLM_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.delenv("ASKT_LLM_MODEL", raising=False)
    (tmp_path / "SKILL.md").write_text("Create charts. Data unavailable.")

    def chat(config, messages):
        assert config.model == "local-example"
        return (
            "true"
            if json.loads(messages[1]["content"])["text"] == "Create charts."
            else "false"
        )

    monkeypatch.setattr(zero_shot, "chat_completion", chat)
    args = ["extract", str(tmp_path), "--llm", "--model", "local-example"]
    assert main(args) == 0
    report = tmp_path / ".askt" / "extract.json"
    saved = report.read_text()
    assert [i["statement"] for i in json.loads(saved)["intents"]] == ["Create charts."]
    monkeypatch.setattr(zero_shot, "chat_completion", lambda *_: "unclear")
    assert main(args) == 1
    assert report.read_text() == saved
    assert main(["extract", str(tmp_path), "--training", "data.json"]) == 2


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Users can create invoices, send reminders, or export data.",
            [
                "Users can create invoices",
                "Users can send reminders",
                "Users can export data.",
            ],
        ),
        (
            "If offline, save and encrypt the report.",
            ["If offline, save the report", "If offline, encrypt the report."],
        ),
        (
            "The tool reads files and writes reports.",
            ["The tool reads files", "The tool writes reports."],
        ),
        ("Save images and audio files.", ["Save images and audio files."]),
        (
            "Use this tool to parse XML, convert images, and generate captions.",
            [
                "Use this tool to parse XML",
                "Use this tool to convert images",
                "Use this tool to generate captions.",
            ],
        ),
        (
            "The agent must fetch and validate the data.",
            ["The agent must fetch the data", "The agent must validate the data."],
        ),
    ],
)
def test_coordination(text, expected):
    assert list(segment({"text": text, "kind": "inline"})) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Provide tools for scheduling, inventory, and order processing.",
        "The service tracks payments and refund requests.",
        "Monitor messages and spam reports.",
    ],
)
def test_noun_enumeration_is_one_proposition(text):
    assert list(segment({"text": text, "kind": "inline"})) == [text]


def test_structural_context(tmp_path):
    (tmp_path / "config.json").write_text(
        '{"requires":{"bins":["tool"]},"install":[{"kind":"apt","label":"Install tool"}]}'
    )
    (tmp_path / "main.py").write_text(
        '#!/usr/bin/python\nargs = ["--quiet", "en"]\nprint("Ready")'
    )
    (tmp_path / "main.ts").write_text('const args = ["--verbose"]; console.log("Done")')
    result = experiment(tmp_path, stop="units")
    assert {u["text"] for u in result["units"]} == {
        "Requires executable tool.",
        "Install tool",
        "Ready",
        "Done",
    }
    assert next(r for r in result["text"] if r["text"] == "tool")["path"] == [
        "requires",
        "bins",
        0,
    ]
    assert (
        next(r for r in result["text"] if r["text"] == "--verbose")["syntax"] == "array"
    )
    assert experiment(replay=result, start="units", stop="units") == result


def test_purpose_list():
    assert list(
        segment(
            {
                "kind": "inline",
                "text": "Collect logs to enable analysis, auditing, and reporting.",
            }
        )
    ) == [
        "Collect logs to enable analysis.",
        "Collect logs to enable auditing.",
        "Collect logs to enable reporting.",
    ]
