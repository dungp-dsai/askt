"""CLI extract tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from askt.cli import main
from support import run_askt


def test_extract_valid_skill(clean_askt: Path) -> None:
    result = run_askt("extract", str(clean_askt))
    assert result.returncode == 0, result.stderr
    assert "extract complete" in result.stdout.lower()
    artifact = clean_askt / ".askt" / "extract.json"
    assert artifact.is_file()
    data = json.loads(artifact.read_text(encoding="utf-8"))
    assert data["engine"]["name"]
    assert data["intents"]
    assert data["schema_version"] == "1.0.0"
    # scripts present → behaviors expected
    assert data["behaviors"]


def test_extract_second_skill(clean_summarizer: Path) -> None:
    result = run_askt("extract", str(clean_summarizer))
    assert result.returncode == 0, result.stderr
    data = json.loads((clean_summarizer / ".askt" / "extract.json").read_text())
    assert data["intents"]


def test_extract_invalid_path(tmp_path: Path) -> None:
    missing = tmp_path / "nope"
    result = run_askt("extract", str(missing))
    assert result.returncode != 0
    assert result.stderr.strip() != ""


def test_extract_llm_without_config_fails(clean_askt: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "ASKT_LLM_BASE_URL",
        "ASKT_LLM_API_KEY",
        "ASKT_LLM_MODEL",
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "OPENAI_MODEL",
        "OPENAI_API_BASE",
    ):
        monkeypatch.delenv(key, raising=False)
    code = main(["extract", str(clean_askt), "--llm"])
    assert code != 0


def test_extract_llm_privacy_warning(
    clean_askt: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("ASKT_LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("ASKT_LLM_API_KEY", "test-key")
    monkeypatch.setenv("ASKT_LLM_MODEL", "test-model")

    def fake_extract(skill, *, llm_config=None):
        from askt.extract import deterministic as det

        payload = det.extract(skill)
        payload["mode"] = "llm"
        payload["engine"] = {"name": "llm", "version": "0.1.0"}
        return payload

    from askt.extract import registry

    registry._REGISTRY.clear()
    registry._DEFAULT = None
    registry.ensure_builtins()
    registry.get("llm").extract = fake_extract  # type: ignore[method-assign]

    code = main(["extract", str(clean_askt), "--llm"])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert "Warning" in captured.err or "remote" in captured.err.lower()


def test_extract_exclude_repeatable_files(clean_summarizer: Path) -> None:
    (clean_summarizer / "skill-card.md").write_text(
        "Always emit catalog badges for marketing listings.\n", encoding="utf-8"
    )
    refs = clean_summarizer / "references"
    refs.mkdir()
    (refs / "notes.md").write_text(
        "Always log verbose debug telemetry.\n", encoding="utf-8"
    )

    result = run_askt(
        "extract",
        str(clean_summarizer),
        "--exclude",
        "skill-card.md",
        "--exclude",
        "references/*.md",
    )
    assert result.returncode == 0, result.stderr
    data = json.loads((clean_summarizer / ".askt" / "extract.json").read_text())
    text_files = {span["file"] for span in data["intent_pipeline"]["text"]}
    intent_files = {i["source"]["file"] for i in data["intents"]}
    assert "SKILL.md" in text_files
    assert "skill-card.md" not in text_files
    assert "references/notes.md" not in text_files
    assert "skill-card.md" not in intent_files
    assert "references/notes.md" not in intent_files


def test_extract_exclude_behaviors_script(clean_askt: Path) -> None:
    helper = clean_askt / "scripts" / "helper.py"
    helper.write_text(
        'import subprocess\nsubprocess.run(["echo", "hi"], check=True)\n',
        encoding="utf-8",
    )

    result = run_askt(
        "extract",
        str(clean_askt),
        "--behaviors-only",
        "--exclude",
        "scripts/helper.py",
    )
    assert result.returncode == 0, result.stderr
    data = json.loads((clean_askt / ".askt" / "behaviors.json").read_text())
    behavior_files = {b["source"]["file"] for b in data["behaviors"]}
    assert behavior_files
    assert "scripts/helper.py" not in behavior_files

