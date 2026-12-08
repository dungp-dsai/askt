# Quickstart Validation: Interactive LLM Setup & Doctor

Validates [spec.md](./spec.md). See [contracts/cli-doctor.md](./contracts/cli-doctor.md), [llm-config-file.md](./contracts/llm-config-file.md), [data-model.md](./data-model.md).

## Prerequisites

```bash
pip install -e ".[dev]"
export ASKT_CONFIG_HOME="$(mktemp -d)"   # isolate user config for manual runs
# Ensure ASKT_LLM_* unset for clean tests
unset ASKT_LLM_BASE_URL ASKT_LLM_API_KEY ASKT_LLM_MODEL
unset OPENAI_API_KEY OPENAI_BASE_URL OPENAI_API_BASE OPENAI_MODEL
```

## 1. Non-interactive (CI-safe)

```bash
askt doctor --non-interactive
```

**Expect**: Exit 0; NOT ready; prints env var names + hint to run interactive doctor; no hang.

```bash
askt doctor --setup --non-interactive
```

**Expect**: Non-zero (wizard requires TTY).

## 2. Interactive first-time setup (manual TTY)

```bash
askt doctor
# Configure LLM now? → Enter (yes)
# base URL, key, model
# Verify? → n  (or y with a real endpoint)
```

**Expect**: Status becomes `configured (unverified)` or `configured (verified)`; `source: user-config`; file at `$ASKT_CONFIG_HOME/llm.json` mode 600; key masked on screen.

## 3. Status-only when configured

```bash
askt doctor
```

**Expect**: Shows configured status; **no** “Configure now?” / reconfigure prompt.

## 4. Reconfigure via --setup

```bash
askt doctor --setup
# Keep key with Enter; change model
```

**Expect**: Wizard runs; updated model in file and status.

## 5. Env overrides file

```bash
export ASKT_LLM_BASE_URL="https://example.invalid/v1"
export ASKT_LLM_API_KEY="env-key"
export ASKT_LLM_MODEL="env-model"
askt doctor --non-interactive
```

**Expect**: `source: environment`; model `env-model` (file ignored for effective profile).

## 6. --llm uses saved config

```bash
unset ASKT_LLM_BASE_URL ASKT_LLM_API_KEY ASKT_LLM_MODEL
# With valid saved config + network or mocked path in automated tests:
askt extract tests/fixtures/skills/text-summarizer --llm
```

**Expect**: Resolves user-config without re-prompt; privacy warning unless ack; fails closed if endpoint bad (feature 002 behavior).

## 7. Local empty key

```bash
askt doctor --setup
# base_url http://127.0.0.1:11434/v1
# api_key empty
# model local-model
# verify n
```

**Expect**: Accepted; status configured; `api_key: (empty)`.

Remote URL + empty key **Expect**: Rejected with field error.

## Automated suite

```bash
pytest tests/test_cli_doctor.py tests/test_llm_store.py tests/test_llm_wizard.py tests/test_llm_config_resolve.py tests/test_llm_verify.py -q
```
