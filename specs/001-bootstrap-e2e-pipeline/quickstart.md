# Quickstart Validation: Bootstrap End-to-End Delivery Pipeline

Validation guide for the feature in [spec.md](./spec.md). See [contracts/cli.md](./contracts/cli.md) and [contracts/ci-cd.md](./contracts/ci-cd.md).

## Prerequisites

- CPython 3.10+ available locally
- GitHub repository with Actions enabled
- (Release path) TestPyPI + PyPI projects with Trusted Publishing configured for this repo/workflows/environments
- GitHub Environment `pypi` with required reviewers set to maintainers/admins
- Branch protection: CI status required before merge to default branch

## 1. Local package + CLI

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"     # or: pip install -e . && pip install pytest
askt --help
askt --version
askt
askt --not-a-real-flag      # expect non-zero + stderr
```

**Expect**: Help/version on stdout with exit 0; bare `askt` shows help and exits 0; bad flag fails non-zero on stderr.

## 2. First automated tests

```bash
pytest
```

**Expect**: Suite passes; includes at least one test that runs the real `askt` entry point (see contracts/cli.md). Complete in under ~2 minutes locally.

## 3. CI

1. Open a PR (or push to the default branch).
2. Confirm Actions runs the test matrix on 3.10–3.13.
3. Optionally push a failing CLI change and confirm the check goes red and blocks merge when protection is enabled.

**Expect**: No package publish side effects from CI.

## 4. CD — TestPyPI gate

1. Ensure `pyproject.toml` version is `X.Y.Z` and changelog notes exist for that version.
2. Tag and push: `git tag vX.Y.Z && git push origin vX.Y.Z`
3. Watch `release` workflow: build → TestPyPI publish → verify install/run.

**Expect** (within ~15 minutes):

```bash
python -m venv /tmp/askt-testpypi && source /tmp/askt-testpypi/bin/activate
pip install -i https://test.pypi.org/simple/ askt==X.Y.Z
askt --version   # reports X.Y.Z
```

Production PyPI and public GitHub Release still absent until promote.

## 5. CD — Promote → PyPI → GitHub Release

1. As a **maintainer/admin**, approve the pending `pypi` environment deployment for the release run.
2. Confirm production publish succeeds, then GitHub Release for `vX.Y.Z` appears with the same version.
3. Confirm a non-maintainer cannot approve/promote.

**Expect**:

```bash
pip install askt==X.Y.Z
askt --version
```

and a public GitHub Release for `vX.Y.Z` only after that publish.

## 6. Negative checks (spot)

| Action | Expect |
|--------|--------|
| Push a non-version tag | No successful publish |
| Deny/ignore promote | TestPyPI only; no pypi.org; no GitHub Release |
| Mismatched tag vs `pyproject` version | Release fails before publish |
