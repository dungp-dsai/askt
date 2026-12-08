# Research: Intent Extraction & Test Generation CLI

## 1. CLI shape (subcommand dispatch)

**Decision**: Keep a single `askt` entry point; add subcommands `doctor`, `extract`, `generate` (and engine list via `extract --list-engines` / `generate --list-engines` or `askt engines`).

**Rationale**: Constitution requires one product CLI; Spec clarifications map “two CLIs” to two verbs. SkillEvaluator uses verb + path (`validate ./skill`, `doctor`).

**Alternatives considered**: Separate console scripts (`askt-extract`) — rejected (constitution). Nested `askt skill extract` — more typing, little gain for v1.

## 2. Deterministic extract (generalized baseline)

**Decision**: Port the baseline’s dual-view approach: documentation intents from `SKILL.md` (frontmatter, requirements, conditionals, headings) + Python AST behaviors from `scripts/**/*.py`; word-overlap (or improved token overlap) to mark undeclared behaviors. Output stable `Intent`/`Behavior` records with source locations.

**Rationale**: Spec requires LLM-free path and skill-agnostic behavior; baseline proven on youtube-watcher but must not hardcode that skill.

**Alternatives considered**: LLM-only extract — violates FR-006. Language-server/semantic analysis — too heavy for v1.

## 3. LLM extract/generate engines

**Decision**: Register named engines `deterministic` (default) and `llm`. Flag `--llm` selects the `llm` engine. LLM client speaks OpenAI-compatible Chat Completions (`base_url`, `api_key`, `model`). Emit privacy warning unless `ASKT_LLM_PRIVACY_ACK=1` (or documented equivalent).

**Rationale**: Clarifications lock OpenAI-compatible + opt-in + warning. Maps cleanly to registry (FR-021).

**Alternatives considered**: Auto-LLM when key present — rejected. Vendor SDKs — unnecessary for v1.

## 4. Checkability classification

**Decision**: Rule table on intent text/kind: agent verbs (summarize, answer, question, explain for user, …) → `live-agent`; script/IO/error/install/CLI promises → `script-checkable`; mixed → `both`. Record `classification` + `classification_rule` on each intent. Engines may refine but must persist outcome.

**Rationale**: Clarification Option C; works offline; aligns with baseline `LIVE_ONLY` keyword idea, generalized and documented.

**Alternatives considered**: LLM-only classification — rejected. User manual tags only — poor UX for happy path.

## 5. Artifact layout

**Decision**: Default directory `<skill>/.askt/` with versioned JSON:
- `extract.json` — schema_version, engine, intents, behaviors, undeclared
- `generate.json` — schema_version, engine, candidates[], counts by class, intent classifications

Optional `--output DIR` overrides root. Docs recommend gitignore `.askt/`.

**Rationale**: Clarifications on location + gitignore; single family for all engines (FR-022).

**Alternatives considered**: CWD `.askt/` — multi-skill collision. Home cache only — hurts co-location.

## 6. Generate auto-extract + refresh

**Decision**: If `extract.json` missing → run extract (same `--llm` / `--extractor` as generate’s extract phase) then generate. If present → reuse unless `--refresh`. Refresh re-extracts then generates.

**Rationale**: Clarifications A then B on those questions.

**Alternatives considered**: Always re-extract — costly. mtime auto — deferred (spec says no mtime in v1).

## 7. Script-checkable candidate content

**Decision**: Declarative objects: `id`, `intent_ids`, `purpose`, `class=script-checkable`, plus `inputs` / `expectations` / `assertions` (at least one structured field). Live-agent: `prompt`, `expected_output`, `assertions`. No pytest files by default.

**Rationale**: Clarification Option B; keeps engines comparable; later `askt test` can consume specs.

**Alternatives considered**: Emit pytest stubs — deferred opt-in.

## 8. Pluggable registry (v1)

**Decision**: In-tree dict/registry keyed by name; `Extractor`/`Generator` protocols (Protocol or ABC). Future: packaging entry points `askt.extractors` / `askt.generators` without changing CLI verbs.

**Rationale**: Spec allows in-tree for v1; contracts must exist now so new algorithms plug cleanly.

**Alternatives considered**: Hardcoded if/else for llm vs deterministic — fights FR-019. Full plugin system day one — scope creep.

## 9. Fixture skills

**Decision**: Ship two fixtures under `tests/fixtures/skills/`: (1) script-oriented skill derived from youtube-watcher lineage; (2) docs/agent-oriented skill (e.g. text summarizer with little/no scripts) so SC-003 and dual-class generation are testable.

**Rationale**: Spec requires ≥2 distinct skills; avoids youtube-only generalization failure.

**Alternatives considered**: Single fixture — fails SC-003.

## 10. CLI library choice

**Decision**: Stay on stdlib `argparse` subparsers for v1 to match bootstrap CLI and minimize deps; structure modules so Click/Typer migration is possible later if needed.

**Rationale**: Bootstrap already uses argparse; constitution prefers simplicity.

**Alternatives considered**: Typer/Click — nicer UX, extra dependency not required for gates.
