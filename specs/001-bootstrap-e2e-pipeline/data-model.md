# Data Model: Bootstrap End-to-End Delivery Pipeline

Conceptual entities for the bootstrap CLI and release pipeline (no application database).

## Entities

### Package Version

| Field | Description | Validation |
|-------|-------------|------------|
| `name` | Distribution/import product name | MUST be `askt` |
| `version` | Semantic version string (PEP 440) | MUST match git tag without leading `v`; MUST be identical on TestPyPI, PyPI, and GitHub Release |
| `requires_python` | Supported interpreter range | MUST include 3.10–3.13 |

**Relationships**: Identified by one **Version Git Tag**; produces one **Release Publication** per target index.

### CLI Invocation

| Field | Description | Validation |
|-------|-------------|------------|
| `argv` | Arguments passed to `askt` | — |
| `stdout` | Success / primary text stream | Help and version text go here |
| `stderr` | Error stream | Unknown-arg and failure messages go here |
| `exit_code` | Process status | `0` on help/version/bare invoke; non-zero on errors |

**Relationships**: Produced when users or tests run the console script; asserted by **Automated Test Run**.

### Automated Test Run

| Field | Description | Validation |
|-------|-------------|------------|
| `command` | Documented local/CI test command | MUST be runnable as a single command (e.g. `pytest`) |
| `python_version` | Interpreter under test | One of 3.10–3.13 in CI |
| `result` | pass / fail | Fail if any test fails, including CLI entry-point tests |

**Relationships**: Executed locally or as part of a **CI Run**.

### CI Run

| Field | Description | Validation |
|-------|-------------|------------|
| `trigger` | `pull_request` or push to default branch | MUST NOT publish packages |
| `matrix_results` | Per-Python outcomes | Overall green only if all 3.10–3.13 jobs pass |
| `status` | success / failure | Visible on the change |

### Version Git Tag

| Field | Description | Validation |
|-------|-------------|------------|
| `name` | e.g. `v0.1.0` | MUST match `v` + PEP 440 version |
| `commit` | Tagged revision | Package metadata at commit MUST equal tag version |

**Relationships**: Triggers CD **Release Pipeline Run** for TestPyPI path.

### Release Publication

| Field | Description | Validation |
|-------|-------------|------------|
| `index` | `testpypi` or `pypi` | — |
| `artifacts` | sdist + wheel built once | Same bytes promoted across indexes |
| `version` | Package Version.version | Immutable once published to an index |

**Relationships**: TestPyPI publication feeds **TestPyPI Gate**; production publication follows **Production Promote**.

### TestPyPI Gate

| Field | Description | Validation |
|-------|-------------|------------|
| `publish_status` | success / failure | Failure blocks promote eligibility |
| `verify_status` | success / failure | Install + `askt --version`/`--help` MUST succeed |
| `version` | Gated version | — |

**States**: `pending` → `published` → `verified` | `failed`.

### Production Promote

| Field | Description | Validation |
|-------|-------------|------------|
| `actor_role` | Approver role | MUST be maintainer/admin (or equivalent named releaser) |
| `version` | Version being promoted | MUST already be `verified` on TestPyPI Gate |
| `decision` | approved / rejected / absent | Absent or rejected ⇒ no production publish |

**States**: `awaiting` → `approved` | `rejected` | `expired`.

### Production PyPI Publication

| Field | Description | Validation |
|-------|-------------|------------|
| `status` | success / failure | Success required before GitHub Release |
| `version` | Same as TestPyPI | MUST NOT run without approved promote |

### GitHub Release

| Field | Description | Validation |
|-------|-------------|------------|
| `tag` | Version Git Tag name | — |
| `version` | Same semantic version | — |
| `visibility` | public release | MUST be created only after production PyPI success |
| `assets` | Optional dist artifacts | Prefer attaching the same sdist/wheel |

**States**: `absent` → `created` (never public before production success).

## State transitions (release)

```text
tag pushed
  → build (+ test)
  → TestPyPI publish
  → TestPyPI verify
       ├─ fail → terminal failed (no promote, no PyPI, no GitHub Release)
       └─ success → await Production Promote
            ├─ no/deny → remains TestPyPI-only
            └─ approve → PyPI publish
                 ├─ fail → partial failed (retryable without re-TestPyPI upload if identical)
                 └─ success → create GitHub Release → complete
```
