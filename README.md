# askt

**askt** is a pytest-inspired CLI for **agent skills**: discover what a skill promises, find undocumented behavior, and generate reviewable test candidates—without requiring an LLM.

```bash
pip install askt          # when published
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

1. **`extract`** — Read `SKILL.md` (+ optional `scripts/**/*.py`) and produce declared intents, observed behaviors, and undeclared behaviors (code without matching docs).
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
askt --version
```

`python -m askt` is equivalent to the `askt` console script.

### From PyPI

```bash
pip install askt
```

(Use a version that includes extract/generate once published from this branch/release.)

---

## 5-minute quickstart

Repo fixtures are under `tests/fixtures/skills/`. Prefer copying them (or using `/tmp`) so local `.askt/` runs do not confuse tests.

```bash
# 1. Readiness (always works offline for deterministic mode)
askt doctor

# 2. Extract intents from a script-oriented skill
askt extract tests/fixtures/skills/youtube-watcher

# 3. Generate candidates (auto-extracts if .askt/extract.json is missing)
askt generate tests/fixtures/skills/text-summarizer

# 4. Inspect artifacts
ls tests/fixtures/skills/youtube-watcher/.askt/
# extract.json   generate.json (after generate)
```

**Recommended flow**

1. `askt doctor`
2. `askt extract path/to/skill`
3. Review stdout + `extract.json`
4. `askt generate path/to/skill`
5. Review `generate.json` candidates
6. *(Optional)* `askt doctor` (interactive LLM setup) → `askt extract … --llm` / `askt generate … --llm`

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

Status shows `configured (verified)` vs `configured (unverified)` vs `NOT ready`, plus `source: environment | user-config`.

---

### `askt extract`

Extract intents and behaviors from a skill directory. Writes `<skill>/.askt/extract.json` unless `-o` overrides the artifact root.

```bash
askt extract [-h] [-o DIR] [--llm] [--extractor NAME] [--list-engines] [skill]
```

| Argument / flag | Meaning |
|-----------------|--------|
| `skill` | Path to the skill directory (**required** unless `--list-engines`) |
| `-o`, `--output DIR` | Artifact root (default: `<skill>/.askt`) |
| `--llm` | Use the `llm` extract engine (requires LLM env; see below) |
| `--extractor NAME` | Select engine by name (default: `deterministic`). Do not combine with `--llm` |
| `--list-engines` | Print extract engines and exit `0` |

**Examples**

```bash
askt extract ./my-skill
askt extract ./my-skill -o /tmp/askt-out
askt extract --list-engines
askt extract ./my-skill --extractor deterministic
askt extract ./my-skill --llm          # needs ASKT_LLM_* env
```

**What you get**

- Human summary on **stdout** (intent list, behavior counts, undeclared count, artifact path)
- Machine-readable **`extract.json`** with `schema_version`, `engine`, `mode`, `intents`, `behaviors`, `undeclared`

---

### `askt generate`

Generate **script-checkable** and **live-agent** candidates for a skill path.  
Does **not** accept a standalone extract file path—always pass a **skill directory**. Extract is loaded from (or written to) `<skill>/.askt/` (or `-o`).

```bash
askt generate [-h] [-o DIR] [--llm] [--generator NAME] [--extractor NAME]
              [--refresh] [--list-engines] [skill]
```

| Argument / flag | Meaning |
|-----------------|--------|
| `skill` | Path to the skill directory (**required** unless `--list-engines`) |
| `-o`, `--output DIR` | Artifact root (default: `<skill>/.askt`) |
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
| `--refresh` | Re-extract, then generate |

**Examples**

```bash
askt generate ./my-skill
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

LLM is **opt-in** (`--llm`). **Preferred setup:** run `askt doctor` on a TTY and follow prompts. Settings persist under `~/.config/askt/llm.json` (or `$ASKT_CONFIG_HOME/llm.json`), mode `0600`. Empty API key is allowed only for `localhost` / `127.0.0.1` / `::1`.

**Precedence:** if all of `ASKT_LLM_BASE_URL`, `ASKT_LLM_API_KEY`, and `ASKT_LLM_MODEL` are set in the environment, that **full env profile** wins over the saved file (CI-friendly).

### Environment variables (CI / automation)

| Variable | Purpose |
|----------|---------|
| `ASKT_LLM_BASE_URL` | OpenAI-compatible API base |
| `ASKT_LLM_API_KEY` | API key (may be empty for local hosts) |
| `ASKT_LLM_MODEL` | Model id |
| `ASKT_LLM_PRIVACY_ACK` | Set to `1` to suppress the `--llm` privacy warning |
| `ASKT_CONFIG_HOME` | Override directory for `llm.json` |

Aliases: `OPENAI_API_KEY`, `OPENAI_BASE_URL` / `OPENAI_API_BASE`, `OPENAI_MODEL`.

```bash
askt doctor                  # interactive: Configure now? → save profile
askt extract ./my-skill --llm

# Or CI:
export ASKT_LLM_BASE_URL="https://api.openai.com/v1"
export ASKT_LLM_API_KEY="sk-..."
export ASKT_LLM_MODEL="gpt-4o-mini"
askt doctor --non-interactive
```

NVIDIA Build–style endpoints use the same three settings—no vendor SDK.

### Privacy

Each `--llm` run prints a **non-blocking** warning on stderr that skill-derived content may be sent to the configured endpoint. Suppress with `ASKT_LLM_PRIVACY_ACK=1`. Suppressing the warning does **not** enable LLM without `--llm`.

If `--llm` is set but config is missing or the remote call fails, askt **fails closed** (non-zero exit, guidance on stderr)—it does not silently fall back to deterministic results for that run.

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
pytest
```

Tests invoke the real `askt` entry point and copy fixtures **without** any existing `.askt/` dirs (so manual CLI runs against fixtures do not break the suite).

Feature design docs (spec, plan, tasks, contracts): [`specs/002-intent-testgen-cli/`](specs/002-intent-testgen-cli/).

---

## CI & release

- **CI:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — `pytest` on CPython 3.10–3.13  
- **CD:** [`.github/workflows/release.yml`](.github/workflows/release.yml) — version tag → TestPyPI → verify → maintainer promote → PyPI → GitHub Release  

Changelog: [CHANGELOG.md](CHANGELOG.md).

---

## Roadmap

Planned after extract/generate:

- Execute script-checkable candidates (`askt test` or equivalent)
- Live-agent evaluation runners
- Optional emission of pytest stubs
- Richer reporting / fuzz / mutation (research lineage)

---

## License

[MIT](LICENSE)
