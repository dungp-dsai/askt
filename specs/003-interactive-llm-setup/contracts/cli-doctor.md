# Contract: `askt doctor` (interactive LLM setup)

Extends feature 002 doctor. Shared streams: success/status → **stdout**; errors → **stderr**.

## Invocations

| Invocation | Behavior |
|------------|----------|
| `askt doctor` | Print readiness. If TTY and LLM **not** configured → prompt Configure now? **[Y/n]** then wizard. If already configured → status only (no reconfigure prompt). |
| `askt doctor --setup` | Force interactive wizard (reconfigure) when TTY; show current non-secret defaults; Enter keeps existing API key. |
| `askt doctor --non-interactive` | Never prompt; print readiness + env setup hints if missing; exit 0. |
| `askt doctor --no-verify` | During wizard, skip verify prompt (save as unverified). |
| Non-TTY without flag | Same as `--non-interactive` (auto). |

`--setup` + non-TTY → error on stderr, non-zero (cannot run wizard).

## Wizard prompts (order)

1. Base URL (http/https)
2. API key (`getpass`; empty allowed only for local hosts)
3. Model id
4. Privacy reminder (before any network)
5. Verify connectivity? **[Y/n]** (unless `--no-verify`)

Cancel / decline Configure → exit 0, no file change.

## Status lines (minimum)

```text
askt doctor — LLM / mode readiness

Deterministic extract/generate: available (no network required)
LLM-assisted mode (--llm): NOT ready | configured (unverified) | configured (verified)
  source: environment | user-config   # when configured
  base_url: ...
  model: ...
  api_key: ****abcd | (empty)
  config: <path>                      # when source=user-config
```

When NOT ready (non-interactive), also print:

```text
  Set ASKT_LLM_BASE_URL, ASKT_LLM_API_KEY, ASKT_LLM_MODEL
  Or run: askt doctor   # interactive setup on a TTY
```

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Doctor completed (including decline/cancel of optional setup; including LLM not ready) |
| ≠0 | Unexpected error, `--setup` without TTY, or unrecoverable config write failure |

## `--llm` consumers

`askt extract --llm` / `askt generate --llm` MUST use the same effective config resolver (env profile else user file). Unverified profiles are accepted.
