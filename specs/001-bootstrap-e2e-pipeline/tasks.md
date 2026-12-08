---
description: "Task list for bootstrap end-to-end delivery pipeline"
---

# Tasks: Bootstrap End-to-End Delivery Pipeline

**Input**: Design documents from `/specs/001-bootstrap-e2e-pipeline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included — spec FR-005 / User Story 2 and constitution Test-Every-Feature require automated tests that invoke the real `askt` entry point.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `src/`, `tests/`, `.github/workflows/` at repository root (per plan.md)

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create source and test directories `src/askt/` and `tests/` per plan.md project structure
- [ ] T002 Initialize Hatchling package metadata in `pyproject.toml` with build-system, `[project]` stub, `[project.scripts]`, and pytest/dev dependency group
- [ ] T003 [P] Add `LICENSE` at repository root
- [ ] T004 [P] Add skeleton `README.md` at repository root (install + run placeholders)
- [ ] T005 [P] Add `CHANGELOG.md` at repository root with Unreleased / initial version section

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Installable package identity that all stories share

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Set `Package Version.name` / `version` / `requires_python` in `pyproject.toml` per `data-model.md` (`Package Version.name` MUST be `askt`; `Package Version.version` PEP 440 e.g. `0.1.0`; `Package Version.requires_python` includes 3.10–3.13)
- [ ] T007 Create package markers `src/askt/__init__.py` exporting a version helper consistent with installed metadata
- [ ] T008 Wire console script `askt = "askt.cli:main"` in `pyproject.toml` `[project.scripts]` and add stub `src/askt/cli.py` with `main()` placeholder so editable install resolves the entry point

**Checkpoint**: `pip install -e .` succeeds and `askt` is on PATH (may still be a stub)

---

## Phase 3: User Story 1 - Install and Run the First CLI (Priority: P1) 🎯 MVP

**Goal**: Minimal installable `askt` CLI with help, version, bare-invoke help, and correct stdout/stderr/exit codes per `contracts/cli.md`

**Independent Test**: Editable-install the package; run `askt --help`, `askt --version`, bare `askt`, and an unknown flag; confirm streams and exit codes

### Tests for User Story 1

> Write these tests FIRST; ensure they FAIL against the stub before completing CLI implementation

- [ ] T009 [P] [US1] Add failing CLI contract tests for help/version/bare/unknown-arg in `tests/test_cli.py` asserting `CLI Invocation.stdout` / `CLI Invocation.stderr` / `CLI Invocation.exit_code` per `data-model.md` and `contracts/cli.md`

### Implementation for User Story 1

- [ ] T010 [US1] Implement argparse CLI in `src/askt/cli.py` for bare invoke, `--help`/`-h`, `--version`/`-V`, and unknown-arg errors per `contracts/cli.md` (satisfy `CLI Invocation.stdout`, `CLI Invocation.stderr`, `CLI Invocation.exit_code` in `data-model.md`)
- [ ] T011 [P] [US1] Implement `python -m askt` entry in `src/askt/__main__.py` delegating to `askt.cli:main`
- [ ] T012 [US1] Ensure version output uses installed distribution metadata so displayed version equals `Package Version.version` from `data-model.md` / `pyproject.toml`
- [ ] T013 [US1] Verify editable install: `pip install -e .` then manual `askt --help` / `askt --version` match `contracts/cli.md`

**Checkpoint**: User Story 1 manually verifiable; T009 tests should pass once T010–T012 are done

---

## Phase 4: User Story 2 - First Automated Test Proves the CLI Works (Priority: P1)

**Goal**: Documented single-command pytest suite that invokes the real `askt` entry point and fails clearly when CLI contracts break

**Independent Test**: Run `pytest` (or `python -m pytest`); suite passes and includes real entry-point coverage

### Tests for User Story 2

- [ ] T014 [US2] Expand `tests/test_cli.py` so at least one test subprocess-invokes the real `askt` console script (not only in-process `main`) covering help and version
- [ ] T015 [P] [US2] Add pytest config in `pyproject.toml` (`[tool.pytest.ini_options]`, testpaths) so `Automated Test Run.command` in `data-model.md` is a single `pytest` invocation

### Implementation for User Story 2

- [ ] T016 [US2] Document the local test command in `README.md` (single command: `pytest`)
- [ ] T017 [US2] Confirm full suite passes locally in under 2 minutes after editable install

**Checkpoint**: Contributors can prove CLI health with one documented command

---

## Phase 5: User Story 3 - First CI Run Gates Changes (Priority: P2)

**Goal**: GitHub Actions CI runs the test suite on CPython 3.10–3.13 for PRs and default-branch pushes without publishing

**Independent Test**: Open a PR or push to default branch; CI matrix runs and surfaces pass/fail; no packages published

### Implementation for User Story 3

- [ ] T018 [US3] Create `.github/workflows/ci.yml` triggered on `pull_request` and push to default branch per `contracts/ci-cd.md` (`CI Run.trigger` in `data-model.md`)
- [ ] T019 [US3] Add Python matrix 3.10–3.11–3.12–3.13 in `.github/workflows/ci.yml` mapping `CI Run.matrix_results` / `Automated Test Run.python_version` in `data-model.md`
- [ ] T020 [US3] Implement CI steps in `.github/workflows/ci.yml`: checkout, setup-python, install package + pytest, run `pytest`; ensure job fails when tests fail (`CI Run.status`, `Automated Test Run.result` in `data-model.md`)
- [ ] T021 [US3] Ensure `.github/workflows/ci.yml` has no publish/release steps (MUST NOT publish packages per `CI Run` / `contracts/ci-cd.md`)
- [ ] T022 [US3] Document required CI status / branch-protection expectation for the default branch in `README.md`

**Checkpoint**: Remote CI gates changes on all supported Pythons

---

## Phase 6: User Story 4 - CD Publishes TestPyPI First, Then Production PyPI (Priority: P2)

**Goal**: Tag-triggered release pipeline: TestPyPI → verify → maintainer promote → PyPI → GitHub Release

**Independent Test**: Push `vX.Y.Z`; confirm TestPyPI + verify; confirm no PyPI/GitHub Release until maintainer promote; after promote, confirm pypi.org install and GitHub Release for same version

### Implementation for User Story 4

- [ ] T023 [US4] Create `.github/workflows/release.yml` triggered only on version git tags `v*` validating `Version Git Tag.name` / `Version Git Tag.commit` vs `Package Version.version` per `data-model.md` and `contracts/ci-cd.md`
- [ ] T024 [US4] Add build job in `.github/workflows/release.yml` that runs tests, builds sdist+wheel once, and uploads artifacts (`Release Publication.artifacts` in `data-model.md`)
- [ ] T025 [US4] Add TestPyPI publish job in `.github/workflows/release.yml` uploading the same artifacts to test.pypi.org (`Release Publication.index` = testpypi; Trusted Publishing / OIDC preferred)
- [ ] T026 [US4] Add TestPyPI verify job in `.github/workflows/release.yml` with clean-env install + `askt --version`/`--help` and bounded retries (`TestPyPI Gate.publish_status` / `TestPyPI Gate.verify_status` in `data-model.md`)
- [ ] T027 [US4] Add production publish job in `.github/workflows/release.yml` using GitHub Environment `pypi` with required reviewers so `Production Promote.actor_role` is maintainer/admin-only per `data-model.md`; publish same artifacts to pypi.org only after approval
- [ ] T028 [US4] Add GitHub Release job in `.github/workflows/release.yml` that runs only after production PyPI success, creating the public release for the tag (`GitHub Release` entity in `data-model.md`; attach dist artifacts)
- [ ] T029 [US4] Document tag → TestPyPI → promote → PyPI → GitHub Release sequence and one-time Trusted Publishing / `pypi` environment setup in `README.md`
- [ ] T030 [P] [US4] Document production retry without forced duplicate TestPyPI re-upload in `README.md` (partial failure path)

**Checkpoint**: Full CD path matches clarifications and `contracts/ci-cd.md`

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Docs and validation across stories

- [ ] T031 [P] Align `README.md` with quickstart scenarios (local CLI, pytest, CI, release)
- [ ] T032 [P] Ensure `CHANGELOG.md` has an entry for the first bootstrap version matching `Package Version.version`
- [ ] T033 Run end-to-end checks from `specs/001-bootstrap-e2e-pipeline/quickstart.md` sections 1–3 locally; note CD sections 4–6 for first tagged release
- [ ] T034 [P] Add `.gitignore` for Python artifacts (`.venv/`, `dist/`, `__pycache__/`, etc.) at repository root

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational — MVP CLI
- **User Story 2 (Phase 4)**: Depends on US1 CLI behavior (tests assert US1 contracts)
- **User Story 3 (Phase 5)**: Depends on US2 suite existing (CI runs pytest)
- **User Story 4 (Phase 6)**: Depends on US1 package + US2 tests (release builds/tests before publish); CI (US3) strongly recommended first
- **Polish (Phase 7)**: After desired stories complete

### User Story Dependencies

- **US1 (P1)**: After Foundational — no other story dependency
- **US2 (P1)**: After US1 implementation (or TDD pair with US1 tests T009)
- **US3 (P2)**: After US2 (needs pytest suite)
- **US4 (P2)**: After US1 + US2; ideally after US3

### Parallel Opportunities

- T003, T004, T005 in Setup
- T009 tests can be written while stub exists; T011 parallel with finishing touches on T010
- T015 parallel with T014 refinements
- T030 parallel with T029 docs
- T031, T032, T034 in Polish

---

## Parallel Example: User Story 1

```bash
# After Foundational stub exists:
Task: "T009 Add failing CLI contract tests in tests/test_cli.py"
# Then implement:
Task: "T010 Implement argparse CLI in src/askt/cli.py"
Task: "T011 Implement python -m askt in src/askt/__main__.py"
```

## Parallel Example: User Story 4

```bash
# After release.yml skeleton (T023) and build job (T024):
Task: "T025 TestPyPI publish job"
# Then sequentially: T026 verify → T027 promote/PyPI → T028 GitHub Release
Task: "T029 README release docs"
Task: "T030 README production retry notes"
```

---

## Implementation Strategy

### MVP First (User Stories 1–2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US1 CLI
4. Complete Phase 4: US2 pytest entry-point suite
5. **STOP and VALIDATE**: `pip install -e .` + `askt --help`/`--version` + `pytest`

### Incremental Delivery

1. Setup + Foundational → installable stub
2. US1 → working CLI (MVP surface)
3. US2 → automated proof
4. US3 → CI gate on 3.10–3.13
5. US4 → TestPyPI → promote → PyPI → GitHub Release
6. Polish → docs/quickstart alignment

### Parallel Team Strategy

1. Together: Setup + Foundational
2. Dev A: US1 → US2
3. Dev B (after US2): US3 CI
4. Dev C (after US2): US4 release workflow + env docs
5. Together: Polish + first real tag dry-run on TestPyPI

---

## Notes

- [P] = different files, no incomplete dependencies
- Story labels map to spec user stories US1–US4
- Constrained fields cite `data-model.md` entity.field names in implementing tasks
- Commit after each task or logical group
- Stop at checkpoints to validate independently
