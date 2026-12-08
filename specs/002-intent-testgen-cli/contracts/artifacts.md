# Contract: `<skill>/.askt/` artifacts

## Paths

| File | Producer | Consumer |
|------|----------|----------|
| `extract.json` | `askt extract` | `askt generate`, future `askt test` |
| `generate.json` | `askt generate` | humans, CI, future runners |

Default root: `<skill>/.askt/`. Override with `--output`. Docs recommend gitignoring `.askt/`.

## Common envelope

```json
{
  "schema_version": "1.0.0",
  "engine": {"name": "deterministic", "version": "0.1.0"},
  "skill": {"path": "...", "name": "..."}
}
```

`engine` MUST be present on every successful write (SC-010).

**Terminology**: Intent uses `checkability` (`script-checkable` | `live-agent` | `both`). Each candidate uses `class` (`script-checkable` | `live-agent` only). Artifact `counts` keys use underscores (`script_checkable`, `live_agent`) while enum string values keep hyphens.

## `extract.json` (minimum)

- `intents[]`: `id`, `statement`, `expected_result?`, `source`, `checkability`, `classification_rule`
- `behaviors[]`: `id`, `description`, `source`, `kind?`
- `undeclared[]`: behavior ids or objects not linked to docs
- `mode`: `deterministic` | `llm`
- `skill`: path/name reference (envelope)

## `generate.json` (minimum)

- `candidates[]` each with `id`, `intent_ids` (non-empty), `purpose`, `class`
- `class=script-checkable` → ≥1 of `inputs` | `expectations` | `assertions`
- `class=live-agent` → `prompt` + (`expected_output` and/or `assertions`)
- `counts`: `{ "script_checkable": N, "live_agent": M }`
- `intent_classifications`: map of intent id → checkability
- `source_extract`: pointer to extract engine/schema_version used
- `schema_version` + `engine` on envelope (same as common envelope)

## Compatibility

All engines MUST write this family. Newer `schema_version` values MUST be documented; readers SHOULD fail clearly on unsupported versions.
