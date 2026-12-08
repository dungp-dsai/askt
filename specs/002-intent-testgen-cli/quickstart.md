# Quickstart Validation: Intent Extraction & Test Generation CLI

Validates [spec.md](./spec.md). See [contracts/cli.md](./contracts/cli.md), [artifacts.md](./contracts/artifacts.md), [engines.md](./contracts/engines.md).

## Prerequisites

- Editable install: `pip install -e ".[dev]"`
- Two fixture skills under `tests/fixtures/skills/` (script-oriented + docs/agent-oriented)

## 1. Help & doctor

```bash
askt --help          # shows doctor, extract, generate
askt doctor          # LLM missing OK; deterministic ready
```

**Expect**: Clear status lines for base URL / key / model; exit 0.

## 2. Deterministic extract (skill A)

```bash
askt extract tests/fixtures/skills/youtube-watcher
ls tests/fixtures/skills/youtube-watcher/.askt/extract.json
```

**Expect**: Intents + undeclared section on stdout; artifact with `engine.name=deterministic`.

## 3. Generate without prior extract (skill B)

```bash
rm -rf tests/fixtures/skills/text-summarizer/.askt
askt generate tests/fixtures/skills/text-summarizer
```

**Expect**: Auto-extract then generate; both class counts printed; `generate.json` with linked candidates.

## 4. Reuse vs refresh

```bash
askt generate tests/fixtures/skills/youtube-watcher          # reuses extract
askt generate tests/fixtures/skills/youtube-watcher --refresh
```

**Expect**: Without refresh, extract engine not re-invoked (or logged as reuse); with refresh, extract runs again.

## 5. Engines list & selection

```bash
askt extract --list-engines
askt generate --list-engines
askt extract tests/fixtures/skills/youtube-watcher --extractor deterministic
```

**Expect**: Defaults labeled; unknown name fails non-zero.

## 6. LLM path (optional)

```bash
export ASKT_LLM_BASE_URL=...
export ASKT_LLM_API_KEY=...
export ASKT_LLM_MODEL=...
askt doctor
askt extract tests/fixtures/skills/youtube-watcher --llm
```

**Expect**: Privacy warning on stderr unless `ASKT_LLM_PRIVACY_ACK=1`; artifact `mode=llm` / engine `llm`. Missing config + `--llm` → non-zero + guidance.

## 7. Negatives

```bash
askt extract /tmp/not-a-skill     # fail
askt extract ... --extractor nope # fail with known engines listed
```
