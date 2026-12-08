---
description: "Task list for interactive LLM setup and doctor"
---

# Tasks: Interactive LLM Setup & Doctor

**Input**: Design documents from `/specs/003-interactive-llm-setup/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included — constitution Test-Every-Feature; plan requires wizard/non-TTY/persist/precedence/verify coverage.

**Organization**: Tasks grouped by user story (US1–US4).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable (different files, no incomplete deps)
- **[Story]**: [US1]…[US4] for story phases only
- Exact file paths required

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Module skeletons for store/wizard/verify

- [X] T001 Create `src/askt/llm/paths.py`, `src/askt/llm/store.py`, `src/askt/llm/wizard.py`, `src/askt/llm/verify.py` stubs per plan.md
- [X] T002 [P] Add pytest helpers for `ASKT_CONFIG_HOME` isolation in `tests/conftest.py` (or `tests/support.py`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Paths, persist, resolve, validation — blocks all stories

**⚠️ CRITICAL**: No user story work until this phase completes

- [X] T003 Implement config path resolution in `src/askt/llm/paths.py` (`ASKT_CONFIG_HOME` / XDG / `~/.config/askt/llm.json` per `contracts/llm-config-file.md`)
- [X] T004 Implement load/save in `src/askt/llm/store.py` with atomic write and mode `0600`, citing `data-model.md` (`LLM Profile.schema_version`, `LLM Profile.base_url`, `LLM Profile.api_key`, `LLM Profile.model`, `LLM Profile.verified_at`, `LLM Profile.updated_at`)
- [X] T005 Extend `src/askt/llm/config.py` with URL/host validation and local-empty-key rules citing `data-model.md` (`LLM Profile.base_url`, `LLM Profile.api_key`, `LLM Profile.model`)
- [X] T006 Implement effective resolve (env full profile else file) in `src/askt/llm/config.py` citing `data-model.md` (`Effective Configuration.base_url`, `Effective Configuration.api_key`, `Effective Configuration.model`, `Effective Configuration.source`, `Effective Configuration.verification`, `Effective Configuration.privacy_ack`)
- [X] T007 [P] Add unit tests in `tests/test_llm_store.py` for round-trip, permissions, and cancel-safe no-partial-write
- [X] T008 [P] Add unit tests in `tests/test_llm_config_resolve.py` for env-over-file, local empty key allow/deny, incomplete → not ready

**Checkpoint**: Store + resolve work with `ASKT_CONFIG_HOME`; existing `--llm` call sites can switch to new resolver next

---

## Phase 3: User Story 1 - Interactive Doctor Guides LLM Setup (Priority: P1) 🎯 MVP

**Goal**: TTY doctor offers Configure now? [Y/n], wizard, privacy note, verify offer, persist, status with masked key

**Independent Test**: Scripted wizard IO with temp config home → configured status; decline → no file; key never fully printed

### Tests for User Story 1

- [X] T009 [P] [US1] Add failing tests in `tests/test_llm_wizard.py` for default-yes configure prompt, field order, cancel/decline, masked key output
- [X] T010 [P] [US1] Extend `tests/test_cli_doctor.py` for interactive path via injectable doctor entry (or wizard unit) completing save

### Implementation for User Story 1

- [X] T011 [US1] Implement injectable IO wizard in `src/askt/llm/wizard.py` citing `data-model.md` (`Setup Session.interactive`, `Setup Session.cancelled`, `Setup Session.verify_requested`)
- [X] T012 [US1] Implement connectivity check in `src/askt/llm/verify.py` citing `data-model.md` (`Verification Result.ok`, `Verification Result.error`, `Verification Result.checked_at`) using `src/askt/llm/client.py`
- [X] T013 [US1] Rewrite readiness formatting in `src/askt/llm/doctor.py` citing `data-model.md` (`Readiness Report.deterministic_ok`, `Readiness Report.llm_status`, `Readiness Report.missing`, `Readiness Report.source`, `Readiness Report.masked_key`)
- [X] T014 [US1] Wire interactive doctor flow in `src/askt/cli.py` + `src/askt/llm/doctor.py` (TTY detect, Configure now? default yes, wizard, privacy before verify, persist) per `contracts/cli-doctor.md`
- [X] T015 [US1] Point `require_llm_config` / `load_llm_config` consumers in `src/askt/cli.py` at effective resolver so saved profile enables `--llm`

**Checkpoint**: Interactive setup works with fake IO; `--llm` reads user-config when env unset

---

## Phase 4: User Story 2 - Non-Interactive / CI-Safe Doctor (Priority: P1)

**Goal**: No hang without TTY; `--non-interactive`; guidance text; `--setup` without TTY fails

**Independent Test**: Subprocess `askt doctor --non-interactive` with empty env/config exits 0 quickly with hints

### Tests for User Story 2

- [X] T016 [P] [US2] Add CLI tests in `tests/test_cli_doctor.py` for `--non-interactive` no-prompt, missing guidance, `--setup` without TTY → non-zero

### Implementation for User Story 2

- [X] T017 [US2] Add `--non-interactive` (and auto non-TTY) handling in `src/askt/cli.py` / `src/askt/llm/doctor.py` citing `data-model.md` (`Setup Session.interactive`)
- [X] T018 [US2] Print copy-pasteable env + “run askt doctor on a TTY” guidance in `src/askt/llm/doctor.py` when not ready (non-interactive)
- [X] T019 [US2] Document flags in `askt doctor -h` via `src/askt/cli.py` per `contracts/cli-doctor.md`

**Checkpoint**: Piped/`--non-interactive` doctor never blocks

---

## Phase 5: User Story 3 - Reconfigure & Verify (Priority: P2)

**Goal**: `--setup` reconfigure; keep key on Enter; verify default yes; fail ≠ verified; `--no-verify`; unverified save

**Independent Test**: Existing file + `--setup` updates model; failed verify mocked → configured (unverified) if user saves; verified_at set on success

### Tests for User Story 3

- [X] T020 [P] [US3] Add tests in `tests/test_llm_verify.py` for pass/fail mock and verified_at updates citing `data-model.md` (`LLM Profile.verified_at`)
- [X] T021 [P] [US3] Add tests in `tests/test_llm_wizard.py` / `tests/test_cli_doctor.py` for `--setup` defaults, keep-key, `--no-verify`, skip-verify → unverified

### Implementation for User Story 3

- [X] T022 [US3] Implement `--setup` / `--no-verify` flags and reconfigure defaults in `src/askt/cli.py` and `src/askt/llm/wizard.py` citing `data-model.md` (`Setup Session.force_setup`, `Setup Session.verify_requested`)
- [X] T023 [US3] Ensure failed verify never sets verified status in `src/askt/llm/doctor.py` / `src/askt/llm/store.py` citing `data-model.md` (`Readiness Report.llm_status`, `LLM Profile.verified_at`)
- [X] T024 [US3] Plain `askt doctor` when configured skips wizard (status only) in `src/askt/llm/doctor.py` per clarification

**Checkpoint**: Reconfigure + verify policies match clarifications B/A

---

## Phase 6: User Story 4 - Persist Beyond Env / Discoverability (Priority: P2)

**Goal**: New shell without env uses file; env wins; docs/help teach doctor-first

**Independent Test**: Save via wizard → unset env → doctor ready from user-config; set env → source=environment

### Tests for User Story 4

- [X] T025 [P] [US4] Add integration tests in `tests/test_llm_config_resolve.py` / `tests/test_cli_doctor.py` for file-only ready and env override `Effective Configuration.source`

### Implementation for User Story 4

- [X] T026 [US4] Ensure doctor prints config path when `source=user-config` in `src/askt/llm/doctor.py`
- [X] T027 [US4] Update `README.md` doctor-first LLM setup (interactive) + env for CI; mention `--setup`, verified vs unverified
- [X] T028 [US4] Confirm extract/generate `--llm` error text points users to `askt doctor` in `src/askt/cli.py` / `src/askt/llm/config.py`

**Checkpoint**: Happy path needs no manual exports on interactive machines

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T029 [P] Align README with `specs/003-interactive-llm-setup/quickstart.md` scenarios
- [X] T030 [P] Note interactive doctor in `CHANGELOG.md`
- [X] T031 Run quickstart scenarios 1–5 locally (6–7 optional/network); fix gaps
- [X] T032 [P] Add `.gitignore` note if needed so user `llm.json` is never committed from repo tooling paths

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup → Foundational → US1** (wizard + persist + `--llm` resolve)
- **US2** after US1 doctor entry exists (flags on same command)
- **US3** after US1 wizard/verify stubs
- **US4** after resolve + persist (can overlap late US1)
- **Polish** last

### User Story Dependencies

- **US1**: After Foundational
- **US2**: After US1 CLI doctor wiring
- **US3**: After US1 wizard + verify
- **US4**: After Foundational resolve + US1 persist (docs can trail)

### Parallel Opportunities

- T002 with T001; T007/T008 in Foundational
- T009/T010, T016, T020/T021, T025 in story test phases
- T029/T030/T032 in Polish

---

## Parallel Example: User Story 1

```bash
Task: "T009 wizard failing tests"
Task: "T010 doctor CLI failing tests"
# then
Task: "T011 wizard"
Task: "T012 verify"
Task: "T013 readiness format"
```

## Parallel Example: User Story 3

```bash
Task: "T020 verify unit tests"
Task: "T021 setup/no-verify tests"
# then T022–T024
```

---

## Implementation Strategy

### MVP First (US1 + Foundational)

1. Paths/store/resolve  
2. Wizard + doctor interactive + `--llm` reads file  
3. **STOP**: validate scripted setup + decline  

### Incremental Delivery

1. US2 non-interactive / CI  
2. US3 `--setup` + verify policies  
3. US4 docs + precedence polish  
4. Quickstart / CHANGELOG  

### Parallel Team Strategy

- Dev A: store + resolve (Foundational) → US4 tests  
- Dev B: wizard + doctor CLI (US1) → US3  
- Dev C: non-interactive tests/docs (US2/Polish)  

---

## Notes

- Cite `data-model.md` entity.field in implementing tasks above  
- Never write API keys into `<skill>/.askt/`  
- Empty `LLM Profile.api_key` only for local hosts  
- Env full profile overrides file (no field merge in v1)  
