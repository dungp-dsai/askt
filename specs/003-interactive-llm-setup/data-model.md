# Data Model: Interactive LLM Setup & Doctor

## Entities

### LLM Profile (persisted)

| Field | Rules |
|-------|--------|
| `schema_version` | String; start `1.0.0` |
| `base_url` | Required; `http://` or `https://`; trailing slash stripped on normalize |
| `api_key` | String; may be empty **only** if host is local (`localhost`, `127.0.0.1`, `::1`); otherwise non-empty |
| `model` | Required non-empty |
| `verified_at` | ISO-8601 timestamp string or `null` if unverified |
| `updated_at` | ISO-8601 when last successfully saved |

**Storage**: User config file (see research); file mode `0600` where OS supports.

**Never stored in**: `<skill>/.askt/*` artifacts.

### Effective Configuration (runtime)

Resolved profile used by doctor and `--llm`:

| Field | Rules |
|-------|--------|
| `base_url`, `api_key`, `model` | Same validation as LLM Profile |
| `source` | `environment` \| `user-config` |
| `verification` | `verified` \| `unverified` \| `n/a` (env profiles may omit verified_at → treat as unverified unless only used for readiness “configured”) |
| `privacy_ack` | From `ASKT_LLM_PRIVACY_ACK` env (unchanged from feature 002) |

**Resolution (v1)**:
1. If env supplies a complete profile (base URL + model + key-or-local-empty) → `source=environment`
2. Else if user file supplies a complete profile → `source=user-config`
3. Else → not configured

No field-level merge in v1.

### Readiness Report

| Field | Rules |
|-------|--------|
| `deterministic_ok` | Always true for v1 doctor |
| `llm_status` | `not_ready` \| `configured_unverified` \| `configured_verified` |
| `missing` | List of missing field names when not ready |
| `source` | Effective source when configured |
| `masked_key` | e.g. `sk-…xxxx` or `(empty)` for local |

### Setup Session (ephemeral)

| Field | Rules |
|-------|--------|
| `interactive` | True only if TTY and not `--non-interactive` |
| `force_setup` | True if `--setup` |
| `cancelled` | True if user declined/Ctrl+C → no persist |
| `verify_requested` | User answer / `--no-verify` |

### Verification Result

| Field | Rules |
|-------|--------|
| `ok` | bool |
| `error` | Optional human message |
| `checked_at` | Timestamp when attempted |

## State: doctor run

```text
doctor
  report status from effective config
  if non-interactive or not TTY:
    print guidance if not ready; exit 0
  if configured and not --setup:
    exit 0 (status only)
  if not configured:
    prompt Configure now? [Y/n]
    if no → exit 0
  if not configured or --setup:
    wizard → validate → privacy note
    verify? [Y/n] (unless --no-verify)
    persist profile (atomic write)
    reprint status
```

## Relationships

- Setup Session produces LLM Profile (optional)
- Effective Configuration reads env and/or LLM Profile
- Readiness Report projects Effective Configuration
- Verification Result updates `verified_at` on LLM Profile when ok
