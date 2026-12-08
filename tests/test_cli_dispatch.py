"""CLI dispatch and help-text coverage."""

from __future__ import annotations

from support import run_askt


def test_help_lists_doctor_extract_generate() -> None:
    result = run_askt("--help")
    assert result.returncode == 0
    text = result.stdout.lower()
    assert "doctor" in text
    assert "extract" in text
    assert "generate" in text


def test_unknown_subcommand_fails() -> None:
    result = run_askt("not-a-command")
    assert result.returncode != 0
    assert result.stderr.strip() != ""


def test_extract_help_documents_flags() -> None:
    result = run_askt("extract", "--help")
    assert result.returncode == 0
    text = result.stdout.lower()
    assert "skill" in text
    assert "--llm" in text
    assert "--output" in text or "-o" in text
    assert "--list-engines" in text
    assert "--extractor" in text


def test_generate_help_documents_flags() -> None:
    result = run_askt("generate", "--help")
    assert result.returncode == 0
    text = result.stdout.lower()
    assert "--refresh" in text
    assert "--llm" in text
    assert "--generator" in text
    assert "--list-engines" in text


def test_doctor_help() -> None:
    result = run_askt("doctor", "--help")
    assert result.returncode == 0
    assert "doctor" in result.stdout.lower()
