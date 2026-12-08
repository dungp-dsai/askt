"""Interactive LLM setup wizard with injectable IO."""

from __future__ import annotations

import getpass
from collections.abc import Callable
from dataclasses import dataclass
from typing import TextIO

from askt.llm.config import (
    LLMConfig,
    is_local_host,
    mask_api_key,
    validate_base_url,
    validate_profile,
)

InputFn = Callable[[str], str]
GetPassFn = Callable[[str], str]


@dataclass
class WizardResult:
    cancelled: bool
    base_url: str | None = None
    api_key: str | None = None
    model: str | None = None
    verify_requested: bool = False


def _prompt_yes_no(
    message: str,
    *,
    default_yes: bool,
    input_fn: InputFn,
) -> bool:
    hint = "Y/n" if default_yes else "y/N"
    raw = input_fn(f"{message} [{hint}]: ").strip().lower()
    if not raw:
        return default_yes
    if raw in {"y", "yes"}:
        return True
    if raw in {"n", "no"}:
        return False
    return default_yes


def run_configure_prompt(*, default_yes: bool = True, input_fn: InputFn | None = None) -> bool:
    inp = input_fn or input
    return _prompt_yes_no("Configure LLM now?", default_yes=default_yes, input_fn=inp)


def prompt_yes_no(
    message: str,
    *,
    default_yes: bool,
    input_fn: InputFn | None = None,
) -> bool:
    return _prompt_yes_no(message, default_yes=default_yes, input_fn=input_fn or input)


def run_wizard(
    *,
    existing: LLMConfig | None = None,
    skip_verify_prompt: bool = False,
    input_fn: InputFn | None = None,
    getpass_fn: GetPassFn | None = None,
    stdout: TextIO | None = None,
) -> WizardResult:
    """Collect base_url, api_key, model; optionally ask to verify."""
    import sys

    inp = input_fn or input
    gp = getpass_fn or getpass.getpass
    out = stdout or sys.stdout

    try:
        default_url = existing.base_url if existing else ""
        url_prompt = f"API base URL [{default_url}]: " if default_url else "API base URL: "
        base_raw = inp(url_prompt).strip() or default_url
        base_url = validate_base_url(base_raw)
    except (EOFError, KeyboardInterrupt):
        return WizardResult(cancelled=True)
    except ValueError as exc:
        print(f"error: {exc}", file=out)
        return WizardResult(cancelled=True)

    try:
        if existing and existing.api_key:
            key_prompt = (
                f"API key [Enter keeps {mask_api_key(existing.api_key)}]: "
            )
            entered = gp(key_prompt)
            api_key = existing.api_key if entered == "" else entered.strip()
        else:
            hint = " (empty OK for localhost)" if is_local_host(base_url) else ""
            api_key = gp(f"API key{hint}: ").strip()
    except (EOFError, KeyboardInterrupt):
        return WizardResult(cancelled=True)

    try:
        default_model = existing.model if existing else ""
        model_prompt = (
            f"Model id [{default_model}]: " if default_model else "Model id: "
        )
        model = (inp(model_prompt).strip() or default_model).strip()
        validate_profile(base_url, api_key, model)
    except (EOFError, KeyboardInterrupt):
        return WizardResult(cancelled=True)
    except ValueError as exc:
        print(f"error: {exc}", file=out)
        return WizardResult(cancelled=True)

    print(
        "Privacy: connectivity checks and --llm may send data to the configured "
        "remote endpoint.",
        file=out,
    )

    if skip_verify_prompt:
        verify_requested = False
    else:
        try:
            verify_requested = _prompt_yes_no(
                "Verify connectivity now?",
                default_yes=True,
                input_fn=inp,
            )
        except (EOFError, KeyboardInterrupt):
            return WizardResult(cancelled=True)

    return WizardResult(
        cancelled=False,
        base_url=base_url,
        api_key=api_key,
        model=model,
        verify_requested=verify_requested,
    )
