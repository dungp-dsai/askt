# Research: Interactive LLM Setup & Doctor

## 1. Interactive UX pattern (Hermes / OpenClaw)

**Decision**: Center setup on `askt doctor` (not a new `askt model` verb). When TTY and LLM missing → ask “Configure now?” (default yes) → wizard. When already configured → status only; `--setup` for reconfigure. Non-TTY / `--non-interactive` → report + copy-paste env guidance, never prompt.

**Rationale**: Spec clarifications; matches Hermes terminal wizard + OpenClaw TTY gate; keeps askt verb set small (constitution II).

**Alternatives considered**: Separate `askt setup` / `askt model` — deferred. Always prompt reconfigure — rejected (clarification A).

## 2. Config persistence location

**Decision**: Store JSON at `$ASKT_CONFIG_HOME/llm.json` if set, else XDG-style `~/.config/askt/llm.json` on Unix (create `askt` dir as needed). File mode `0o600` after write. Never write API keys into `<skill>/.askt/`.

**Rationale**: Clarification to persist key; portable override via `ASKT_CONFIG_HOME` for tests and unusual homes.

**Alternatives considered**: Env-only (status quo) — rejected by spec. macOS Keychain — deferred complexity. Project-local `.askt/llm.json` — rejected (secret in repo risk).

## 3. Resolution precedence

**Decision**: Effective config = merge where **environment wins field-wise or as a whole profile**: if any of the three `ASKT_LLM_*` (or aliases) are set, treat env as authoritative for those fields; simplest v1: if **all required fields** satisfied from env → use env profile (source=`environment`); else if file complete (respecting local empty-key rule) → use file (source=`user-config`); else not ready. Document that partial env + file merge is **not** supported in v1 (avoids surprising hybrid bugs)—either full env profile or full file profile.

**Rationale**: Spec says env overrides saved settings; full-profile override is clearer for doctor “effective source” line.

**Alternatives considered**: Field-level merge — more flexible but harder to explain. Env always disables file even if incomplete — worse UX.

## 4. Verification

**Decision**: After credentials collected, ask “Verify connectivity?” default **yes**. On success mark `verified_at` ISO timestamp. On skip/fail-with-save-unverified: persist with `verified_at: null` and status **configured (unverified)**. Verification = small `chat_completion` (or GET `/models` if preferred) with short timeout via existing client; inject fake for tests. `--llm` accepts both states.

**Rationale**: Clarification B; OpenClaw-like verify-with-escape-hatch.

**Alternatives considered**: Required verify — rejected. No verify — rejected.

## 5. Local empty API key

**Decision**: Parse base URL host; if host in `{localhost, 127.0.0.1, ::1}` allow empty `api_key` (store as `""`). Remote hosts require non-empty key. Client sends `Authorization: Bearer ` only when key non-empty (or omit header when empty)—document behavior for local servers.

**Rationale**: Clarification B on empty key.

**Alternatives considered**: Always require key — blocks local. Always optional — unsafe for remote typos.

## 6. Interactive IO & testing

**Decision**: Implement wizard with injectable `input`/`getpass`/streams protocol; detect TTY via `stdin.isatty() and stdout.isatty()`. Tests drive wizard with fake IO; CLI subprocess tests cover `--non-interactive` and missing TTY. Do not require real pty in CI for MVP.

**Rationale**: Reliable CI; constitution test-every-feature.

**Alternatives considered**: Only pty tests — fragile on Windows/CI.

## 7. Flag surface

**Decision**:
- `askt doctor` — status; wizard if TTY + not configured
- `askt doctor --setup` — force wizard (reconfigure)
- `askt doctor --non-interactive` — never prompt (also implied when not a TTY)
- Optional: `askt doctor --no-verify` skip verify prompt during setup (default still ask unless this flag)

**Rationale**: Spec FR-001/005/008; keep help small.

**Alternatives considered**: `--reconfigure` alias — may add as synonym of `--setup` in help.

## 8. Ready vs verified wording

**Decision**: Doctor lines:
- `LLM-assisted mode (--llm): configured (verified)` 
- `LLM-assisted mode (--llm): configured (unverified)`
- `LLM-assisted mode (--llm): NOT ready`
Plus `source: environment | user-config` and masked key.

**Rationale**: SC-005 / FR-009 distinction.

**Alternatives considered**: Single “ready” word — too ambiguous after clarification B.
