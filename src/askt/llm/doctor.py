"""Doctor readiness report and interactive setup orchestration."""

from __future__ import annotations

import sys
from importlib.util import find_spec
from typing import TextIO

from askt.llm.config import (
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MODEL,
    ENV_PRIVACY_ACK,
    LLMConfig,
    load_llm_config,
    mask_api_key,
    missing_fields,
)
from askt.llm.paths import llm_config_path
from askt.llm.store import save_profile
from askt.llm.verify import verify_connectivity
from askt.llm.wizard import prompt_yes_no, run_configure_prompt, run_wizard


def _llm_status_label(cfg: LLMConfig | None) -> str:
    if cfg is None:
        return "NOT ready"
    if cfg.verification == "verified":
        return "configured (verified)"
    return "configured (unverified)"


def readiness_lines(cfg: LLMConfig | None = None) -> list[str]:
    if cfg is None:
        cfg = load_llm_config()
    lines = [
        "askt doctor — LLM / mode readiness",
        "",
        "Deterministic extraction: English parser installed. Local NLI may download model files on first use."
        if find_spec("en_core_web_sm")
        else "Deterministic intent extraction requires en_core_web_sm (see README.md)",
    ]
    if cfg is None:
        missing = missing_fields()
        lines.append("LLM-assisted mode (--llm): NOT ready")
        lines.append(f"  Missing: {', '.join(missing)}")
        lines.append(
            f"  Set {ENV_BASE_URL}, {ENV_API_KEY}, {ENV_MODEL} "
            "(OpenAI-compatible; NVIDIA Build–style endpoints work the same)"
        )
        lines.append("  Or run: askt doctor   # interactive setup on a TTY")
    else:
        lines.append(f"LLM-assisted mode (--llm): {_llm_status_label(cfg)}")
        lines.append(f"  source: {cfg.source}")
        lines.append(f"  base_url: {cfg.base_url}")
        lines.append(f"  model: {cfg.model}")
        lines.append(f"  api_key: {mask_api_key(cfg.api_key)}")
        if cfg.source == "user-config":
            lines.append(f"  config: {cfg.config_path or llm_config_path()}")
        if cfg.privacy_ack:
            lines.append(f"  privacy warning: suppressed ({ENV_PRIVACY_ACK})")
        else:
            lines.append(
                f"  privacy warning: will show on --llm "
                f"(set {ENV_PRIVACY_ACK}=1 to suppress)"
            )
    return lines


def doctor_report(cfg: LLMConfig | None = None) -> str:
    return "\n".join(readiness_lines(cfg)) + "\n"


def is_interactive_tty() -> bool:
    return bool(sys.stdin.isatty() and sys.stdout.isatty())


def run_doctor(
    *,
    setup: bool = False,
    non_interactive: bool = False,
    no_verify: bool = False,
    input_fn=None,
    getpass_fn=None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Run doctor status and optional interactive setup. Returns exit code."""
    out = stdout or sys.stdout
    err = stderr or sys.stderr
    interactive = is_interactive_tty() and not non_interactive

    if setup and not interactive:
        print(
            "error: --setup requires an interactive TTY "
            "(omit --non-interactive / use a real terminal)",
            file=err,
        )
        return 1

    cfg = load_llm_config()
    out.write(doctor_report(cfg))

    if not interactive:
        return 0

    if cfg is not None and not setup:
        return 0

    if cfg is None and not setup:
        try:
            if not run_configure_prompt(default_yes=True, input_fn=input_fn):
                return 0
        except (EOFError, KeyboardInterrupt):
            print("", file=out)
            return 0

    existing = cfg if setup else None
    result = run_wizard(
        existing=existing,
        skip_verify_prompt=no_verify,
        input_fn=input_fn,
        getpass_fn=getpass_fn,
        stdout=out,
    )
    if result.cancelled:
        print("Setup cancelled; previous configuration unchanged.", file=out)
        return 0

    assert result.base_url and result.model is not None and result.api_key is not None
    verified_at: str | None = None
    if result.verify_requested:
        trial = LLMConfig(
            base_url=result.base_url,
            api_key=result.api_key,
            model=result.model,
            source="user-config",
            verification="unverified",
        )
        print("Verifying connectivity…", file=out)
        vr = verify_connectivity(trial)
        if vr.ok:
            verified_at = vr.checked_at
            print("Verification succeeded.", file=out)
        else:
            print(f"Verification failed: {vr.error}", file=err)
            try:
                save_anyway = prompt_yes_no(
                    "Save as configured (unverified)?",
                    default_yes=True,
                    input_fn=input_fn,
                )
            except (EOFError, KeyboardInterrupt):
                print("Setup cancelled; previous configuration unchanged.", file=out)
                return 0
            if not save_anyway:
                print("Setup aborted; previous configuration unchanged.", file=out)
                return 0
            verified_at = None

    path = save_profile(
        base_url=result.base_url,
        api_key=result.api_key,
        model=result.model,
        verified_at=verified_at,
    )
    print(f"Saved LLM config to {path}", file=out)
    out.write(doctor_report())
    return 0
