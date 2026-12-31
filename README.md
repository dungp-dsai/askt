# askt

**askt** is a pytest-inspired CLI for **agent skills**: discover what a skill promises, find undocumented behavior, and generate reviewable test candidates—without requiring an LLM.

```bash
pip install askt          # when published
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
askt doctor
askt extract ./my-skill
askt generate ./my-skill
```

| Goal | Command |
|------|---------|
| Check environment / LLM readiness | `askt doctor` |
| Extract intents & behaviors | `askt extract <skill>` |
| Propose script + live-agent test cases | `askt generate <skill>` |

Deterministic by default. LLM enrichment only with explicit `--llm`.

---

## Table of contents

- [What askt does](#what-askt-does)
- [Requirements](#requirements)
- [Install](#install)
- [5-minute quickstart](#5-minute-quickstart)
- [Skill package layout](#skill-package-layout)
- [Command reference](#command-reference)
- [Artifacts](#artifacts)
- [LLM configuration](#llm-configuration)
- [Engines](#engines)
- [Exit codes & I/O](#exit-codes--io)
- [Development](#development)
- [CI & release](#ci--release)
- [Roadmap](#roadmap)
- [License](#license)

---

## What askt does

**Today (v0.1+):**

1. **`extract`** — Read text across the skill bundle and analyze Python scripts and produce declared intents, observed behaviors, and undeclared behaviors (code without matching docs).
2. **`generate`** — From those intents, emit **dual-class candidates**:
   - **script-checkable** — declarative check specs (`inputs` / `expectations` / `assertions`) for a future harness
   - **live-agent** — prompts + expected outcomes for agent evaluation
3. **`doctor`** — Report readiness; on a TTY, interactively set up OpenAI-compatible LLM settings when missing (Hermes/OpenClaw-style).

**Not in scope yet:** running those candidates as pytest, live agent scoring, fuzz/mutation. Generate writes JSON under `.askt/` for **review**—not executable `test_*.py` files by default.

---

## Requirements

- **Python** 3.10, 3.11, 3.12, or 3.13
- A skill folder with `SKILL.md` at the root (see [Skill package layout](#skill-package-layout))

---

## Install

### From source (development)

```bash
git clone https://github.com/dungp-dsai/askt.git
cd askt
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
askt --version
```

`python -m askt` is equivalent to the `askt` console script.

### From PyPI

```bash
pip install askt
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

(Use a version that includes extract/generate once published from this branch/release.)

---

## 5-minute quickstart

Repo fixtures are under `tests/fixtures/skills/`. Prefer copying them (or using `/tmp`) so local `.askt/` runs do not confuse tests.

```bash
# 1. Readiness (check English model availability; LLM setup is interactive on a TTY)
askt doctor
# If LLM is NOT ready → answer “Configure LLM now?” [Y/n], enter base URL / key / model
# If already configured → status only (use `askt doctor --setup` to change it)

# 2. Extract intents (deterministic; no LLM required)
askt extract tests/fixtures/skills/youtube-watcher

# 3. Generate candidates (auto-extracts if .askt/extract.json is missing)
askt generate tests/fixtures/skills/text-summarizer

# 4. Inspect artifacts (prefer a copy under /tmp so fixtures stay clean)
ls tests/fixtures/skills/youtube-watcher/.askt/
```

**Recommended flow**

1. `askt doctor` — confirm deterministic OK; optionally configure LLM
2. `askt extract path/to/skill` — review intents / undeclared behaviors
3. `askt generate path/to/skill` — review dual-class candidates in `.askt/generate.json`
4. *(Optional)* `askt extract … --llm` / `askt generate … --llm` after doctor setup (or CI env vars)

---

## Skill package layout

askt expects an **Agent Skills–style** directory:

```text
my-skill/
├── SKILL.md          # required
└── scripts/          # optional
    └── *.py          # scanned for behaviors (AST)
```

- Missing `SKILL.md` → non-zero exit and an error on stderr.
- Scanned content (`SKILL.md` + Python under `scripts/`) must stay under **~2MB**, or askt fails with a clear “too large” message.

---

## Command reference

### Global

| Invocation | Description |
|------------|-------------|
| `askt` / `askt -h` / `askt --help` | Show top-level help (lists `doctor`, `extract`, `generate`) |
| `askt -V` / `askt --version` | Print version and exit |

```bash
askt --help
askt --version
```

---

### `askt doctor`

Report deterministic vs LLM-assisted readiness. On an **interactive TTY**, if LLM is not configured, offers **Configure LLM now? [Y/n]** and walks through base URL, API key, and model (optional verify). When already configured, prints status only—use `--setup` to reconfigure.

```bash
askt doctor
askt doctor --non-interactive    # CI: never prompt
askt doctor --setup              # reconfigure (TTY required)
askt doctor --setup --no-verify  # save without connectivity check
askt doctor -h
```

| Flag | Meaning |
|------|---------|
| `--setup` | Force interactive setup / reconfigure |
| `--non-interactive` | Never prompt (also auto when not a TTY) |
| `--no-verify` | Skip verify prompt during setup |

**Status values**

| Status | Meaning |
|--------|---------|
| `NOT ready` | No usable env profile or saved `llm.json` |
| `configured (unverified)` | Saved/env credentials present; verify skipped or failed |
| `configured (verified)` | Connectivity check succeeded during setup |

Also prints `source: environment | user-config`, masked `api_key`, and (for user-config) the `config:` file path (e.g. `~/.config/askt/llm.json`).

**Example (already configured via doctor):**

```text
askt doctor — LLM / mode readiness

Deterministic extraction: English parser installed. Local NLI may download model files on first use.
LLM-assisted mode (--llm): configured (unverified)
  source: user-config
  base_url: https://api.example.com/v1
  model: gpt-4o-mini
  api_key: ****mini
  config: /Users/you/.config/askt/llm.json
  privacy warning: will show on --llm (set ASKT_LLM_PRIVACY_ACK=1 to suppress)
```

---

### `askt extract`

The [three-stage pipeline](docs/intent-pipeline.md) collects text, segments propositions and classifies them with a pretrained model. Install the English spaCy parser above. No labeled data or training step is required.

```bash
askt extract ./skill                                    # first use downloads Xenova/bart-large-mnli
askt extract ./skill --model Xenova/bart-large-mnli       # cached Hugging Face NLI model
askt extract ./skill --model /path/to/local-nli           # local weights
askt extract ./skill --llm --model my-chat-model          # configured OpenAI-compatible endpoint
askt generate ./skill                                    # reuse full extraction
```

- `--intents-only` writes `intents.json` and skips behavior analysis.
- `--behaviors-only` writes `behaviors.json` without loading the NLP model.
- Full runs include the replayable `intent_pipeline` in `extract.json`. These reports can contain sensitive source strings. Keep them private. With `--llm`, each textual unit (including script strings) is sent to the configured provider.
- Generation reuses full reports, rebuilding legacy caches. Partial runs never replace the full cache. After editing a skill, run full extraction again or use `generate --refresh` with the desired model.


Extract intents and behaviors from a skill directory. Writes `<skill>/.askt/extract.json` unless `-o` overrides the artifact root.

```bash
askt extract [-h] [--intents-only | --behaviors-only] [--model MODEL] [--exclude PATTERN] [-o DIR] [--llm] [--extractor NAME] [--list-engines] [skill]
```

| Argument / flag | Meaning |
|-----------------|--------|
| `skill` | Path to the skill directory (**required** unless `--list-engines`) |
| `-o`, `--output DIR` | Artifact root (default: `<skill>/.askt`) |
| `--exclude PATTERN` | Exclude a file, directory, or glob pattern from extraction (repeatable, e.g. `--exclude skill-card.md --exclude 'references/*.md'`) |
| `--llm` | Use the `llm` extract engine (requires LLM env; see below) |
| `--extractor NAME` | Select engine by name (default: `deterministic`). Do not combine with `--llm` |
| `--list-engines` | Print extract engines and exit `0` |

**Examples**

```bash
askt extract ./my-skill
askt extract ./my-skill --exclude skill-card.md
askt extract ./my-skill --exclude skill-card.md --exclude "references/*.md"
askt extract ./my-skill --intents-only
askt extract ./my-skill --behaviors-only
askt extract ./my-skill -o /tmp/askt-out
askt extract --list-engines
askt extract ./my-skill --extractor deterministic
askt extract ./my-skill --llm          # needs doctor setup or ASKT_LLM_* env
```

**What you get**

- Human summary on **stdout** (intent list, behavior counts, undeclared count, artifact path)
- Machine-readable **`extract.json`** with `schema_version`, `engine`, `mode`, `intents`, `behaviors`, `undeclared`

---

### `askt generate`

Generate **script-checkable** and **live-agent** candidates for a skill path.  
Does **not** accept a standalone extract file path—always pass a **skill directory**. Extract is loaded from (or written to) `<skill>/.askt/` (or `-o`).

```bash
askt generate [-h] [-o DIR] [--model MODEL] [--exclude PATTERN] [--llm]
              [--generator NAME] [--extractor NAME] [--refresh]
              [--list-engines] [skill]
```

| Argument / flag | Meaning |
|-----------------|--------|
| `skill` | Path to the skill directory (**required** unless `--list-engines`) |
| `-o`, `--output DIR` | Artifact root (default: `<skill>/.askt`) |
| `--exclude PATTERN` | Exclude a file, directory, or glob pattern during extraction (repeatable; forces fresh extraction) |
| `--llm` | Use the `llm` generate engine; when auto-extract/`--refresh` runs, also uses LLM extract unless `--extractor` overrides |
| `--generator NAME` | Select generate engine (default: `deterministic`). Do not combine with `--llm` |
| `--extractor NAME` | Engine used when extract must run (missing artifact or `--refresh`) |
| `--refresh` | Force re-extract before generate (overwrites `extract.json`) |
| `--list-engines` | Print generate engines and exit `0` |

**Extract reuse rules**

| Situation | Behavior |
|-----------|----------|
| No `extract.json` | Auto-run extract, then generate |
| `extract.json` exists | Reuse it (no re-extract) |
| `--refresh` or `--exclude` | Re-extract, then generate |

**Examples**

```bash
askt generate ./my-skill
askt generate ./my-skill --exclude skill-card.md
askt generate ./my-skill --refresh
askt generate ./my-skill --generator deterministic
askt generate --list-engines
askt generate ./my-skill --llm
```

**What you get**

- Summary on **stdout** (counts per class, per-intent classification, artifact path)
- **`generate.json`** with linked candidates (`intent_ids` required), `counts`, `intent_classifications`, `engine`, `source_extract`

Candidates are for **human/CI review**. They are not pytest modules. A future `askt test` (or similar) is expected to execute them.

---

## Artifacts

Default location: **`<skill>/.askt/`**

| File | Produced by | Contents |
|------|-------------|----------|
| `extract.json` | `askt extract` (also auto on generate) | Intents, behaviors, undeclared, engine, mode |
| `generate.json` | `askt generate` | Candidates (both classes when applicable), counts, classifications |

**Gitignore:** recommend ignoring `.askt/` unless you intentionally commit golden fixtures. This repo already ignores `.askt/` / `**/.askt/`.

Override the directory with `-o` / `--output`.

---

## LLM configuration

LLM is **opt-in**: nothing calls a model unless you pass `--llm`.

### Interactive setup (preferred)

```bash
askt doctor                 # first time: Configure LLM now? [Y/n]
askt doctor --setup         # change base URL / key / model later
askt doctor --setup --no-verify
```

Wizard order: base URL → API key (hidden) → model → privacy note → optional verify.  
On success, askt writes `~/.config/askt/llm.json` (permissions `0600`) and later shells can run `--llm` without re-exporting env vars.

| Rule | Detail |
|------|--------|
| Empty API key | Allowed only for `localhost` / `127.0.0.1` / `::1` |
| Verify | Offered by default; skip → `configured (unverified)`; `--llm` still works |
| Reconfigure | Only with `--setup` (plain `askt doctor` stays status-only when already configured) |

### CI / environment variables

If **all three** of these are set, that **full env profile** overrides the saved file:

| Variable | Purpose |
|----------|---------|
| `ASKT_LLM_BASE_URL` | OpenAI-compatible API base |
| `ASKT_LLM_API_KEY` | API key (may be empty for local hosts) |
| `ASKT_LLM_MODEL` | Model id |
| `ASKT_LLM_PRIVACY_ACK` | Set to `1` to suppress the `--llm` privacy warning |
| `ASKT_CONFIG_HOME` | Override directory for `llm.json` (tests / custom homes) |

Aliases: `OPENAI_API_KEY`, `OPENAI_BASE_URL` / `OPENAI_API_BASE`, `OPENAI_MODEL`.

```bash
# Local happy path
askt doctor
askt extract ./my-skill --llm

# CI
export ASKT_LLM_BASE_URL="https://api.openai.com/v1"
export ASKT_LLM_API_KEY="sk-..."
export ASKT_LLM_MODEL="gpt-4o-mini"
askt doctor --non-interactive
```

NVIDIA Build–style (and other) OpenAI-compatible endpoints use the same three settings—no vendor SDK.

### Privacy

Each `--llm` run prints a **non-blocking** warning on stderr that skill-derived content may be sent to the configured endpoint. Suppress with `ASKT_LLM_PRIVACY_ACK=1`. That opt-out does **not** enable LLM without `--llm`.

If `--llm` is set but config is missing or the remote call fails, askt **fails closed** (non-zero exit)—no silent fallback to deterministic results for that run.

---

## Engines

Extract and generate are **pluggable**. Built-in registry (v1):

| Kind | Name | Default | Needs LLM |
|------|------|---------|-----------|
| extract | `deterministic` | yes | no |
| extract | `llm` | no | yes |
| generate | `deterministic` | yes | no |
| generate | `llm` | no | yes |

```bash
askt extract --list-engines
askt generate --list-engines
askt extract ./my-skill --extractor deterministic
askt generate ./my-skill --generator deterministic
```

Unknown engine names → non-zero exit and a list of known engines.

To add an in-tree engine: implement the extract/generate callable and `register(...)` in `askt.extract.registry` / `askt.generate.registry` (see [`specs/002-intent-testgen-cli/contracts/engines.md`](specs/002-intent-testgen-cli/contracts/engines.md)).

---

## Exit codes & I/O

| Stream | Use |
|--------|-----|
| **stdout** | Help, version, doctor report, success summaries |
| **stderr** | Errors; `--llm` privacy warning (non-fatal) |

| Exit code | Typical meaning |
|-----------|-----------------|
| `0` | Success (`doctor` OK even if LLM missing; `--list-engines` OK) |
| `≠ 0` | Invalid skill, unknown engine, `--llm` without config, LLM call failure, etc. |

---

## Development

```bash
pip install -e ".[dev]"
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
pytest
```

Tests invoke the real `askt` entry point and copy fixtures **without** any existing `.askt/` dirs (so manual CLI runs against fixtures do not break the suite).

Feature design docs:

- Extract / generate: [`specs/002-intent-testgen-cli/`](specs/002-intent-testgen-cli/)
- Interactive doctor / LLM setup: [`specs/003-interactive-llm-setup/`](specs/003-interactive-llm-setup/)
- [Automatic intent extraction plan](docs/automatic-intent-extraction.md)
- [Run and replay the experimental three-stage intent pipeline](docs/intent-pipeline.md)

---

## CI & release

- **CI:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — `pytest` on CPython 3.10–3.13  
- **CD:** [`.github/workflows/release.yml`](.github/workflows/release.yml) — version tag → TestPyPI → verify → maintainer promote → PyPI → GitHub Release  

**Versioning:** the git tag is the source of truth. On `vX.Y.Z`, Release CI **rewrites** `pyproject.toml` `version` to match the tag before build/publish (no more “tag out of sync” failures).

Preferred local release:

```bash
./scripts/release.sh 0.1.1
# bumps pyproject.toml, commits, tags v0.1.1, pushes branch + tag
```

Or manually: bump `pyproject.toml`, commit, `git tag v0.1.1 && git push origin v0.1.1` — CI still syncs from the tag if you forget the bump.

Changelog: [CHANGELOG.md](CHANGELOG.md).

---

## Roadmap

Shipped: extract, generate, interactive doctor / LLM setup.

Still planned:

- Execute script-checkable candidates (`askt test` or equivalent)
- Live-agent evaluation runners
- Optional emission of pytest stubs
- Richer reporting / fuzz / mutation (research lineage)

---

## License

[MIT](LICENSE)
