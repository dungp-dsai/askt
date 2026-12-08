# Contract: User LLM config file

## Path

1. If `ASKT_CONFIG_HOME` set → `$ASKT_CONFIG_HOME/llm.json`
2. Else → `$XDG_CONFIG_HOME/askt/llm.json` when `XDG_CONFIG_HOME` set
3. Else → `~/.config/askt/llm.json`

Doctor MUST print the resolved path when `source=user-config`.

## Schema (`llm.json`)

```json
{
  "schema_version": "1.0.0",
  "base_url": "https://api.openai.com/v1",
  "api_key": "...",
  "model": "gpt-4o-mini",
  "verified_at": "2026-12-08T14:00:00+00:00",
  "updated_at": "2026-12-08T14:00:00+00:00"
}
```

| Field | Required | Notes |
|-------|----------|-------|
| `schema_version` | yes | Readers reject unknown major |
| `base_url` | yes | http(s); normalized without trailing slash |
| `api_key` | yes | May be `""` for local hosts only |
| `model` | yes | Non-empty |
| `verified_at` | yes | ISO-8601 string or `null` |
| `updated_at` | yes | ISO-8601 |

## Write semantics

- Create parent directory as needed
- Atomic replace (write temp + rename) preferred
- After write, set permissions to owner read/write only (`0o600`) when platform allows
- Cancelled wizard MUST NOT replace an existing good file with partial data

## Security

- Never commit this file in the askt repo
- Never copy into skill `.askt/` artifacts
- Mask `api_key` in all CLI output
