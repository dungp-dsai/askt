# Contract: Extract / Generate engines

## Extractor

**Input**: validated Skill Package path (+ optional LLM config if `requires_llm`).

**Output**: Extraction result matching `extract.json` semantic fields (intents, behaviors, undeclared, mode).

**Requirements**:
- Skill-agnostic (no hardcoded demo skill)
- Record `engine.name` / `engine.version`
- Deterministic engine MUST work with no network

## Generator

**Input**: Extraction result (from disk or just-produced) + Skill Package context.

**Output**: Generation result matching `generate.json` (candidates both classes when applicable, counts, classifications).

**Requirements**:
- Link every candidate to ≥1 intent id
- Apply or respect deterministic checkability classification; record outcomes
- Script-checkable → declarative check specs only by default
- Skill-agnostic templates/heuristics

## Registry

- Map `name` → engine implementation
- Exactly one default per kind (`deterministic`)
- `llm` engine registered with `requires_llm=true`
- Unknown name → CLI error listing known names
- `--llm` resolves to the `llm` engine (or documented alias)

## v1 shipped engines

| Kind | Name | Default | LLM |
|------|------|---------|-----|
| extract | `deterministic` | yes | no |
| extract | `llm` | no | yes |
| generate | `deterministic` | yes | no |
| generate | `llm` | no | yes |
