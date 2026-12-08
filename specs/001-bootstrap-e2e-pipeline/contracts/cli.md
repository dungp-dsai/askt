# Contract: `askt` CLI (bootstrap)

Public console entry point after package install. Package name and script: **`askt`**.

## Invocation

| Form | Behavior |
|------|----------|
| `askt` | Print help to stdout; exit `0` |
| `askt --help` / `askt -h` | Print help to stdout; exit `0` |
| `askt --version` / `askt -V` | Print version to stdout; exit `0` |
| `python -m askt` (+ same flags) | Same behavior as `askt` |
| Unknown option/command | Error message on stderr; exit non-zero |

## Version output

- MUST include the installed distribution version string (PEP 440), matching package metadata.
- Typical form: `askt X.Y.Z` or `X.Y.Z` — stable enough for tests to assert the version substring equals metadata version.

## Streams

- Success primary output → **stdout**
- Errors → **stderr**
- Successful help/version/bare invoke → exit **0**
- Invalid usage → exit **≠ 0**

## Out of scope (bootstrap)

- `askt test` / discovery / reporting
- Machine-readable report formats
- Plugin or config file loading
