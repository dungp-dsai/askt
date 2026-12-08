# Implementation Plan: Intent Extraction & Test Generation CLI

**Branch**: `002-intent-testgen-cli` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/002-intent-testgen-cli/spec.md`

## Summary

Extend the existing `askt` CLI with `doctor`, `extract`, and `generate` subcommands that work on any Agent Skills–style package: pluggable extract/generate engines (deterministic defaults + optional OpenAI-compatible LLM backends), versioned artifacts under `<skill>/.askt/`, dual-class candidates (script-checkable declarative specs + live-agent cases), deterministic checkability classification, privacy warnings on `--llm`, and refresh-controlled reuse of extract artifacts—generalizing the skill-testing-baseline beyond youtube-watcher.

## Technical Context

**Language/Version**: Python / CPython 3.10–3.13 (existing package)

**Primary Dependencies**: stdlib argparse (or thin subcommand dispatch on current CLI); optional `urllib`/stdlib HTTP for OpenAI-compatible chat; no hard dependency on a vendor SDK for v1 LLM path; pytest for tests

**Storage**: Filesystem artifacts under `<skill>/.askt/` (JSON, versioned schema); optional user env/config for LLM settings

**Testing**: pytest; CLI subprocess tests; fixture skills (min. two domains); unit tests for registries, classifiers, artifact codec

**Target Platform**: POSIX developer/CI (Linux/macOS); Windows best-effort

**Project Type**: Single Python package / CLI (`src/askt` extension)

**Performance Goals**: Deterministic extract &lt; 2 min typical small skill; doctor &lt; 10 s; generate after extract within same interactive session for small skills

**Constraints**: Deterministic default; `--llm` opt-in only; OpenAI-compatible config only for v1 LLM; no executable test-file emission by default; no live agent execution; skill-agnostic engines; recommend gitignore `.askt/`

**Scale/Scope**: Extract + generate + doctor + in-tree engine registry; third-party plugin packaging deferred; fuzz/mutation/live eval out of scope

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | Status | Notes |
|------|--------|-------|
| I. CLI-First | PASS | Subcommands under `askt`; stdout/stderr/exit codes |
| II. Pytest-Parity Simplicity | PASS | Small verb set (`doctor`/`extract`/`generate`); path-first; advanced flags don’t block happy path |
| III. Test-Every-Feature | PASS | Plan requires CLI + unit tests with feature |
| IV. Comprehensive Coverage | PASS | Fixtures + contract tests + CLI integration; e2e skill workflows for extract/generate |
| V. Synchronized Releases | N/A (this feature) | No change to release pipeline; reuse existing CD |
| Stack (PyPI, GitHub, pyproject) | PASS | Extends existing package |

No unjustified complexity. Engine registry is required by spec (FR-019–024), not accidental layering.

## Project Structure

### Documentation (this feature)

```text
specs/002-intent-testgen-cli/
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
├── __init__.py
├── __main__.py
├── cli.py                      # dispatch: help, version, doctor, extract, generate
├── skill/
│   ├── loader.py               # validate SKILL.md + optional scripts/
│   └── models.py               # SkillPackage view
├── artifacts/
│   ├── schema.py               # artifact version constants
│   ├── store.py                # read/write <skill>/.askt/
│   └── paths.py
├── llm/
│   ├── config.py               # base URL, key, model from env/config
│   ├── client.py               # OpenAI-compatible chat completions
│   └── doctor.py               # readiness report
├── classify/
│   └── checkability.py         # script | live-agent | both rules
├── extract/
│   ├── api.py                  # Extractor protocol + run_extract
│   ├── registry.py
│   ├── deterministic.py        # default (docs + AST behaviors)
│   └── llm_enrich.py           # --llm / named llm engine
├── generate/
│   ├── api.py                  # Generator protocol + run_generate
│   ├── registry.py
│   ├── deterministic.py        # default declarative candidates
│   └── llm_generate.py         # --llm engine
└── report/
    └── terminal.py             # human summaries + privacy warning

tests/
├── test_cli_doctor.py
├── test_cli_extract.py
├── test_cli_generate.py
├── test_registry.py
├── test_checkability.py
├── test_artifacts.py
└── fixtures/
    ├── skills/
    │   ├── youtube-watcher/    # script-heavy (from baseline lineage)
    │   └── text-summarizer/    # docs-heavy / live-agent-leaning second skill
    └── ...

examples/ or fixtures/ may live under tests/fixtures only for v1.
```

**Structure Decision**: Extend existing `src/askt` package with domain modules (`skill`, `artifacts`, `llm`, `extract`, `generate`, `classify`) and thin CLI dispatch. Engines register in-process for v1; entry-point plugins deferred per spec assumptions.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
