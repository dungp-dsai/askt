---
description: "Task list for intent extraction and test generation CLI"
---

# Tasks: Intent Extraction & Test Generation CLI

**Input**: Design documents from `/specs/002-intent-testgen-cli/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included — constitution Test-Every-Feature and SC-007 require CLI/automated coverage for extract, generate, and doctor.

**Organization**: Tasks grouped by user story (US1–US5).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable (different files, no incomplete deps)
- **[Story]**: [US1]…[US5] for story phases only
- Exact file paths required

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Module skeletons and fixture skill packages

- [ ] T001 Create package directories `src/askt/skill/`, `src/askt/artifacts/`, `src/askt/llm/`, `src/askt/classify/`, `src/askt/extract/`, `src/askt/generate/`, `src/askt/report/` per plan.md
- [ ] T002 [P] Add `tests/fixtures/skills/youtube-watcher/` minimal Agent Skills layout (`SKILL.md` + `scripts/`) for script-oriented fixture
- [ ] T003 [P] Add `tests/fixtures/skills/text-summarizer/` docs-heavy skill layout (`SKILL.md`, little/no scripts) for second-domain fixture
- [ ] T004 [P] Document recommended `.askt/` gitignore pattern in `README.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Skill load, artifacts, models, CLI dispatch shell — blocks all stories

**⚠️ CRITICAL**: No user story work until this phase completes

- [ ] T005 Define `SkillPackage` view and validation in `src/askt/skill/models.py` and `src/askt/skill/loader.py` per `data-model.md` (`Skill Package.path`, `Skill Package.skill_doc` as required `SKILL.md`, `Skill Package.scripts`)
- [ ] T006 [P] Implement artifact paths/schema constants in `src/askt/artifacts/paths.py` and `src/askt/artifacts/schema.py` citing `data-model.md` (`Extraction Artifact.schema_version`, `Generation Artifact.schema_version`, default `<skill>/.askt/`)
- [ ] T007 Implement read/write store in `src/askt/artifacts/store.py` for `extract.json` / `generate.json` envelopes citing `data-model.md` (`Extraction Artifact.engine`, `Extraction Artifact.skill`, `Generation Artifact.engine`, `Generation Artifact.source_extract`)
- [ ] T008 [P] Add shared domain dataclasses/TypedDicts for Intent/Behavior/Candidate in `src/askt/skill/models.py` (or `src/askt/models.py`) citing `data-model.md` (`Intent.id`, `Intent.statement`, `Intent.expected_result`, `Intent.source`, `Intent.checkability`, `Intent.classification_rule`, `Behavior.id`, `Behavior.description`, `Behavior.source`, `Behavior.kind`, `Test Case Candidate.id`, `Test Case Candidate.intent_ids`, `Test Case Candidate.purpose`, `Test Case Candidate.class`)
- [ ] T009 Refactor `src/askt/cli.py` to argparse subparsers preserving `--help`/`--version` and placeholders for `doctor`/`extract`/`generate`
- [ ] T010 [P] Add failing CLI dispatch smoke tests in `tests/test_cli_dispatch.py` asserting unknown subcommand fails and help lists future verbs

**Checkpoint**: `askt --help` shows new verbs; skill loader rejects non-skills; artifact store round-trips empty envelope

---

## Phase 3: User Story 1 - Extract Intents from Any Skill (Priority: P1) 🎯 MVP

**Goal**: Deterministic extract on any skill → terminal summary + `<skill>/.askt/extract.json`

**Independent Test**: `askt extract` on both fixtures succeeds; invalid path fails non-zero; artifact has intents/behaviors/engine

### Tests for User Story 1

- [ ] T011 [P] [US1] Add failing tests in `tests/test_cli_extract.py` for valid extract, invalid path, and artifact location under fixture `.askt/`
- [ ] T012 [P] [US1] Add unit tests in `tests/test_artifacts.py` for extract.json write/load schema fields

### Implementation for User Story 1

- [ ] T013 [US1] Implement Extractor protocol + `run_extract` in `src/askt/extract/api.py`
- [ ] T014 [US1] Implement extract registry with default `deterministic` in `src/askt/extract/registry.py` per `data-model.md` (`Extract / Generate Engine.name`, `Extract / Generate Engine.version`, `Extract / Generate Engine.requires_llm`, `Extract / Generate Engine.default`)
- [ ] T015 [US1] Implement deterministic doc+AST extractor in `src/askt/extract/deterministic.py` citing `data-model.md` (`Intent.id`, `Intent.statement`, `Intent.expected_result`, `Intent.source`, `Behavior.id`, `Behavior.description`, `Behavior.source`, `Behavior.kind`, Undeclared Behavior linkage)
- [ ] T016 [US1] Apply checkability stub-or-call in extract path via `src/askt/classify/checkability.py` setting `Intent.checkability` and `Intent.classification_rule` per `data-model.md`
- [ ] T017 [US1] Implement human extract summary printer in `src/askt/report/terminal.py`
- [ ] T018 [US1] Wire `askt extract` in `src/askt/cli.py` (skill path, `-o`, `--list-engines`, `--extractor`) per `contracts/cli.md`
- [ ] T019 [US1] Ensure extract writes `Extraction Artifact` via `src/askt/artifacts/store.py` citing `data-model.md` (`Extraction Artifact.mode`, `Extraction Artifact.skill`, `Extraction Artifact.intents`, `Extraction Artifact.behaviors`, `Extraction Artifact.undeclared`, `Extraction Artifact.engine`)

**Checkpoint**: Both fixtures extract deterministically; youtube-watcher shows undeclared when scripts present

---

## Phase 4: User Story 2 - Generate Test Cases from Intents (Priority: P1)

**Goal**: Dual-class declarative candidates; auto-extract if missing; reuse unless `--refresh`

**Independent Test**: `askt generate` on fixture creates `generate.json` with linked script+live cases as applicable; refresh re-extracts; no refresh reuses

### Tests for User Story 2

- [ ] T020 [P] [US2] Add failing tests in `tests/test_cli_generate.py` for auto-extract, reuse vs `--refresh`, dual-class counts, intent linkage, and stable candidate ids across two identical runs
- [ ] T021 [P] [US2] Add unit tests in `tests/test_checkability.py` for script/live/both rules on sample intent statements

### Implementation for User Story 2

- [ ] T022 [US2] Complete deterministic classifier rules in `src/askt/classify/checkability.py` per `data-model.md` (`Intent.checkability`)
- [ ] T023 [US2] Implement Generator protocol + `run_generate` in `src/askt/generate/api.py`
- [ ] T024 [US2] Implement generate registry default `deterministic` in `src/askt/generate/registry.py` per `data-model.md` (`Extract / Generate Engine.name`, `Extract / Generate Engine.version`, `Extract / Generate Engine.requires_llm`, `Extract / Generate Engine.default`)
- [ ] T025 [US2] Implement deterministic generator emitting script-checkable declarative specs and live-agent cases in `src/askt/generate/deterministic.py` citing `data-model.md` (`Test Case Candidate.purpose`, `Test Case Candidate.class`, script `inputs`/`expectations`/`assertions`, live `prompt`/`expected_output`)
- [ ] T026 [US2] Implement generate orchestration (skill-path only; load/missing extract/auto-extract/`--refresh`) in `src/askt/generate/api.py` or `src/askt/cli.py` per FR-002/FR-002a/b
- [ ] T027 [US2] Extend `src/askt/report/terminal.py` for generate class counts and per-intent classification summary
- [ ] T028 [US2] Wire `askt generate` in `src/askt/cli.py` (`--refresh`, `-o`, `--generator`, `--list-engines`) per `contracts/cli.md` (no standalone extract-file arg)
- [ ] T029 [US2] Write `Generation Artifact` via `src/askt/artifacts/store.py` citing `data-model.md` (`Generation Artifact.schema_version`, `Generation Artifact.engine`, `Generation Artifact.source_extract`, `Generation Artifact.candidates`, `Generation Artifact.counts`, `Generation Artifact.intent_classifications`, `Test Case Candidate.intent_ids`)

**Checkpoint**: Generate works on both fixtures; SC-002b reuse/refresh behavior covered by tests

---

## Phase 5: User Story 3 - Configure and Verify LLM Use (Priority: P2)

**Goal**: Doctor + OpenAI-compatible config + `--llm` engines + privacy warning

**Independent Test**: `askt doctor` without keys; `--llm` without config fails; with env + ack/warning path documented

### Tests for User Story 3

- [ ] T030 [P] [US3] Add tests in `tests/test_cli_doctor.py` for missing vs present LLM config reporting
- [ ] T031 [P] [US3] Add tests in `tests/test_cli_extract.py` (or generate) for `--llm` without config → non-zero and privacy warning when mocked LLM succeeds

### Implementation for User Story 3

- [ ] T032 [US3] Implement LLM config loader in `src/askt/llm/config.py` for `LLM Configuration.base_url`, `LLM Configuration.api_key`, `LLM Configuration.model`, `LLM Configuration.privacy_ack` per `data-model.md`
- [ ] T033 [P] [US3] Implement OpenAI-compatible client in `src/askt/llm/client.py`
- [ ] T034 [US3] Implement readiness report in `src/askt/llm/doctor.py` and wire `askt doctor` in `src/askt/cli.py`
- [ ] T035 [US3] Implement extract `llm` engine in `src/askt/extract/llm_enrich.py` and register citing `data-model.md` (`Extract / Generate Engine.requires_llm` = true, `Extract / Generate Engine.name`/`version`)
- [ ] T036 [US3] Implement generate `llm` engine in `src/askt/generate/llm_generate.py` and register citing `data-model.md` (`Extract / Generate Engine.requires_llm` = true, `Extract / Generate Engine.name`/`version`)
- [ ] T037 [US3] Wire `--llm` mapping + privacy warning in `src/askt/report/terminal.py` / `src/askt/cli.py`; fail closed on missing config or LLM call failure (FR-015); never call LLM without opt-in

**Checkpoint**: Doctor green/red accurate; deterministic path never calls network

---

## Phase 6: User Story 4 - Terminal Experience (Priority: P2)

**Goal**: Help-first UX, stdout/stderr discipline, documented flags

**Independent Test**: `--help` on top-level and subcommands documents path, output, LLM, engines, refresh

### Tests for User Story 4

- [ ] T038 [P] [US4] Add help-text assertions in `tests/test_cli_dispatch.py` for extract/generate/doctor options

### Implementation for User Story 4

- [ ] T039 [US4] Polish argparse help/epilog strings in `src/askt/cli.py` per `contracts/cli.md`
- [ ] T040 [US4] Ensure errors go to stderr and success summaries to stdout across `src/askt/cli.py` and `src/askt/report/terminal.py`
- [ ] T041 [US4] Update `README.md` setup path (install → doctor → extract → optional LLM → generate) and FR-014a OpenAI-compatible mapping examples (incl. NVIDIA Build–style base URL + key + model)

**Checkpoint**: New user can identify verbs from help alone

---

## Phase 7: User Story 5 - Swap and Extend Engines (Priority: P2)

**Goal**: List/select engines; unknown name fails; artifacts stamp engine identity

**Independent Test**: `--list-engines`; `--extractor`/`--generator` selection; unknown fails with known list

### Tests for User Story 5

- [ ] T042 [P] [US5] Add tests in `tests/test_registry.py` for default registration, lookup, unknown name
- [ ] T043 [P] [US5] Add CLI tests selecting `deterministic` by name and rejecting unknown engine

### Implementation for User Story 5

- [ ] T044 [US5] Expose `--list-engines` output formatting in `src/askt/extract/registry.py` / `src/askt/generate/registry.py` (or shared helper) including default marker per `data-model.md` (`Extract / Generate Engine.default`)
- [ ] T045 [US5] Verify (tests/assertions) every successful artifact write records `Extraction Artifact.engine` / `Generation Artifact.engine` (`name`/`version`) via `src/askt/artifacts/store.py` (implementation landed in T007/T019/T029)
- [ ] T046 [US5] Document how to add an in-tree engine (protocol + register) in `README.md`

**Checkpoint**: Second engine selectable; SC-009/SC-010 satisfied

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T047 [P] Align README with `specs/002-intent-testgen-cli/quickstart.md` scenarios
- [ ] T048 [P] Consolidate `.askt/` gitignore guidance: ensure root `.gitignore` / README match T004 recommendation (fixtures policy)
- [ ] T049 Run quickstart validation scenarios 1–5 locally; record LLM scenario 6 as optional
- [ ] T050 [P] Ensure `CHANGELOG.md` notes extract/generate/doctor user-visible commands
- [ ] T051 Implement skill size/time guard in `src/askt/skill/loader.py` (or extract/generate entry) so oversized inputs fail with a clear “too large” message; document the bound in `README.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup → Foundational → US1 → US2** (generate needs extract artifacts/API)
- **US3** after US1/US2 registries exist (LLM engines plug into same registries)
- **US4** can partially overlap late US1–US3 (help polish) but finalize after verbs exist
- **US5** after registries from US1/US2
- **Polish** last

### User Story Dependencies

- **US1**: After Foundational
- **US2**: After US1 (extract API + artifacts)
- **US3**: After US1+US2 engine registries
- **US4**: After commands exist
- **US5**: After US1+US2 registries (can parallelize tests with US3)

### Parallel Opportunities

- T002/T003/T004 in Setup
- T006/T008 in Foundational
- T011/T012, T020/T021, T030/T031, T033, T042/T043 in story test phases
- T047/T048/T050 in Polish

---

## Parallel Example: User Story 1

```bash
Task: "T011 failing CLI extract tests"
Task: "T012 artifact unit tests"
# then
Task: "T015 deterministic extractor"
Task: "T017 terminal summary"
```

## Parallel Example: User Story 3

```bash
Task: "T032 llm config"
Task: "T033 llm client"
# then register engines T035/T036 and wire CLI
```

---

## Implementation Strategy

### MVP First (US1)

1. Setup + Foundational  
2. US1 deterministic extract  
3. **STOP**: validate both fixtures + invalid path  

### Incremental Delivery

1. US2 generate (auto-extract/refresh/dual-class)  
2. US3 doctor + `--llm`  
3. US4 help polish + README  
4. US5 engine list/select docs  
5. Polish / quickstart  

### Parallel Team Strategy

- Dev A: US1 → US2  
- Dev B: fixtures + artifacts/store (Foundational) then US5 tests  
- Dev C: US3 LLM after registries land  

---

## Notes

- Cite `data-model.md` entity.field in implementing tasks above  
- `--llm` never auto-enables from env alone; `--llm` failures fail closed (FR-015)  
- Generate is skill-path-first only in v1 (FR-002)  
- No executable pytest emission by default  
- Quiet/JSON-only modes deferred  
- Third-party entry-point plugins deferred; in-tree registry only for v1  
- Analysis remediation 2026-12-08: I1/C1/I2 + field citations + T051 size guard
