# Feature Specification: Intent Extraction & Test Generation CLI

**Feature Branch**: `002-intent-testgen-cli`

**Created**: 2026-12-08

**Status**: Ready for implementation

**Input**: User description: "Based on skill-testing-baseline, one CLI for intents extraction and one for test cases generation. Generalize for any skills (not only youtube-watcher). Perfectly setup and configure LLM when using the package. Learn terminal/design patterns from NVIDIA SkillEvaluator and similar agent frameworks."

## Clarifications

### Session 2026-12-08

- Q: When `askt generate` finishes, what should the primary deliverable be for the user? → A: Both in one run — script-checkable candidates and live-agent cases, clearly tagged
- Q: When should `askt generate` use an LLM by default? → A: Deterministic by default; LLM only with explicit opt-in (e.g. `--llm`)
- Q: Where should extract and generate write their default output artifacts when the user does not pass an output path? → A: Beside the skill package (e.g. `<skill>/.askt/`)
- Q: If the user runs `askt generate` on a skill and no extraction artifact exists yet, what should happen? → A: Automatically run extract (deterministic unless `--llm`), then generate
- Q: For the first release, which LLM providers must the readiness check treat as officially supported for `--llm` mode? → A: Generic OpenAI-compatible provider (base URL + key + model) as the supported path
- Q: How should extract/generate be structured so new algorithms can be plugged in over time? → A: Pluggable engines behind stable contracts/registry; CLI stays thin; defaults remain deterministic; same versioned artifacts for all engines
- Q: What should a script-checkable generated candidate include as its usable content? → A: Declarative check spec in the artifact (purpose, inputs/expectations/assertions) — no executable test files by default
- Q: How should the product decide whether an intent gets script-checkable cases, live-agent cases, or both? → A: Deterministic classification rules from intent text/kind (script vs agent vs both); engines may refine but must record the rule/outcome
- Q: When the user runs extract or generate with `--llm`, should the CLI warn that skill contents may be sent to a remote model endpoint? → A: Non-blocking warning each `--llm` run (suppressible via documented opt-out)
- Q: When `askt generate` finds an existing extraction artifact under `<skill>/.askt/`, when should it re-run extract? → A: Reuse existing artifact by default; re-extract only with an explicit refresh flag
- Q: Should package documentation recommend that `<skill>/.askt/` be gitignored by default? → A: Recommend gitignore `.askt/` by default; document optional commit-for-fixtures

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Extract Intents from Any Skill (Priority: P1)

A skill author points `askt` at a skill folder (any skill following the shared skill package layout, not a single hard-coded example). They receive a clear list of declared intents, related code behaviors where discoverable, and undeclared behaviors (things the skill does that docs never promise)—as human-readable output and an optional machine-readable artifact.

**Why this priority**: Intent extraction is the foundation for systematic skill testing; without generalized extraction, test generation cannot target arbitrary skills.

**Independent Test**: Run the intents-extraction command on two different skill folders; both produce intent/behavior reports without skill-specific hard-coding; exit codes reflect success vs invalid skill path.

**Acceptance Scenarios**:

1. **Given** a valid skill folder with documentation and optional scripts, **When** the user runs the intents-extraction command on that path, **Then** they see declared intents with traceable sources (file/section or line references where available) on stdout (or a documented report path).
2. **Given** the same skill, **When** extraction completes, **Then** undeclared behaviors (code/docs mismatch) are listed separately from declared intents when code is present.
3. **Given** a path that is not a skill folder, **When** the user runs extraction, **Then** a clear error is written to stderr and the process exits non-zero.
4. **Given** extraction succeeds without an explicit output path, **When** machine-readable artifacts are written, **Then** they are placed under `<skill>/.askt/` (overridable via an output flag).
5. **Given** two different skills (different domains), **When** extraction is run on each, **Then** both succeed without requiring skill-specific configuration beyond the skill path.

---

### User Story 2 - Generate Test Cases from Intents (Priority: P1)

A skill author (or CI job) takes extracted intents—or runs generation against a skill path that triggers extraction as needed—and receives **both** kinds of candidates in one run: **script-checkable** cases (runnable later without a live agent) and **live-agent** cases (prompts/assertions for agent evaluation), each clearly tagged. Cases are skill-agnostic in form, linked to intents, and reviewable before use.

**Why this priority**: The research baseline relied on hand-written, skill-specific tests; productizing dual-class generation for any skill is the core leap from the prototype and aligns with SkillEvaluator-style eval datasets plus harness checks.

**Independent Test**: Run the test-generation command on a skill path (auto-loading or creating `<skill>/.askt/extract.json` as needed); receive linked candidates that include both script-checkable and live-agent tags where applicable; confirm output is not hard-coded to a single example skill.

**Acceptance Scenarios**:

1. **Given** a skill with extracted intents available (fresh run or prior artifact under `<skill>/.askt/`), **When** the user runs the test-generation command, **Then** candidate test cases are produced with stable ids, explicit links to intent ids, and a checkability tag of either script-checkable or live-agent.
1a. **Given** a skill with **no** extraction artifact yet, **When** the user runs generate on the skill path, **Then** the tool automatically runs extract first (deterministic unless `--llm` was requested), writes the extract artifact under `<skill>/.askt/`, then generates candidates.
1b. **Given** a skill with an **existing** extraction artifact, **When** the user runs generate without a refresh flag, **Then** extract is not re-run and generation uses the existing artifact.
1c. **Given** an existing extraction artifact, **When** the user runs generate with an explicit refresh flag, **Then** extract runs again (honoring `--llm` if set), overwrites the extract artifact, then generates.
2. **Given** generated cases, **When** the user inspects the report or artifact, **Then** each case states what it checks in plain language, which intent(s) it covers, which class it belongs to (script vs live-agent), and—for script-checkable cases—structured check fields (inputs / expectations / assertions) without requiring an executable test file by default.
3. **Given** intents classified by deterministic rules as live-agent, script-checkable, or both, **When** generation runs, **Then** cases match that classification (no fake script tests for live-only intents), and the artifact/report records the classification outcome per intent.
4. **Given** generation succeeds without an explicit output path, **When** artifacts are written, **Then** both classes are stored under `<skill>/.askt/` in one documented structured artifact family (overridable via an output flag).
5. **Given** a second unrelated skill, **When** generation is run, **Then** cases of both classes (as applicable) are produced for that skill’s intents without using templates unique to the first skill.
6. **Given** a skill whose intents are only script-checkable (or only live-agent), **When** generation runs, **Then** the absent class may be empty, and the summary states counts per class.

---

### User Story 3 - Configure and Verify LLM Use Cleanly (Priority: P2)

A user installing `askt` can discover how LLM features are configured, verify readiness before paying for or waiting on model calls, and run extraction/generation in a keyless or LLM-assisted mode with predictable behavior—similar in spirit to “doctor / validate / provider env” flows in mature evaluator CLIs.

**Why this priority**: Poor LLM setup UX blocks adoption; SkillEvaluator-style readiness and env-based provider config are expected by practitioners.

**Independent Test**: With no LLM configured, readiness check explains what is missing and extraction still offers a deterministic path; with LLM configured, readiness passes and LLM-assisted mode is available.

**Acceptance Scenarios**:

1. **Given** a fresh install, **When** the user runs the readiness/doctor-style command, **Then** they see whether the OpenAI-compatible settings (base URL, API key, model) are configured vs missing, without crashing.
2. **Given** no LLM credentials, **When** the user runs intents extraction in default/offline-capable mode, **Then** deterministic extraction still works and the CLI states that LLM enrichment was skipped.
3. **Given** valid LLM configuration, **When** the user explicitly opts into LLM-assisted extraction or generation (e.g. `--llm`), **Then** the command uses that configuration, records which provider/mode produced the result, and prints a non-blocking warning that skill contents may be sent to the configured remote endpoint (unless a documented opt-out is set).
4. **Given** invalid or incomplete LLM configuration while LLM mode was explicitly requested, **When** the command runs, **Then** it fails with actionable stderr guidance (what to set) and non-zero exit—without hanging.
5. **Given** LLM credentials are configured but the user did **not** pass the LLM opt-in, **When** they run extract or generate, **Then** the command stays in deterministic mode and does not call the LLM.
6. **Given** documentation shipped with the package, **When** a new user follows it, **Then** they can complete provider setup and a successful LLM-assisted run in under 15 minutes.

---

### User Story 4 - Terminal Experience Matches Pytest-Like Skill Tooling (Priority: P2)

A user learns a small command set under the single `askt` CLI: extract intents, generate tests, check LLM/environment readiness, with human-readable progress by default, optional structured output, and CI-friendly exit codes—aligned with constitution CLI-first / pytest-parity goals and patterns from SkillEvaluator-like tools (subcommand verbs, path-to-skill argument, doctor/readiness, tiered offline vs online modes).

**Why this priority**: Two capabilities must feel like one coherent product, not two unrelated scripts.

**Independent Test**: From `--help`, a new user can identify the extract, generate, and readiness commands; each accepts a skill path; `--help` on each command documents LLM-related flags/env without reading external docs.

**Acceptance Scenarios**:

1. **Given** `askt` is installed, **When** the user runs top-level help, **Then** intents extraction, test generation, and readiness appear as first-class commands (or clearly named equivalents).
2. **Given** any of those commands, **When** the user passes `-h`/`--help`, **Then** required arguments (skill path), output options, and LLM mode options are documented.
3. **Given** a successful run, **When** the user runs extract/generate/doctor in v1 (no quiet/JSON-only mode yet), **Then** progress and a short summary appear on the terminal; machine-readable details are under `<skill>/.askt/` (or `-o`).
4. **Given** failure, **When** the command exits, **Then** stderr carries the reason and exit code is non-zero for CI.

---

### User Story 5 - Swap and Extend Extract/Generate Engines (Priority: P2)

A contributor or power user improves extraction or generation by adding or selecting a named engine (algorithm backend) without changing the skill path workflow or artifact locations. Defaults stay deterministic; experimental engines are opt-in by name or LLM flag.

**Why this priority**: The product is a research/engineering playground for better extract/generate methods; hard-wiring one algorithm would force forks and block iteration.

**Independent Test**: List available extract and generate engines; run default engine; run a second registered engine by name on the same skill; both write compatible artifacts under `<skill>/.askt/` with engine identity recorded.

**Acceptance Scenarios**:

1. **Given** more than one extract engine is registered, **When** the user lists engines (via help or a list subcommand/flag), **Then** they see each engine’s name and which is default.
2. **Given** a non-default extract or generate engine name, **When** the user selects it explicitly, **Then** that engine runs and the artifact/report records which engine produced the result.
3. **Given** an unknown engine name, **When** the user selects it, **Then** the command fails with a clear error listing known engines.
4. **Given** a new engine that honors the shared contracts, **When** it is registered, **Then** extract/generate remain usable via the same commands and default artifact paths without a new top-level CLI verb per algorithm.

---

### Edge Cases

- Skill has docs but no scripts: extraction still returns doc intents; undeclared code behaviors are empty or explicitly “no code scanned.”
- Skill has scripts but sparse docs: undeclared behaviors dominate; generation may produce fewer high-confidence cases and must say so.
- Empty or malformed skill folder: fail fast with validation errors.
- Partial LLM outage mid-run under `--llm` (or an LLM-required engine): fail closed with a clear error and non-zero exit—do not silently fall back to deterministic output for that run.
- Privacy: `--llm` sends skill-derived content off-machine; warning is required unless suppressed; opt-out does not imply silent auto-LLM without `--llm`.
- Re-running generation with the same inputs: ids MUST be stable for diffing (same engine + same intent set → same case ids).
- Very large skills: command MUST enforce a documented size/time guard (refuse or truncate with a clear message)—must not hang indefinitely.
- Selecting an engine that requires LLM without opt-in/config: fail with guidance (same as `--llm` missing config), or refuse selection if the engine declares LLM-required.
- Two engines writing the same default artifact paths: last successful run wins unless the user sets a distinct output path; report always names the engine used.
- Stale extract after skill edits: user must pass refresh (or delete the artifact); generate does not auto-detect mtime staleness in v1.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The product MUST expose intents extraction as a first-class `askt` command that accepts a skill directory path.
- **FR-002**: The product MUST expose test-case generation as a first-class `askt` command that accepts a skill directory path; extraction input is loaded from (or written to) the skill’s artifact root (`<skill>/.askt/` or `--output`), not from a standalone extract-file CLI argument in v1.
- **FR-002a**: When generate is invoked with a skill path and no usable extraction artifact exists under the default (or specified) location, the product MUST automatically run extract first (honoring the same LLM opt-in flag as generate), persist the extract artifact, then generate.
- **FR-002b**: When a usable extraction artifact already exists, generate MUST reuse it by default and MUST NOT re-run extract unless the user passes an explicit refresh flag; refresh MUST re-run extract (honoring `--llm` if set) before generate.
- **FR-003**: Extraction and generation MUST work for arbitrary skills that follow the supported skill package layout (documentation entry file plus optional scripts/assets)—NOT only a single example skill.
- **FR-004**: Extraction MUST identify declared intents from skill documentation with source traceability (file and line or section when available).
- **FR-005**: When scripts are present, extraction MUST identify observable behaviors and flag undeclared behaviors (implemented but undocumented).
- **FR-006**: Extraction MUST support a deterministic mode that does not require an LLM.
- **FR-007**: Extraction MUST support an optional LLM-assisted mode that can enrich or refine intents when configured; LLM MUST be used only when the user explicitly opts in (e.g. `--llm`), not merely because credentials exist.
- **FR-007a**: On each `--llm` (or equivalent) run, the CLI MUST emit a non-blocking warning that skill contents may be sent to the configured remote endpoint; users MUST be able to suppress the warning via a documented opt-out without removing the need for explicit `--llm`.
- **FR-008**: Generation MUST produce candidate test cases linked to intent identifiers, each with a human-readable purpose and an explicit checkability class: **script-checkable** or **live-agent**.
- **FR-008a**: Script-checkable candidates MUST include a **declarative check spec** (purpose plus structured inputs, expectations, and/or assertions) in the machine-readable artifact; generate MUST NOT write executable test suite files into the user’s project by default (stubs under `.askt/` MAY be a later opt-in, out of default scope).
- **FR-009**: Generation MUST NOT emit skill-hardcoded fixtures unique to one demo skill as its only strategy; generation logic MUST be skill-agnostic.
- **FR-010**: In a single generate run, the product MUST emit **both** classes when applicable: script-checkable candidates for harness/script verification and live-agent candidates (prompts/assertions) for agent evaluation; intents that cannot be script-checked MUST NOT be silently emitted as script-checkable.
- **FR-010c**: The product MUST apply **deterministic classification rules** from intent text/kind to assign script-checkable, live-agent, or both; generate engines MAY refine but MUST record the classification outcome; classification MUST work without an LLM.
- **FR-010a**: Generation output MUST summarize counts per class (script-checkable vs live-agent), including zero when a class has no cases.
- **FR-010b**: Generation MUST run in deterministic mode by default; LLM-assisted generation MUST require the same explicit opt-in as extraction and MUST NOT auto-enable merely because credentials exist.
- **FR-011**: Both commands MUST support human-readable terminal output by default and MUST write machine-readable artifacts by default under `<skill>/.askt/` unless the user overrides the output path.
- **FR-011a**: Documentation MUST note that `<skill>/.askt/` is the default artifact location, **recommend gitignoring it by default**, and document an optional path for teams that intentionally commit golden/fixture artifacts.
- **FR-012**: Both commands MUST use stdout for primary successful output/summaries and stderr for errors, with non-zero exit on failure.
- **FR-013**: The product MUST provide a readiness command that reports LLM/provider configuration status and whether deterministic-only vs LLM-assisted modes are available.
- **FR-014**: For v1, official LLM-assisted support MUST be an **OpenAI-compatible** HTTP configuration: API base URL, API key, and model id, discoverable via documented environment and/or user config; readiness MUST validate these three; missing config MUST yield actionable errors.
- **FR-014a**: Docs MUST show how common hosted endpoints (including NVIDIA Build–style OpenAI-compatible APIs) map onto that single configuration shape—without requiring a separate vendor-specific integration as the only path.
- **FR-015**: When `--llm` is set (or an engine with `requires_llm=true` is selected) and configuration is missing, incomplete, or the remote call fails, the CLI MUST fail closed with actionable stderr guidance and a non-zero exit—MUST NOT silently fall back to deterministic results for that run. Deterministic mode applies only when the user did not request LLM.
- **FR-016**: Package documentation MUST include a setup path: install → readiness check → deterministic extract → optional LLM config → LLM-assisted extract/generate.
- **FR-017**: Command help text MUST document skill path usage, output options, and LLM mode selection without requiring the user to open a separate guide for the happy path.
- **FR-018**: Extraction and generation outputs MUST be suitable as inputs to later test execution / reporting features (stable ids, intent links), even if execution is out of scope for this feature.
- **FR-019**: Extraction and generation MUST be implemented as **pluggable engines** behind stable input/output contracts so algorithms can be added or replaced without changing the primary CLI verbs or default artifact locations.
- **FR-020**: The product MUST maintain a **registry** of named extract engines and named generate engines, including a documented default for each (deterministic).
- **FR-021**: Users MUST be able to select a non-default engine by name (flag or equivalent); `--llm` MAY map to a registered LLM-backed engine rather than a one-off code path.
- **FR-022**: Every engine MUST emit the same versioned artifact family (intents/behaviors/candidates with required fields); artifacts MUST record which engine (name/version) produced them.
- **FR-023**: Adding a new in-tree or extension engine MUST NOT require a new top-level command; discovery of available engines MUST be possible from the CLI (list or help).
- **FR-024**: Engine contracts MUST stay skill-agnostic (any compliant skill package), matching FR-003/FR-009.

### Key Entities

- **Skill Package**: A folder representing one agent skill (docs entry + optional scripts/assets) supplied as a path argument.
- **Intent**: A declared or inferred testable promise of the skill, with id, statement, expected outcome, source reference, and checkability classification (script-checkable, live-agent, or both).
- **Behavior**: An observable action inferred from skill code/docs, with id, description, and source reference.
- **Undeclared Behavior**: A behavior present in code without a matching documented intent.
- **Test Case Candidate**: A generated check with id, purpose, linked intent ids, and checkability class (**script-checkable** or **live-agent**); both classes are first-class deliverables of one generate run.
- **Script-Checkable Case**: A candidate intended for later harness/script execution without a live agent; content is a declarative check spec (not an executable test file by default).
- **Live-Agent Case**: A candidate intended for live agent evaluation (prompt, expected outcome, assertions).
- **Extraction Artifact**: Structured result of an extraction run, stored by default under `<skill>/.askt/`, consumable by generation or external tools.
- **Skill Artifact Directory**: Default folder `<skill>/.askt/` holding extract/generate outputs for that skill package.
- **LLM Configuration**: OpenAI-compatible settings (base URL, API key, model) that enable LLM-assisted modes; validated by readiness checks.
- **Extract Engine**: A named, replaceable algorithm that turns a skill package into intents/behaviors under the shared extract contract.
- **Generate Engine**: A named, replaceable algorithm that turns extraction results into script-checkable and live-agent candidates under the shared generate contract.
- **Engine Registry**: The catalog of available extract/generate engines and their defaults, queryable by the CLI.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can run deterministic intents extraction on a new compliant skill folder and obtain a non-empty intent report in under 2 minutes for a typical small skill (without LLM), with default artifacts under `<skill>/.askt/`.
- **SC-002**: Users can run test generation for that skill and receive at least one candidate for each script-checkable intent (or an explicit reason for zero), and live-agent intents appear only as live-agent-tagged cases; the run summary always reports counts for both classes and records per-intent checkability classification.
- **SC-002a**: For a fixture skill that has both script-checkable and live-agent intents, a single generate run produces a non-empty set in each class in 100% of successful runs.
- **SC-002b**: With an existing extract artifact, generate without refresh does not re-run extract in 100% of automated CLI tests; with refresh, extract runs again before generate.
- **SC-003**: 100% of extraction/generation happy-path commands work against at least two distinct example skills in the project’s fixtures without skill-specific forks in the user workflow.
- **SC-004**: With no LLM configured, readiness check completes in under 10 seconds and clearly lists what is missing for LLM mode; deterministic extract still succeeds.
- **SC-005**: With valid OpenAI-compatible LLM configuration (base URL, key, model), users complete first LLM-assisted extract or generate following package docs in under 15 minutes, including seeing the privacy warning on the first `--llm` run unless opted out.
- **SC-006**: 90% of new users identifying extract vs generate vs readiness from `--help` alone in usability review (or equivalent walkthrough checklist).
- **SC-007**: Invalid skill path or explicit LLM-required-but-missing-config failures return non-zero exit in 100% of automated CLI tests.
- **SC-008**: Generated cases include intent linkage for 100% of emitted cases (no orphan generated cases without an intent id).
- **SC-008a**: 100% of script-checkable candidates in a successful generate artifact include structured check fields (at least one of: inputs, expectations, assertions) in addition to purpose text.
- **SC-009**: Users can list extract and generate engines and run a non-default registered engine on a fixture skill with compatible artifacts in under 5 minutes following docs.
- **SC-010**: 100% of successful extract/generate artifact writes include the engine name used, so runs from different algorithms are distinguishable.

## Assumptions

- Commands ship as subcommands of the existing `askt` CLI (not separate unrelated binaries), preserving a single installable product surface per the constitution; “one CLI for extraction and one for generation” means two command verbs under `askt`.
- Supported skill layout for v1: primary document MUST be `SKILL.md` at the skill root, plus optional `scripts/` (and other assets); missing `SKILL.md` → invalid skill.
- v1 generate is skill-path-first only; consuming a prior extract means reading `<skill>/.askt/extract.json` (or `--output`), not a separate “generate from file” verb/arg.
- Quiet / JSON-only machine modes are deferred; v1 default is human summary on stdout plus machine-readable artifacts under `.askt/`.
- This feature covers **extract** and **generate** (plus readiness/LLM setup UX). Full test **execution**, fuzzing, mutation scoring, and live agent evaluation remain adjacent/future capabilities unless already present from earlier work.
- Deterministic extraction and generation are the default path (inspired by the skill-testing-baseline’s rule/static approach, generalized); LLM-assisted mode is optional enrichment only when explicitly opted in (e.g. `--llm`), never auto-selected just because keys are present.
- Test generation produces **candidates** for human or CI review in **both** classes (script-checkable and live-agent) in one run; script-checkable content is a **declarative check spec** in the artifact (not executable project tests by default); default write location is `<skill>/.askt/`; automatic merge into a project’s suite may require an explicit write/confirm flag in a later feature.
- Default artifact root is beside the skill (`<skill>/.askt/`), not the process cwd, so multi-skill repos keep outputs co-located with each skill; docs recommend gitignoring `.askt/` unless the team opts into committed fixtures.
- `askt generate <skill>` is a one-command happy path: missing extract artifact triggers automatic extract (deterministic unless `--llm`), then generate; an existing artifact is reused unless the user passes an explicit refresh flag.
- Extract and generate are **pluggable**: stable contracts + registry of named engines; CLI remains `extract` / `generate` / `doctor`; v1 ships deterministic defaults plus an LLM-backed option; further algorithms plug in without new top-level verbs. Third-party plugin packaging MAY follow in a later release; in-tree registry is sufficient for v1 as long as the contracts exist.
- Live-agent cases are dataset/prompt artifacts for later live evaluation; this feature does not execute the live agent.
- Intent checkability (script vs live-agent vs both) is decided by documented deterministic rules from intent wording/kind; LLM is not required for classification.
- LLM provider configuration for v1 is a single **OpenAI-compatible** path (base URL + API key + model) via environment and/or user config, with a readiness command analogous to SkillEvaluator’s doctor/env checks; vendor-specific SDKs are not required for the happy path.
- Each `--llm` run shows a suppressible non-blocking privacy warning about remote transmission of skill content.
- Machine-readable artifacts use a versioned structured format so later `askt test` / report features can consume them.
