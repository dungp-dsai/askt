"""Offline integration tests. CI installs the optional extra and English model."""

import json

import pytest

from askt.intents import experiment, render_unit
from askt.intents.labels import classify
from askt.intents.units import segment

pytest.importorskip("en_core_web_sm")
pytest.importorskip("tree_sitter_javascript")


def atomic(text):
    return [u["text"] for u in segment({"text": text, "kind": "inline"})]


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
        render_unit(result, u): label["intent"]
        for u, label in zip(result["units"], result["labels"], strict=True)
    }
    for text in [
        "Create invoices.",
        "Do not delete files.",
        "Notify the user.",
        "Validate invoices.",
        "If records exist, fetch records.",
        "If records exist, return JSON.",
    ]:
        assert labels[text]
    assert not labels["Request failed."]
    # Structural headings and bare noun error fragments are filtered before labeling.
    assert "Export" not in labels
    assert "Invalid account" not in labels
    assert next(s for s in spans if s["text"].startswith("If records"))["line"] == 7
    assert experiment(classifier=classify, replay=result, start="units") == result
    assert experiment(classifier=classify, replay=result) == result


@pytest.mark.parametrize(
    "text,expected",
    [
        (
            "If processing fails, retry and notify the user.",
            [
                "If processing fails, retry.",
                "If processing fails, notify the user.",
            ],
        ),
        (
            "The agent must display an error and terminate the process.",
            [
                "The agent must display an error.",
                "The agent must terminate the process.",
            ],
        ),
        (
            "Save files and notify users when ready.",
            [
                "Save files when ready.",
                "Notify users when ready.",
            ],
        ),
        ("Do not save files and folders.", ["Do not save files and folders."]),
        ("Return CSV or JSON.", ["Return CSV or JSON."]),
        ("Fetch reports. Send receipts.", ["Fetch reports.", "Send receipts."]),
        (
            "Download and summarize the transcript.",
            [
                "Download the transcript.",
                "Summarize the transcript.",
            ],
        ),
        (
            "Watch YouTube URLs via CLI scripts and report download errors.",
            [
                "Watch YouTube URLs via CLI scripts.",
                "Report download errors.",
            ],
        ),
        (
            "Download or fetch video metadata and write JSON output to stdout",
            [
                "Download or fetch video metadata",
                "Write JSON output to stdout",
            ],
        ),
        (
            "If subtitles are unavailable, notify the user and do not invent a transcript.",
            [
                "If subtitles are unavailable, notify the user.",
                "If subtitles are unavailable, do not invent a transcript.",
            ],
        ),
        (
            "Do not delete files and do not overwrite configs.",
            [
                "Do not delete files.",
                "Do not overwrite configs.",
            ],
        ),
        (
            "The CLI validates input and the server sends notifications.",
            [
                "The CLI validates input.",
                "The server sends notifications.",
            ],
        ),
    ],
)
def test_units(text, expected):
    assert atomic(text) == expected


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
        experiment(replay={**checkpoint, "schema": 3}, classifier=model)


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
    prefix = "Use when you need to "
    assert atomic(prefix + "create a chart, filter records, or export data.") == [
        prefix + "create a chart.",
        prefix + "filter records.",
        prefix + "export data.",
    ]
    text = prefix + "return JSON or CSV."
    assert atomic(text) == [text]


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
                "Users can create invoices.",
                "Users can send reminders.",
                "Users can export data.",
            ],
        ),
        (
            "If offline, save and encrypt the report.",
            [
                "If offline, save the report.",
                "If offline, encrypt the report.",
            ],
        ),
        (
            "The tool reads files and writes reports.",
            [
                "The tool reads files.",
                "The tool writes reports.",
            ],
        ),
        ("Save images and audio files.", ["Save images and audio files."]),
        (
            "Use this tool to parse XML, convert images, and generate captions.",
            [
                "Use this tool to parse XML.",
                "Use this tool to convert images.",
                "Use this tool to generate captions.",
            ],
        ),
        (
            "The agent must fetch and validate the data.",
            [
                "The agent must fetch the data.",
                "The agent must validate the data.",
            ],
        ),
    ],
)
def test_coordination(text, expected):
    assert atomic(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Provide tools for scheduling, inventory, and order processing.",
        "The service tracks payments and refund requests.",
        "Monitor messages and spam reports.",
        "Fetches transcripts from YouTube videos for summarization, Q&A, and content extraction.",
        "Print version and exit",
    ],
)
def test_noun_enumeration_is_one_proposition(text):
    assert atomic(text) == [text]


def test_structural_context_filters_noise(tmp_path):
    (tmp_path / "config.json").write_text(
        json.dumps(
            {
                "name": "demo",
                "version": "1.2.3",
                "license": "MIT",
                "requires": {"bins": ["tool"]},
                "dependencies": {"spacy": "^3.8.0"},
                "install": [{"kind": "apt", "label": "Install tool"}],
            }
        )
    )
    (tmp_path / "main.py").write_text(
        '#!/usr/bin/python\n'
        '# noqa: E501\n'
        '# Copyright 2026 Example Corp.\n'
        'import re\n'
        'PAT = re.compile(r"^(?:must|shall)\\s+\\w+")\n'
        'args = ["--quiet", "en"]\n'
        'print("Ready")\n'
        'print("Notify the user on failure.")\n'
    )
    (tmp_path / "main.tsx").write_text(
        '// eslint-disable-next-line no-console\n'
        'const cls = <div className="flex items-center gap-2">Review report.</div>;\n'
        'const args = ["--verbose"]; console.log("Done");\n'
    )
    result = experiment(tmp_path, stop="units")
    assert {render_unit(result, u) for u in result["units"]} == {
        "Install tool",
        "Notify the user on failure.",
        "Review report.",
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
    assert atomic("Collect logs to enable analysis, auditing, and reporting.") == [
        "Collect logs to enable analysis.",
        "Collect logs to enable auditing.",
        "Collect logs to enable reporting.",
    ]
    assert atomic("Enable indexing, search, and export.") == [
        "Enable indexing.",
        "Enable search.",
        "Enable export.",
    ]


def test_extract_offsets_and_replay(tmp_path):
    text = "Fetch café logs. Save files or export files."
    (tmp_path / "task.md").write_text(text)
    report = experiment(tmp_path, stop="units")
    assert report["text"][0]["text"] == text
    assert report["units"] == [
        {
            "span": 0,
            "sentence": [0, 16],
            "target": [0, 16],
            "text": "Fetch café logs.",
        },
        {
            "span": 0,
            "sentence": [17, 44],
            "target": [17, 27],
            "text": "Save files.",
        },
        {
            "span": 0,
            "sentence": [17, 44],
            "target": [31, 43],
            "text": "Export files.",
        },
    ]
    assert render_unit(report, report["units"][2]) == "Export files."
    report["units"][2]["target"] = [0, 43]
    with pytest.raises(ValueError, match="target offsets"):
        experiment(replay=report, classifier=classify)


def test_preserve_shared_context():
    text = "If offline, save and encrypt the report."
    units = list(segment({"text": text, "kind": "inline"}))
    assert len(units) == 2
    for unit in units:
        assert text[slice(*unit["sentence"])] == text
    assert [u["text"] for u in units] == [
        "If offline, save the report.",
        "If offline, encrypt the report.",
    ]
    assert atomic("Compare old and new records.") == ["Compare old and new records."]


def test_shared_object_and_purpose_targets():
    assert atomic("Open and inspect the archive.") == [
        "Open the archive.",
        "Inspect the archive.",
    ]
    assert atomic("Use when you need to create a chart or filter records.") == [
        "Use when you need to create a chart.",
        "Use when you need to filter records.",
    ]
    assert atomic("If storage is full, return an error.") == [
        "If storage is full, return an error."
    ]
    assert atomic("Save files when asked to open and inspect them.") == [
        "Save files when asked to open and inspect them."
    ]


def test_markdown_noise_filtered_and_inline_normalized(tmp_path):
    (tmp_path / "SKILL.md").write_text(
        "---\n"
        "name: demo-skill\n"
        "version: 1.0.0\n"
        "license: MIT\n"
        "description: Watch URLs via CLI scripts and report download errors.\n"
        "---\n\n"
        "# Demo Skill\n\n"
        "![CI](https://example.com/badge.svg)\n\n"
        "## Table of contents\n\n"
        "- [Usage](#usage)\n"
        "- [Options](#options)\n\n"
        "## Usage\n\n"
        "```bash\n"
        "pip install askt\n"
        "askt extract ./demo-skill\n"
        "```\n\n"
        "| Flag | Command |\n"
        "| --- | --- |\n"
        "| Validate input | `askt extract` |\n\n"
        "<!-- HTML comment noise -->\n\n"
        "**Note:** Contrast the [actual fixture](../tests/SKILL.md) before exporting. "
        'On a TTY, prompt "Continue now? [Y/n]" and save the result.\n',
        encoding="utf8",
    )
    report = experiment(tmp_path, stop="units")
    units = [render_unit(report, u) for u in report["units"]]
    assert units == [
        "Watch URLs via CLI scripts.",
        "Report download errors.",
        "Validate input",
        "Note: Contrast the actual fixture before exporting.",
        'On a TTY, prompt "Continue now? [Y/n]" and save the result.',
    ]


def test_fixture_skills_clean_candidates(youtube_skill, summarizer_skill):
    yt = experiment(youtube_skill, stop="units")
    yt_units = [render_unit(yt, u) for u in yt["units"]]
    assert "YouTube Watcher" not in yt_units
    assert "Requirements" not in yt_units
    assert "Capabilities" not in yt_units
    assert "YouTube URL" not in yt_units
    assert "Optional output path" not in yt_units
    assert "invalid URL" not in yt_units
    assert "Watch YouTube URLs via CLI scripts." in yt_units
    assert "Report download errors." in yt_units
    assert "Download or fetch video metadata" in yt_units
    assert "Write JSON output to stdout" in yt_units
    assert "Exit non-zero when the URL is invalid" in yt_units
    assert "Print stderr when the URL is invalid" in yt_units

    sm = experiment(summarizer_skill, stop="units")
    sm_units = [render_unit(sm, u) for u in sm["units"]]
    assert "Text Summarizer" not in sm_units
    assert "Capabilities" not in sm_units
    assert "Notes" not in sm_units
    assert "Summarize long documents." in sm_units
    assert "Answer user questions in natural language." in sm_units


def test_deduplicate_exact_candidates(tmp_path):
    (tmp_path / "SKILL.md").write_text(
        "---\n"
        "name: dedup-demo\n"
        "description: Validate invoices.\n"
        "---\n\n"
        "-   validate   invoices\n"
        "- Validate invoices!\n"
        "- Do not validate invoices.\n"
        "- Validate invoices?\n",
        encoding="utf8",
    )
    (tmp_path / "check.py").write_text(
        '"""Validate invoices."""\n'
        '# "Validate" — invoices.\n',
        encoding="utf8",
    )
    report = experiment(tmp_path, stop="units")
    units = [render_unit(report, u) for u in report["units"]]
    assert units == [
        "Validate invoices.",
        "Do not validate invoices.",
        "Validate invoices?",
    ]
    assert report["text"][report["units"][0]["span"]]["file"] == "SKILL.md"
    assert experiment(replay=report, start="units", stop="units") == report


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Error: yt-dlp not found. Please install it.",
            ["Error: yt-dlp not found. Please install it."],
        ),
        (
            "Error: API key missing. Set OPENAI_API_KEY.",
            ["Error: API key missing. Set OPENAI_API_KEY."],
        ),
        (
            "Download the video. Then convert it to MP3.",
            ["Download the video. Then convert it to MP3."],
        ),
        (
            "Validate the schema. Otherwise, reject the request.",
            ["Validate the schema. Otherwise, reject the request."],
        ),
        (
            "Extract the archive. Delete its temporary directory.",
            ["Extract the archive. Delete its temporary directory."],
        ),
        (
            "Check the API key. If it is missing, exit non-zero.",
            ["Check the API key. If it is missing, exit non-zero."],
        ),
        (
            "Pass --verbose. This flag enables debug output.",
            ["Pass --verbose. This flag enables debug output."],
        ),
        (
            "Fetch the config file. Do not edit this file.",
            ["Fetch the config file. Do not edit this file."],
        ),
        (
            "Validate the input. Do not skip that.",
            ["Validate the input. Do not skip that."],
        ),
        (
            "This skill is primarily live-agent oriented; it has little or no local scripting.",
            ["This skill is primarily live-agent oriented; it has little or no local scripting."],
        ),
        # Independent follow-ups (dummy 'it', intra-sentence bound pronoun, self-ref 'This skill') stay separate.
        (
            "Fetch reports. It is required to validate input.",
            ["Fetch reports.", "It is required to validate input."],
        ),
        (
            "Save files when asked to open and inspect them. Send notifications.",
            ["Save files when asked to open and inspect them.", "Send notifications."],
        ),
        (
            "Check the docs. This skill is primarily live-agent oriented.",
            ["Check the docs.", "This skill is primarily live-agent oriented."],
        ),
        # Coordinated clauses where clause 2 contains an unbound anaphor stay intact.
        (
            "Read the output and summarize it for the user.",
            ["Read the output and summarize it for the user."],
        ),
        (
            "The agent must read the output and summarize it for the user.",
            ["The agent must read the output and summarize it for the user."],
        ),
        (
            "The script loads the file. The script parses it.",
            ["The script loads the file. The script parses it."],
        ),
        (
            "Download the files and archive them.",
            ["Download the files and archive them."],
        ),
        (
            "Parse the input and validate its schema.",
            ["Parse the input and validate its schema."],
        ),
        # Guard-bound pronouns still split cleanly because the antecedent is carried.
        (
            "If errors occur, log them and notify the user.",
            ["If errors occur, log them.", "If errors occur, notify the user."],
        ),
    ],
)
def test_anaphora_and_discourse_coalescing(text, expected):
    assert atomic(text) == expected


def test_collect_exclude_patterns(tmp_path):
    (tmp_path / "SKILL.md").write_text("Summarize documents accurately.\n")
    (tmp_path / "skill-card.md").write_text("Publish the catalog card.\n")
    refs = tmp_path / "references"
    refs.mkdir()
    (refs / "skill-card.md").write_text("Publish the nested catalog card.\n")
    (refs / "guide.md").write_text("Explain configuration options clearly.\n")
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "notes.txt").write_text("Keep scratch notes short.\n")
    (docs / "extra.md").write_text("Provide extra examples.\n")
    drafts = tmp_path / "drafts"
    drafts.mkdir()
    (drafts / "wip.md").write_text("Draft an unfinished workflow.\n")

    def files_for(exclude):
        report = experiment(tmp_path, stop="text", exclude=exclude)
        assert not report["notes"]
        return {span["file"] for span in report["text"]}

    # Basename matches at root and nested paths
    assert files_for(("skill-card.md",)) == {
        "SKILL.md",
        "references/guide.md",
        "docs/notes.txt",
        "docs/extra.md",
        "drafts/wip.md",
    }

    # Relative path targets only that path
    assert "references/guide.md" not in files_for(("references/guide.md",))
    assert "references/skill-card.md" in files_for(("references/guide.md",))

    # Globs match extension and directory patterns
    after_globs = files_for(("*.txt", "docs/*.md"))
    assert "docs/notes.txt" not in after_globs
    assert "docs/extra.md" not in after_globs
    assert "SKILL.md" in after_globs

    # Directory name (with or without trailing slash) prunes subtree
    assert "drafts/wip.md" not in files_for(("drafts/",))
    assert "drafts/wip.md" not in files_for(("drafts",))

    # Absolute path string excludes only the exact file
    after_abs = files_for((str(tmp_path / "skill-card.md"),))
    assert "skill-card.md" not in after_abs
    assert "references/skill-card.md" in after_abs
