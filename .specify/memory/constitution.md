<!--
Sync Impact Report
- Version change: (unset / template placeholders) → 0.0.1
- Modified principles:
  - [PRINCIPLE_1_NAME] → I. CLI-First Product Surface
  - [PRINCIPLE_2_NAME] → II. Pytest-Parity Simplicity
  - [PRINCIPLE_3_NAME] → III. Test-Every-Feature (NON-NEGOTIABLE)
  - [PRINCIPLE_4_NAME] → IV. Comprehensive Coverage
  - [PRINCIPLE_5_NAME] → V. Synchronized Public Releases
- Added sections:
  - Product Identity & Stack Constraints
  - Development & Release Workflow
  - Governance (concrete amendment / versioning / compliance rules)
- Removed sections: none (scaffold placeholders replaced)
- Follow-up TODOs: none
-->

# askt Constitution

## Core Principles

### I. CLI-First Product Surface
askt MUST ship as a first-class command-line tool. The primary user
entry point is the `askt` CLI. Library APIs MAY exist for embedding,
but every user-facing capability MUST be reachable through the CLI
with clear flags, exit codes, and text I/O (human-readable by
default; machine-readable formats when requested). Errors MUST go to
stderr; successful result streams MUST go to stdout.

Rationale: The product goal is a pytest-like experience for skills /
agent testing. CLI-first keeps the tool scriptable, CI-friendly, and
learnable in one command.

### II. Pytest-Parity Simplicity
The CLI MUST stay small and obvious: discover tests, select tests,
run tests, and report results with minimal ceremony. Default
invocation (`askt` / `askt test`) MUST do the right thing for a
standard project layout. Advanced options MUST NOT obscure the happy
path. Breaking CLI changes require a MAJOR version bump and a
migration note in the release.

Rationale: Adoption depends on muscle memory. Users who know pytest
MUST feel immediately productive without reading a long manual.

### III. Test-Every-Feature (NON-NEGOTIABLE)
No new feature, bug fix, or public CLI/API change MAY merge without
automated tests that cover the change. Tests MUST be written (or
updated) in the same change set as the implementation. New behavior
MUST fail before it passes (red → green). Untested features are
incomplete and MUST NOT ship.

Rationale: askt is itself a testing framework; dogfooding and
gatekeeping quality are the product's credibility.

### IV. Comprehensive Coverage
Testing for askt MUST be multi-layer and intentional:

- Unit tests for core discovery, selection, execution, and reporting
  logic
- CLI/integration tests that invoke the real `askt` entry point
- End-to-end fixtures that exercise representative skill / eval
  workflows (intents, behaviors, linked checks) where applicable
- Regression tests for every fixed defect

Coverage gaps for public surfaces MUST be tracked and closed before
release. "Happy path only" is insufficient for merge.

Rationale: Shallow tests create false confidence. Comprehensive
suites protect CLI contracts and release automation.

### V. Synchronized Public Releases
Every public release MUST publish in sync to GitHub (tagged release
with artifacts/changelog) and PyPI (the installable `askt`
distribution). CI/CD MUST own the release path: version bump, tag,
GitHub Release, and PyPI publish MUST come from the same release
pipeline and the same version string. Manual one-sided publishes
(GitHub without PyPI, or PyPI without a matching GitHub tag) are
forbidden except for explicitly documented emergency hotfixes, which
MUST be reconciled in the next release.

Rationale: Users install from PyPI and track changes on GitHub.
Desync creates broken installs and untrustworthy changelogs.

## Product Identity & Stack Constraints

askt is a Python CLI testing framework for skills / agent evaluation
workflows, inspired by skills-testing research (intent extraction,
behavior linking, authored checks, and evidence). The project short
name and console script MUST remain `askt`. Packaging MUST target
PyPI. Source of truth for collaboration and releases MUST be the
GitHub repository. Prefer the standard Python packaging toolchain
(e.g., `pyproject.toml`, modern build backend) and GitHub Actions
(or equivalent GitHub-native CI) for test and release pipelines.

## Development & Release Workflow

1. Specify or clarify behavior before coding non-trivial features.
2. Add or update comprehensive automated tests with the change.
3. Run the full relevant test suite locally before opening a PR;
   CI MUST re-run tests and block merge on failure.
4. Keep the CLI UX simple: prefer extending existing commands over
   inventing parallel entry points.
5. Releases MUST:
   - Pass CI (lint/type checks if configured, full test suite)
   - Use a single semantic version across GitHub tag, GitHub Release,
     and PyPI package metadata
   - Publish GitHub Release and PyPI package via the release workflow
   - Include a changelog entry describing user-visible changes

## Governance

This constitution supersedes informal practice and conflicting docs.
Amendments MUST update `.specify/memory/constitution.md`, bump
`CONSTITUTION_VERSION` using semantic versioning (MAJOR for removed
or incompatible principle changes, MINOR for new/expanded guidance,
PATCH for clarifications), set **Last Amended** to the amendment
date (ISO `YYYY-MM-DD`), and record rationale in the PR or Spec Kit
sync notes. PRs and reviews MUST verify compliance with these
principles—especially Test-Every-Feature, Comprehensive Coverage,
CLI simplicity, and synchronized GitHub/PyPI releases. Unjustified
complexity or untested public surfaces MUST block merge.

**Version**: 0.0.1 | **Ratified**: 2026-12-07 | **Last Amended**: 2026-12-07
