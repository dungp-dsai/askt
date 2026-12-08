"""Wizard flow tests with injectable IO."""

from __future__ import annotations

from askt.llm.config import load_llm_config, mask_api_key
from askt.llm.doctor import run_doctor
from askt.llm.wizard import run_configure_prompt, run_wizard


def test_configure_prompt_default_yes() -> None:
    assert run_configure_prompt(default_yes=True, input_fn=lambda _: "") is True
    assert run_configure_prompt(default_yes=True, input_fn=lambda _: "n") is False


def test_wizard_cancel_decline(isolated_config_home, monkeypatch) -> None:
    monkeypatch.setattr("askt.llm.doctor.is_interactive_tty", lambda: True)
    code = run_doctor(input_fn=lambda _: "n")
    assert code == 0
    assert load_llm_config() is None
    result = run_wizard(input_fn=lambda _: (_ for _ in ()).throw(KeyboardInterrupt()))
    assert result.cancelled is True


def test_wizard_saves_unverified(isolated_config_home, monkeypatch) -> None:
    monkeypatch.setattr("askt.llm.doctor.is_interactive_tty", lambda: True)
    answers = iter(
        [
            "",  # Configure now? default yes
            "https://api.example.com/v1",
            "gpt-test",
            "n",  # verify? no
        ]
    )
    keys = iter(["sk-secret-key"])

    def input_fn(_prompt: str) -> str:
        return next(answers)

    def getpass_fn(_prompt: str) -> str:
        return next(keys)

    code = run_doctor(
        setup=False,
        non_interactive=False,
        no_verify=False,
        input_fn=input_fn,
        getpass_fn=getpass_fn,
    )
    assert code == 0
    cfg = load_llm_config()
    assert cfg is not None
    assert cfg.source == "user-config"
    assert cfg.verification == "unverified"
    assert cfg.model == "gpt-test"
    assert "sk-secret-key" not in mask_api_key(cfg.api_key)


def test_wizard_no_verify_flag(isolated_config_home, monkeypatch) -> None:
    monkeypatch.setattr("askt.llm.doctor.is_interactive_tty", lambda: True)
    answers = iter(
        [
            "https://api.example.com/v1",
            "model-x",
        ]
    )
    keys = iter(["sk-abc"])

    code = run_doctor(
        setup=True,
        no_verify=True,
        input_fn=lambda _: next(answers),
        getpass_fn=lambda _: next(keys),
    )
    assert code == 0
    cfg = load_llm_config()
    assert cfg is not None
    assert cfg.verification == "unverified"


def test_setup_keeps_key(isolated_config_home, monkeypatch) -> None:
    from askt.llm import store as llm_store

    llm_store.save_profile(
        base_url="https://api.example.com/v1",
        api_key="sk-keep-me",
        model="old-model",
        verified_at=None,
    )
    monkeypatch.setattr("askt.llm.doctor.is_interactive_tty", lambda: True)
    answers = iter(
        [
            "https://api.example.com/v1",
            "new-model",
            "n",
        ]
    )
    keys = iter([""])  # Enter keeps key

    code = run_doctor(
        setup=True,
        input_fn=lambda _: next(answers),
        getpass_fn=lambda _: next(keys),
    )
    assert code == 0
    cfg = load_llm_config()
    assert cfg is not None
    assert cfg.api_key == "sk-keep-me"
    assert cfg.model == "new-model"
