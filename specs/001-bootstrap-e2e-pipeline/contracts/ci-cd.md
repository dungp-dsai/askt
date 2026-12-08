# Contract: CI / CD pipelines

## CI (`ci.yml`)

| Aspect | Contract |
|--------|----------|
| Triggers | `pull_request`; `push` to default branch |
| Matrix | CPython 3.10, 3.11, 3.12, 3.13 |
| Work | Install package + run full pytest suite (includes real `askt` entry-point tests) |
| Outcome | Job/check fails if any matrix cell fails |
| Side effects | MUST NOT publish to TestPyPI or PyPI; MUST NOT create GitHub Releases |

## CD (`release.yml`)

| Aspect | Contract |
|--------|----------|
| Trigger | Push of version git tag matching `v*` (e.g. `v0.1.0`) |
| Version rule | Tag without `v` MUST equal `project.version` at tagged commit; else fail before publish |
| Build | Produce sdist + wheel once; reuse identical artifacts for both indexes |
| Stage 1 | Publish artifacts to **test.pypi.org** |
| Stage 2 | Verify: clean env install `askt==V` from TestPyPI; `askt --version` and `askt --help` succeed |
| Stage 3 | **Production Promote**: GitHub Environment `pypi` with required reviewers (maintainers/admins only). Job MUST NOT start publish until approved |
| Stage 4 | On approve: publish **same** artifacts to **pypi.org** |
| Stage 5 | Only after PyPI success: create **public GitHub Release** for the tag (same version; attach dists preferred) |
| Failure | Any TestPyPI publish/verify failure → no promote publish, no GitHub Release. Missing/denied promote → no PyPI, no GitHub Release. PyPI failure → no GitHub Release; production retry allowed without forcing duplicate TestPyPI upload when version already present identically |
| Non-triggers | Branch pushes and PRs MUST NOT run publish stages |

## Environments & auth

| Name | Purpose |
|------|---------|
| `testpypi` (optional env) | TestPyPI Trusted Publisher binding; no required reviewers |
| `pypi` | Production Trusted Publisher binding; **required reviewers** = maintainers/admins (promote gate) |

Preferred auth: OpenID Connect Trusted Publishing to TestPyPI and PyPI. Missing credentials → fail with clear error; never skip TestPyPI to reach production.
