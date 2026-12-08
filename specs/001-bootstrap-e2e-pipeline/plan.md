# Implementation Plan: Bootstrap End-to-End Delivery Pipeline

**Branch**: `001-bootstrap-e2e-pipeline` | **Date**: 2026-12-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-bootstrap-e2e-pipeline/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Bootstrap `askt` as an installable Python CLI with help/version behavior, a pytest suite that invokes the real console entry point, GitHub Actions CI on CPython 3.10–3.13, and a tag-triggered CD path that publishes to TestPyPI, verifies install/run, waits for maintainer promote via a protected GitHub Environment, publishes the same artifacts to production PyPI, then creates the public GitHub Release—satisfying constitutional CLI-first, test-every-feature, and synchronized-release rules.

## Technical Context

**Language/Version**: Python / CPython 3.10, 3.11, 3.12, 3.13 (`requires-python = ">=3.10,<3.14"`)

**Primary Dependencies**: Packaging via `pyproject.toml` + Hatchling; runtime stdlib only for bootstrap CLI (`argparse`); console script `askt`; CI/CD via GitHub Actions; publish via `pypa/gh-action-pypi-publish` with Trusted Publishing (OIDC) preferred

**Storage**: N/A (no application database); package indexes TestPyPI + PyPI; GitHub Releases + git tags as release records

**Testing**: pytest; at least one CLI integration test that invokes the installed `askt` entry point (subprocess); local command documented as `pytest`

**Target Platform**: POSIX-oriented developer/CI environments (Linux in GitHub Actions; macOS/Linux local); Windows nice-to-have but not a bootstrap gate

**Project Type**: Single Python package / CLI (src layout)

**Performance Goals**: Local full suite &lt; 2 minutes; TestPyPI path &lt; 15 minutes; post-promote production publish &lt; 10 minutes pipeline time (per SC-003/SC-004)

**Constraints**: Minimal first CLI (help/version/exit codes only); always TestPyPI before production; production only after maintainer/admin promote; GitHub Release only after production PyPI success; no publish on ordinary PR/push; version string identical across tag, TestPyPI, PyPI, GitHub Release

**Scale/Scope**: Greenfield bootstrap—first package, first tests, first CI, first CD; no skill/agent runner features yet

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | Status | Notes |
|------|--------|-------|
| I. CLI-First Product Surface | PASS | Primary deliverable is `askt` console script with stdout/stderr/exit-code contracts |
| II. Pytest-Parity Simplicity | PASS | Bootstrap CLI is intentionally tiny (help/version); no parallel entry points |
| III. Test-Every-Feature | PASS | First CLI behavior covered by automated pytest invoking real entry point; CI blocks merge on failure |
| IV. Comprehensive Coverage | PASS (bootstrap-scoped) | CLI/integration test required now; unit tests for CLI helpers as needed; full skill/eval e2e deferred with product features |
| V. Synchronized Public Releases | PASS | Same version across tag / TestPyPI / PyPI / GitHub Release; CD-owned path; GitHub Release after production PyPI |
| Stack constraints (PyPI, GitHub Actions, pyproject) | PASS | Explicit in Technical Context |
| Release workflow (CI before release, changelog) | PASS (design) | Release workflow runs tests before publish; changelog entry required in release docs/quickstart |

No unjustified complexity. Complexity Tracking left empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-bootstrap-e2e-pipeline/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pyproject.toml
README.md
LICENSE
CHANGELOG.md
src/
└── askt/
    ├── __init__.py          # package version export
    ├── __main__.py          # python -m askt
    └── cli.py               # argparse CLI (help, version, errors)
tests/
└── test_cli.py              # real entry-point smoke/integration tests
.github/
└── workflows/
    ├── ci.yml               # PR + default-branch tests (3.10–3.13)
    └── release.yml          # tag → TestPyPI → verify → promote env → PyPI → GitHub Release
```

**Structure Decision**: Single-project **src layout** (`src/askt`) with root `tests/`, standard for installable Python CLIs so pytest exercises the installed package rather than a path hack. GitHub Actions workflows under `.github/workflows/` per constitution.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
