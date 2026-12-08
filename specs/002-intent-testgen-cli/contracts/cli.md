# Contract: `askt` CLI (extract / generate / doctor)

Extends bootstrap CLI (`--help`, `--version`). New verbs below.

## Top-level

| Invocation | Behavior |
|------------|----------|
| `askt --help` | Lists `doctor`, `extract`, `generate` (and existing help/version) |
| `askt doctor` | Print LLM + mode readiness; exit 0 even if LLM missing (report status); exit ≠ 0 only on unexpected errors |
| `askt extract <skill>` | Extract intents/behaviors → terminal summary + `<skill>/.askt/extract.json` |
| `askt generate <skill>` | Generate candidates (auto-extract if needed) → summary + `<skill>/.askt/generate.json` |

## Shared flags (extract & generate)

| Flag | Meaning |
|------|---------|
| `--llm` | Select LLM-backed engine; require LLM config; privacy warning unless suppressed |
| `--extractor NAME` / `--generator NAME` | Select named engine (default `deterministic`) |
| `--list-engines` | Print engines for that verb and exit 0 |
| `-o` / `--output DIR` | Override artifact root (default `<skill>/.askt`) |
| `--refresh` | (**generate**) Force re-extract before generate |

Quiet / JSON-only machine modes are **deferred** for v1; human summary on stdout is the default (artifacts still written under `.askt/`).

## Streams & exits

- Success summaries → **stdout**
- Errors + privacy warning → **stderr** (warning non-fatal)
- Invalid skill / unknown engine / `--llm` without config → exit **≠ 0**
- Deterministic success without LLM → exit **0**

## Privacy

On `--llm`: print non-blocking warning that skill-derived content may be sent to `base_url`. Suppress with documented env (e.g. `ASKT_LLM_PRIVACY_ACK=1`). Opt-out does not enable LLM without `--llm`.
