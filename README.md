# askt

`askt` is a CLI testing framework for skills / agent evaluation workflows.

Extract intents from any Agent Skills–style package, generate dual-class test candidates (script-checkable declarative specs + live-agent cases), and verify OpenAI-compatible LLM readiness—deterministic by default, LLM only with `--llm`.

## Requirements

- CPython **3.10**, **3.11**, **3.12**, or **3.13**

## Install (development)

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Setup path

1. Install `askt`
2. `askt doctor` — confirm deterministic mode; see missing LLM env vars if any
3. `askt extract path/to/skill` — deterministic intents under `<skill>/.askt/`
4. Optional LLM: set OpenAI-compatible env, then `askt extract path/to/skill --llm`
5. `askt generate path/to/skill` — dual-class candidates (auto-extract if needed)

### LLM configuration (OpenAI-compatible)

```bash
export ASKT_LLM_BASE_URL="https://api.openai.com/v1"   # or NVIDIA Build / other compatible base
export ASKT_LLM_API_KEY="..."
export ASKT_LLM_MODEL="gpt-4o-mini"
# Optional: suppress privacy warning
export ASKT_LLM_PRIVACY_ACK=1
```

NVIDIA Build–style OpenAI-compatible APIs use the same three settings (base URL + key + model)—no separate vendor SDK required.

### Artifacts & gitignore

Default artifacts live under `<skill>/.askt/` (`extract.json`, `generate.json`). **Recommend gitignoring `.askt/`** unless your team intentionally commits golden fixtures. Override with `-o` / `--output`.

Skill size guard: scanned `SKILL.md` + `scripts/**/*.py` must stay under **~2MB** or the CLI fails with a clear “too large” error.

## CLI

```bash
askt --help
askt --version
askt doctor
askt extract path/to/skill
askt extract path/to/skill --list-engines
askt generate path/to/skill
askt generate path/to/skill --refresh
askt generate path/to/skill --llm
```

`python -m askt` behaves the same as `askt`.

### Engines

In-tree extract/generate engines register by name (`deterministic` default, `llm` with `--llm` or `--extractor`/`--generator`). To add an engine: implement the extract/generate callable, then `register(...)` in `askt.extract.registry` / `askt.generate.registry` (see `contracts/engines.md`).

## Tests

```bash
pytest
```

## Continuous integration

GitHub Actions workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs `pytest` on Python **3.10–3.13**.

## Release (CD)

Workflow: [`.github/workflows/release.yml`](.github/workflows/release.yml)

1. Push version tag matching `pyproject.toml` (e.g. `v0.1.0`)
2. TestPyPI publish + verify
3. Maintainer approve `pypi` environment → production PyPI
4. GitHub Release after production publish

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
