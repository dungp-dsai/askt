# Data Model: Intent Extraction & Test Generation CLI

## Entities

### Skill Package

| Field | Rules |
|-------|--------|
| `path` | Existing directory |
| `skill_doc` | Primary doc present; v1 requires `SKILL.md` at skill root |
| `scripts` | Optional `scripts/` tree (`.py` scanned for behaviors) |

**Validation**: Missing/invalid package (including missing `SKILL.md`) → CLI error, exit ≠ 0.

### Intent

| Field | Rules |
|-------|--------|
| `id` | Stable string (e.g. `I1`, deterministic for same engine+skill content) |
| `statement` | Non-empty |
| `expected_result` | Optional short outcome text |
| `source` | `{file, line?, section?}` required when known |
| `checkability` | Enum: `script-checkable` \| `live-agent` \| `both` |
| `classification_rule` | Short id/name of rule applied |

### Behavior

| Field | Rules |
|-------|--------|
| `id` | Stable (e.g. `B1`) |
| `description` | Non-empty |
| `source` | `{file, line}` preferred |
| `kind` | e.g. command, exit, transform, input, … |

### Undeclared Behavior

Behavior with no matched documented intent (link set empty).

### Extraction Artifact (`extract.json`)

| Field | Rules |
|-------|--------|
| `schema_version` | Semver string for artifact format (start `1.0.0`) |
| `engine` | `{name, version}` required |
| `skill` | Path or name reference |
| `intents` | List[Intent] |
| `behaviors` | List[Behavior] |
| `undeclared` | List[Behavior id or embedded Undeclared] |
| `mode` | `deterministic` \| `llm` |

**Lifecycle**: created by extract; reused by generate; replaced on `--refresh` or explicit extract overwrite.

### Test Case Candidate

| Field | Rules |
|-------|--------|
| `id` | Stable (e.g. `T1`, `L1`) |
| `intent_ids` | Non-empty list |
| `purpose` | Non-empty human text |
| `class` | `script-checkable` \| `live-agent` |
| Script fields | At least one of `inputs`, `expectations`, `assertions` |
| Live fields | `prompt` required; `expected_output` and/or `assertions` |

### Generation Artifact (`generate.json`)

| Field | Rules |
|-------|--------|
| `schema_version` | `1.0.0` initially |
| `engine` | `{name, version}` |
| `source_extract` | Reference to extract artifact engine/schema |
| `candidates` | List[Test Case Candidate] |
| `counts` | `{script_checkable: n, live_agent: n}` |
| `intent_classifications` | Map intent id → checkability |

### LLM Configuration

| Field | Rules |
|-------|--------|
| `base_url` | Required for LLM-ready |
| `api_key` | Required for LLM-ready (never written into skill artifacts) |
| `model` | Required for LLM-ready |
| `privacy_ack` | Opt-out for warning when set |

### Extract / Generate Engine (registry)

| Field | Rules |
|-------|--------|
| `name` | Unique in registry |
| `version` | Engine version string |
| `requires_llm` | bool |
| `default` | Exactly one default per registry |

## State: generate × extract artifact

```text
generate(skill)
  if refresh:
    extract → write extract.json → generate → write generate.json
  else if extract.json missing:
    extract → write extract.json → generate → write generate.json
  else:
    load extract.json → generate → write generate.json
```

## Relationships

- Skill Package 1—* Intent / Behavior (via extract)
- Intent 1—* Test Case Candidate (via generate; linkage required)
- Extract Engine produces Extraction Artifact
- Generate Engine consumes Extraction Artifact → Generation Artifact
