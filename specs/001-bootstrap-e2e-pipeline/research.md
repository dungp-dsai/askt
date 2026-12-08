# Research: Bootstrap End-to-End Delivery Pipeline

## 1. Packaging layout and build backend

**Decision**: Use `src/askt` layout, `pyproject.toml` with **Hatchling**, `[project.scripts] askt = "askt.cli:main"`, `requires-python = ">=3.10,<3.14"`.

**Rationale**: Constitution prefers modern Python packaging. Src layout forces tests to use the installed distribution (catches packaging mistakes). Hatchling is a common, low-config backend for pure-Python packages. Console script name `askt` matches product identity.

**Alternatives considered**:
- Flat layout (`askt/` at repo root) — simpler paths but pytest can import the tree without installing; rejected for bootstrap credibility.
- setuptools — equally valid; Hatchling chosen for simpler defaults on pure Python.
- Poetry-centric layout — heavier; unnecessary for a stdlib CLI.

## 2. CLI implementation

**Decision**: Implement bootstrap CLI with **stdlib `argparse`**: `--help`, `--version`, bare `askt` → help + exit 0, unknown args → stderr + non-zero. Support `python -m askt` via `__main__.py`.

**Rationale**: Zero runtime dependencies; matches constitutional simplicity for the first surface. Version sourced from package metadata (`importlib.metadata.version("askt")`) so installed version matches published metadata.

**Alternatives considered**:
- Click/Typer — nicer UX later; adds dependency for two flags; deferred.
- Typer + rich — overkill for bootstrap.

## 3. Testing approach

**Decision**: **pytest** as the suite runner; at least one test uses **subprocess** to invoke the `askt` console script (or `python -m askt` after editable install) and assert stdout/stderr/exit codes. Document local command as `pytest` (or `python -m pytest`).

**Rationale**: Constitution requires CLI/integration tests against the real entry point. Subprocess tests match user-visible behavior better than calling `main()` in-process alone (though in-process unit tests of helpers may coexist).

**Alternatives considered**:
- unittest only — workable but pytest is ecosystem default and pytest-parity brand.
- Only in-process `main()` tests — faster but can miss entry-point packaging bugs.

## 4. CI matrix

**Decision**: GitHub Actions workflow on pull_request + push to default branch; strategy matrix **Python 3.10, 3.11, 3.12, 3.13**; install package editable + pytest; fail-fast optional false so all versions report. Require CI status for merge (branch protection documented in quickstart).

**Rationale**: Spec FR-020 / clarifications. GitHub Actions matches constitution stack constraints.

**Alternatives considered**:
- Single Python in CI — faster but violates clarified support matrix.
- tox/nox locally mirrored — useful later; not required for first CI if Actions matrix is clear.

## 5. Release trigger and version identity

**Decision**: CD starts on **push of version tags** matching `v*` (e.g. `v0.1.0`). Strip leading `v` for package/GitHub Release version. Tag version MUST equal `project.version` in the tagged commit’s `pyproject.toml` (validate in release workflow; fail if mismatch).

**Rationale**: Spec clarification — tag push starts TestPyPI path. Single version string across tag, indexes, and GitHub Release (FR-016/FR-019).

**Alternatives considered**:
- Manual `workflow_dispatch` only — more flexible but weaker audit trail; rejected as primary trigger.
- GitHub Release published event — conflicts with “create Release only after PyPI” clarification.

## 6. CD sequence: TestPyPI → verify → promote → PyPI → GitHub Release

**Decision**: Single `release.yml` pipeline:

1. **build** — run tests (or rely on CI already green + re-run tests), build sdist+wheel once, upload artifacts.
2. **publish-testpypi** — upload same artifacts to test.pypi.org (Trusted Publishing / OIDC preferred).
3. **verify-testpypi** — clean venv; install `askt==V` from TestPyPI (with careful index usage so deps resolve safely); run `askt --version` / `askt --help`.
4. **publish-pypi** — job with GitHub Environment `pypi` that has **required reviewers** (maintainers/admins). Job waits for approval (= Production Promote), then uploads **same artifacts** to pypi.org.
5. **github-release** — only after production publish success; create public GitHub Release for tag with notes/changelog excerpt and attach distribution artifacts.

**Rationale**: Matches clarifications (TestPyPI first, human promote, GitHub Release after production). Official packaging guidance recommends Trusted Publishing and a protected `pypi` environment with manual approval. Combining approval with the production publish job avoids double-approval / OIDC environment mismatch issues.

**Alternatives considered**:
- Auto-publish to production after TestPyPI — rejected by clarify session (Option B gated).
- Create GitHub Release at tag time — rejected (advertise before pypi.org).
- Separate promote workflow only — valid for retries; primary path stays tag-triggered with environment gate; document `workflow_dispatch` retry for production+Release when TestPyPI already has the version.

## 7. Authentication and promote authorization

**Decision**: Prefer **PyPI/TestPyPI Trusted Publishing (OIDC)** bound to this repo + workflow + environment names. Configure GitHub Environment `pypi` with required reviewers limited to maintainers/admins. Optional `testpypi` environment without required reviewers. Fallback: API tokens in secrets only if Trusted Publishing cannot be registered yet—still fail clearly if missing.

**Rationale**: Spec requires maintainer/admin-only promote; Environment required reviewers enforce that without custom auth code. OIDC avoids long-lived tokens.

**Alternatives considered**:
- Any write collaborator can approve — rejected by clarify session.
- Two-person approval — safer but heavier for bootstrap; deferred.

## 8. TestPyPI verification details

**Decision**: After publish, verify with retries/backoff for index propagation (e.g. several attempts over a few minutes). Prefer downloading the specific version with an isolated index strategy (install the wheel/sdist for `askt` from TestPyPI; resolve pure deps from production PyPI if any appear later). Bootstrap has no third-party runtime deps, which simplifies verification.

**Rationale**: TestPyPI can lag; SC-006 expects successful install after a correct publish. Spec deferred exact timing to plan—use bounded retries rather than a single immediate pip install.

**Alternatives considered**:
- Verify only via `pip index` metadata without install — weaker than FR-010.
- Manual-only verification before promote — still encouraged for humans, but automated gate is required by FR-010.

## 9. Changelog and docs

**Decision**: Maintain `CHANGELOG.md` (Keep a Changelog style). Release job includes/attaches notes for the version. `README.md` documents install, `askt --help`/`--version`, `pytest`, CI matrix, tag→TestPyPI→promote→PyPI→GitHub Release.

**Rationale**: Constitution release workflow requires changelog for user-visible changes; FR-018 requires contributor docs.

**Alternatives considered**:
- GitHub Releases only as changelog — insufficient as repo source of truth for contributors working offline.
