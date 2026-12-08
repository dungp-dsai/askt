# Implementation Plan: Interactive LLM Setup & Doctor

**Branch**: `003-interactive-llm-setup` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/003-interactive-llm-setup/spec.md`

## Summary

Upgrade `askt doctor` from status-only to a Hermes/OpenClaw-style interactive LLM setup wizard on TTY: prompt to configure when missing (default yes), collect OpenAI-compatible base URL / API key / model, offer verification (default yes) with unverified save allowed, persist to a user-level config file (restricted perms), and keep non-TTY/`--non-interactive` hang-free. Extend config resolution so env overrides file; `--llm` and doctor share one resolver. Reconfigure only via `--setup`.

## Technical Context

**Language/Version**: Python / CPython 3.10–3.13 (existing)

**Primary Dependencies**: stdlib only for wizard (`getpass`, `input`, `sys.stdin.isatty`); reuse `urllib` LLM client for verify; JSON user config file; argparse flags on `doctor`

**Storage**: User-level JSON under platform config dir (e.g. `~/.config/askt/llm.json` or `ASKT_CONFIG_HOME`); never under `<skill>/.askt/`

**Testing**: pytest; pty/TTY simulation or injectable IO for interactive flows; non-TTY subprocess tests; temp config home via env

**Target Platform**: POSIX developer/CI (Linux/macOS); Windows best-effort (`getpass` / config path)

**Project Type**: Single Python package / CLI extension of `src/askt`

**Performance Goals**: Doctor status &lt; 10 s offline; verification timeout bounded (e.g. 15–30 s)

**Constraints**: TTY-only prompts; no hang in CI; env &gt; file precedence; empty API key only for local hosts; mask keys in output; constitution CLI-first + test-every-feature

**Scale/Scope**: Single OpenAI-compatible profile; no OAuth/multi-provider catalog; no Hermes/OpenClaw import in MVP

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | Status | Notes |
|------|--------|-------|
| I. CLI-First | PASS | Extends `askt doctor`; stdout status / stderr errors; flags for non-interactive + setup |
| II. Pytest-Parity Simplicity | PASS | No new top-level verb; wizard only when missing or `--setup`; quiet when already configured |
| III. Test-Every-Feature | PASS | Plan requires interactive (injected IO), non-TTY, persist, precedence, verify tests |
| IV. Comprehensive Coverage | PASS | Unit + CLI integration; fail verify / cancel / local empty key |
| V. Synchronized Releases | N/A | No CD change |
| Stack | PASS | Extends existing package |

Post-design: unchanged PASS. Interactive prompts kept behind TTY gate so CI stays simple.

## Project Structure

### Documentation (this feature)

```text
specs/003-interactive-llm-setup/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md             # /speckit-tasks (not this command)
```

### Source Code (repository root)

```text
src/askt/
├── cli.py                         # doctor: --setup, --non-interactive, --no-verify
├── llm/
│   ├── config.py                  # resolve: env > file; local empty key rules
│   ├── store.py                   # NEW: load/save user llm.json (chmod 0600)
│   ├── paths.py                   # NEW: config dir resolution
│   ├── wizard.py                  # NEW: interactive prompts (injectable IO)
│   ├── verify.py                  # NEW: lightweight connectivity check
│   ├── doctor.py                  # readiness + verified/unverified + source
│   └── client.py                  # reused by verify
└── report/terminal.py             # optional shared mask helpers

tests/
├── test_cli_doctor.py             # extend: non-interactive, --setup, flags
├── test_llm_store.py              # persist, perms, cancel atomicity
├── test_llm_wizard.py             # injected stdin scripted flows
├── test_llm_config_resolve.py     # env overrides file; local empty key
└── test_llm_verify.py             # mock client pass/fail
```

**Structure Decision**: Keep all behavior under `src/askt/llm/` + thin CLI wiring. No new console script. Wizard IO injectable for tests without real TTYs where possible; one subprocess non-TTY test retained.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
