# Feature Specification: Interactive LLM Setup & Doctor

**Feature Branch**: `003-interactive-llm-setup`

**Created**: 2026-12-08

**Status**: Clarified

**Input**: User description: "learn how hermes or openclaw help users setup llm. develop same for it. Doctor as well must interactive in the console"

## Clarifications

### Session 2026-12-08

- Q: After the user enters base URL, API key, and model, must a successful connection check complete before askt saves the profile as ready for `--llm`? → A: Verify offered (default yes); user may skip; save allowed; status distinguishes verified vs unverified; `--llm` works when configured even if unverified
- Q: When LLM is already configured and the user runs plain `askt doctor` interactively, should doctor offer to reconfigure? → A: Report only when already configured; reconfigure via explicit flag (e.g. `--setup`)
- Q: When LLM is missing and doctor asks “Configure LLM now?”, should the default be yes or no? → A: Default yes — Enter continues into setup
- Q: When interactive doctor saves the API key for later shells, how should the secret be stored? → A: Persist key in user-level settings store (restricted permissions; never in skill `.askt/`); env still overrides
- Q: For a local or self-hosted OpenAI-compatible server, may the user leave the API key empty during doctor setup? → A: Empty key allowed for local hosts only (`localhost` / `127.0.0.1` / `[::1]`); remote hosts require a non-empty key

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Interactive Doctor Guides LLM Setup (Priority: P1)

A new user runs `askt doctor` in an interactive terminal. They see whether deterministic and LLM-assisted modes are ready. When LLM is not ready, the console offers a short guided setup: choose or enter an OpenAI-compatible base URL, enter an API key (hidden input), enter a model id, confirm privacy notice, optionally verify connectivity, and finish with a clear “ready” status—without reading a long README first.

**Why this priority**: Today doctor only lists missing env vars; Hermes (`hermes model` / `hermes setup`) and OpenClaw (`openclaw onboard` / `configure` / `doctor`) succeed because setup is a conversation in the terminal. This is the adoption blocker for `--llm`.

**Independent Test**: In a TTY with no LLM config, run `askt doctor`, complete the prompts with valid test values (or a mockable verification path), and see readiness flip to ready; cancel mid-flow leaves prior state unchanged.

**Acceptance Scenarios**:

1. **Given** an interactive terminal and no usable LLM configuration, **When** the user runs `askt doctor`, **Then** they see deterministic status plus LLM “not ready” with missing fields, and are prompted whether to configure LLM now with **default yes** (Enter continues into setup; user can decline).
2. **Given** the user accepts setup, **When** they answer base URL, API key, and model prompts, **Then** values are validated for emptiness/format (URL must look like an http(s) base), the API key is not echoed in full on screen, and a privacy reminder appears before any remote check.
3. **Given** setup completes successfully, **When** doctor finishes, **Then** the summary shows LLM-assisted mode as ready (base URL + model visible; key masked), and subsequent `askt extract --llm` / `askt generate --llm` can resolve the same configuration without re-entering values in that environment.
4. **Given** the user declines setup or cancels (e.g. Ctrl+C / explicit no), **When** doctor exits, **Then** exit is non-destructive (no partial secret written as “ready”), deterministic guidance remains available, and exit code is success for a clean cancel/decline of optional setup (or documented non-zero only for hard failures).

---

### User Story 2 - Non-Interactive / CI-Safe Doctor (Priority: P1)

A CI job or piped script runs `askt doctor` without a TTY. It must not hang waiting for input. It prints the same readiness facts and, when LLM is missing, prints exact non-interactive setup instructions (env vars and/or flags)—matching OpenClaw’s “no TTY → print equivalent commands and exit” pattern.

**Why this priority**: Constitution requires CI-friendly CLI; interactive-only would break automation.

**Independent Test**: Run `askt doctor` with stdin/stdout not a TTY (or explicit non-interactive flag); process exits promptly with status text and no prompt; exit code documents ready vs not-ready policy.

**Acceptance Scenarios**:

1. **Given** no TTY (or `--non-interactive`), **When** `askt doctor` runs, **Then** it never blocks on prompts and prints readiness plus copy-pasteable setup guidance when LLM is missing.
2. **Given** LLM is fully configured, **When** non-interactive doctor runs, **Then** it reports ready and exits successfully without offering a wizard.
3. **Given** help text, **When** the user runs `askt doctor -h`, **Then** interactive vs non-interactive behavior and any setup-related flags are documented.

---

### User Story 3 - Reconfigure & Verify Like Mature Agent CLIs (Priority: P2)

A returning user whose LLM settings are wrong or stale runs doctor (or an explicit reconfigure path) to update base URL / key / model, optionally run a live connectivity check, and see actionable errors with retry—similar to OpenClaw verifying a real completion before saving as primary, and Hermes reconfigure showing current values as defaults.

**Why this priority**: One-shot setup is not enough; recovery UX is what users remember.

**Independent Test**: With existing config, start reconfigure, change model (keeping key via Enter-to-keep), fail a verification once, retry or skip verify per documented policy, end with coherent ready/not-ready status.

**Acceptance Scenarios**:

1. **Given** existing LLM configuration and an interactive TTY, **When** the user runs plain `askt doctor`, **Then** they see status only (no reconfigure prompt). **Given** they pass an explicit setup flag (e.g. `--setup`), **When** reconfigure runs, **Then** prompts show current non-secret values as defaults and allow keeping the existing key without re-typing it.
2. **Given** verification is offered (default yes), **When** the check fails, **Then** the CLI shows the error, does not claim **verified**, and offers retry, edit settings, save as **configured (unverified)**, or abort.
3. **Given** verification succeeds, or the user explicitly skips/saves without verify, **When** setup ends, **Then** doctor shows verified vs unverified clearly; `--llm` may run in either configured state; summary matches the persisted/effective configuration.

---

### User Story 4 - Discoverable Setup Beyond Raw Env Exports (Priority: P2)

Users can complete setup without manually inventing env var names from memory: doctor’s interactive path is the primary UX; docs and help still mention env overrides for power users and CI. Configuration used by `--llm` resolves in a clear precedence (e.g. process environment overrides saved user settings).

**Why this priority**: Hermes/OpenClaw persist to user config and still honor env; askt today is env-only, which blocks “setup once, use later.”

**Independent Test**: Save via interactive doctor with no env set → `--llm` works; set env that differs from saved config → env wins; clearing env falls back to saved config.

**Acceptance Scenarios**:

1. **Given** settings saved via interactive doctor and no conflicting env, **When** the user runs `--llm` later in a new shell, **Then** configuration is still found.
2. **Given** saved settings and later `ASKT_LLM_*` (or documented aliases) in the environment, **When** readiness or `--llm` runs, **Then** environment values take precedence and doctor shows that effective source.
3. **Given** documentation/help, **When** a new user follows doctor-first guidance, **Then** they are not required to export three variables manually for the happy path on an interactive machine.

---

### Edge Cases

- Non-TTY stdin with interactive flag forced → refuse prompts, print how to run non-interactively, non-zero or clear error.
- Empty model / non-http(s) base URL → reject with field-level message and re-prompt (interactive) or fail (non-interactive).
- Empty API key on non-local base URL → reject; empty API key on local host (`localhost` / `127.0.0.1` / `[::1]`) → allowed.
- User pastes key with accidental whitespace → trim; still never print full key in summaries.
- Offline / failed verification → show error; do not claim verified; allow explicit save as configured (unverified) or retry/abort.
- Partial wizard crash → no half-written “ready” secret file; prior good config retained.
- Multiple providers: v1 stays OpenAI-compatible single profile (custom base URL covers NVIDIA Build–style and local servers); named multi-provider catalogs can wait.
- CI with secrets in env only → doctor non-interactive reports ready; no write required.
- Permission errors writing user config → actionable stderr; suggest env-only workaround.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `askt doctor` MUST remain the primary readiness command and MUST support an **interactive console setup flow** when stdin and stdout are TTYs. When LLM configuration is **missing**, doctor MUST offer guided setup with a yes/no prompt whose **default is yes**. When LLM is **already configured**, plain `askt doctor` MUST report status only; reconfigure MUST require an explicit flag (e.g. `--setup`).
- **FR-002**: When LLM is not ready in an interactive session, doctor MUST offer guided setup for OpenAI-compatible **base URL**, **API key**, and **model** (same conceptual shape as today’s `--llm` requirements). API key MAY be empty only when the base URL host is local (`localhost`, `127.0.0.1`, or `[::1]`); non-local hosts MUST require a non-empty key.
- **FR-003**: Interactive API key entry MUST avoid echoing the secret in full (masked or silent input); summaries MUST show a masked key.
- **FR-004**: Before any remote verification call, doctor MUST surface a privacy reminder that skill/config-related traffic may leave the machine (consistent with existing `--llm` warning intent).
- **FR-005**: Doctor MUST support **non-interactive** operation when not a TTY and/or when an explicit non-interactive flag is set: no prompts, no hang, print readiness and setup instructions.
- **FR-006**: Successful interactive setup MUST persist configuration—including the API key—in a **user-level settings store** with restricted file permissions so a later shell can use `--llm` without re-entry; process environment variables MUST override saved settings when present.
- **FR-007**: Persisted secrets MUST NOT be written into skill package `<skill>/.askt/` artifacts; skill artifacts remain free of API keys. The user settings file MUST NOT be world-readable.
- **FR-008**: Doctor MUST allow **reconfigure** of an existing profile only via an explicit flag (e.g. `--setup`) in interactive mode, with current non-secret values as defaults and optional keep-existing-key behavior.
- **FR-009**: After credentials are entered, doctor MUST offer a **connectivity verification** step with **default yes**; the user MAY skip. Failure MUST be visible and MUST NOT mark the profile as **verified**. The user MAY still save as **configured (unverified)**. `--llm` MUST accept both verified and unverified configured profiles. Doctor summaries MUST distinguish verified vs unverified.
- **FR-010**: Help for `askt doctor` MUST document interactive setup (including when it auto-offers vs `--setup` reconfigure), non-interactive mode, verification, and where settings are stored at a user-visible level (path or “user config” wording without requiring source reading).
- **FR-011**: Effective configuration resolution order MUST be documented: environment overrides user settings; missing both → not ready.
- **FR-012**: Cancel/decline of optional setup MUST leave the previous configuration unchanged.
- **FR-013**: Package documentation MUST teach **doctor-first** LLM setup (interactive) and mention env vars as the CI/automation path—aligned with Hermes/OpenClaw “wizard first, env/flags for automation.”
- **FR-014**: Existing deterministic extract/generate without `--llm` MUST keep working with zero LLM configuration.
- **FR-015**: `--llm` on extract/generate MUST consume the same resolved configuration doctor manages (env + saved user settings).

### Key Entities

- **Readiness Report**: Human-readable status for deterministic mode and LLM-assisted mode, including missing fields and effective config source (env vs saved).
- **LLM Profile**: User-level OpenAI-compatible settings (base URL, API key, model) plus verification state: **verified** or **configured (unverified)**.
- **Setup Session**: One interactive doctor run’s prompts, cancel state, and whether persistence occurred.
- **Verification Result**: Pass/fail outcome of optional connectivity check with error text suitable for retry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new user on an interactive terminal with no prior config completes LLM setup via `askt doctor` alone in under **5 minutes** (no manual README env export required for the happy path).
- **SC-002**: In **100%** of automated non-TTY doctor tests, the process exits without waiting on stdin and prints missing-field guidance when LLM is unset.
- **SC-003**: After a successful interactive save with no env set, **100%** of follow-up readiness checks in a clean environment (no `ASKT_LLM_*`) report LLM ready from saved settings.
- **SC-004**: When env overrides saved settings, doctor reports the **environment** as the effective source in **100%** of override test cases.
- **SC-005**: Failed verification never yields a **verified** claim in **100%** of failing-verify test cases; skip/save-without-verify yields **configured (unverified)** in **100%** of those tests while still allowing `--llm`.
- **SC-006**: API keys never appear in full in doctor stdout summaries or skill `.askt/` artifacts in **100%** of tests that inspect those outputs; user config file mode denies world-read in permission tests where the OS allows asserting that.
- **SC-007**: Users who cancel setup retain prior config in **100%** of cancel tests; no new secret file marked ready.
- **SC-008**: At least **90%** of walkthrough participants identify “run `askt doctor` and follow prompts” as the primary LLM setup path from `--help` / README alone.

## Assumptions

- Inspired by Hermes (`hermes model` / `hermes setup`: interactive provider + key + model, persist defaults) and OpenClaw (`openclaw onboard` / `configure` / `doctor`: TTY wizards, verify before trust, non-TTY prints equivalent commands)—adapted to askt’s smaller surface (single OpenAI-compatible profile, doctor-centric).
- v1 does not require a separate top-level `askt model` command if doctor owns interactive setup; a dedicated verb MAY be added later if the doctor flow grows too large. Explicit `--setup` (name finalized at plan/implement) covers reconfigure when already configured.
- Multi-provider OAuth marketplaces (Nous Portal, ChatGPT subscription login, etc.) are out of scope; custom OpenAI-compatible base URL covers hosted and local endpoints.
- Importing keys from `~/.openclaw` / `~/.hermes` automatically is a nice-to-have stretch, not required for MVP (OpenClaw/Hermes interop can be a later story).
- “Connectivity verification” is a minimal authenticated request against the configured endpoint (e.g. models list or tiny chat); exact call shape is an implementation detail. Default offer is yes; skip → configured (unverified); `--llm` still allowed.
- Non-interactive doctor exit code policy: report status with exit 0 when the command itself succeeds; readiness “LLM not ready” is informational unless an explicit `--strict` (or similar) is introduced—default remains CI-friendly like today’s doctor.
- User-level config lives outside the git project (home/app config dir) and stores the API key with restricted permissions; team-shared secrets remain env/CI secrets. Env always wins over the saved file when set.
