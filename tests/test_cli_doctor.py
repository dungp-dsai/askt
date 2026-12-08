"""CLI doctor tests."""

from __future__ import annotations

import pytest

from askt.cli import main
from askt.llm import store as llm_store
from askt.llm.config import load_llm_config
from askt.llm.doctor import run_doctor
from support import run_askt


def test_doctor_missing_config(isolated_config_home, monkeypatch: pytest.MonkeyPatch) -> None:
    result = run_askt("doctor", "--non-interactive")
    assert result.returncode == 0
    assert "NOT ready" in result.stdout
    assert "Deterministic" in result.stdout
    assert "askt doctor" in result.stdout


def test_doctor_ready_env(
    isolated_config_home, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("ASKT_LLM_BASE_URL", "https://api.example.com/v1")
    monkeypatch.setenv("ASKT_LLM_API_KEY", "sk-test")
    monkeypatch.setenv("ASKT_LLM_MODEL", "gpt-test")
    code = main(["doctor", "--non-interactive"])
    out = capsys.readouterr().out
    assert code == 0
    assert "configured" in out.lower() or "ready" in out.lower()
    assert "gpt-test" in out
    assert "source: environment" in out


def test_doctor_noninteractive_no_prompt(isolated_config_home) -> None:
    result = run_askt("doctor", "--non-interactive")
    assert result.returncode == 0
    assert "Configure" not in result.stdout


def test_doctor_setup_without_tty_fails(isolated_config_home) -> None:
    result = run_askt("doctor", "--setup", "--non-interactive")
    assert result.returncode != 0
    assert "TTY" in result.stderr or "interactive" in result.stderr.lower()


def test_doctor_help_documents_flags() -> None:
    result = run_askt("doctor", "--help")
    assert result.returncode == 0
    text = result.stdout.lower()
    assert "--setup" in text
    assert "--non-interactive" in text
    assert "--no-verify" in text


def test_doctor_status_only_when_configured(isolated_config_home, monkeypatch) -> None:
    llm_store.save_profile(
        base_url="https://api.example.com/v1",
        api_key="sk-file",
        model="file-model",
        verified_at=None,
    )
    monkeypatch.setattr("askt.llm.doctor.is_interactive_tty", lambda: True)
    calls = {"n": 0}

    def boom(_p: str) -> str:
        calls["n"] += 1
        raise AssertionError("wizard should not run")

    code = run_doctor(setup=False, input_fn=boom, getpass_fn=boom)
    assert code == 0
    assert calls["n"] == 0


def test_doctor_file_source_in_report(isolated_config_home, monkeypatch, capsys) -> None:
    llm_store.save_profile(
        base_url="https://api.example.com/v1",
        api_key="sk-file",
        model="file-model",
        verified_at=None,
    )
    code = main(["doctor", "--non-interactive"])
    out = capsys.readouterr().out
    assert code == 0
    assert "source: user-config" in out
    assert "config:" in out
    assert load_llm_config() is not None
