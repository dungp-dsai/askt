# askt

`askt` is a CLI testing framework for skills / agent evaluation workflows.

This repository bootstrap ships a minimal installable CLI (`--help` / `--version`), automated tests, CI on CPython 3.10–3.13, and a gated release path to TestPyPI then production PyPI.

## Requirements

- CPython **3.10**, **3.11**, **3.12**, or **3.13**

## Install (development)

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## CLI

```bash
askt --help
askt --version
askt                 # shows help, exits 0
askt --not-a-real-flag   # non-zero + stderr
```

`python -m askt` behaves the same as `askt`.

## Tests

Run the full suite with a single command:

```bash
pytest
```

Tests invoke the real `askt` entry point (console script when installed).

## Continuous integration

GitHub Actions workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs `pytest` on Python **3.10–3.13** for pull requests and pushes to the default collaboration branches.

**Recommended:** enable branch protection on the default branch and require the CI status checks before merge so failing tests cannot land unnoticed.

CI never publishes packages or creates GitHub Releases.

## Release (CD)

Workflow: [`.github/workflows/release.yml`](.github/workflows/release.yml)

### Sequence

1. Push a **version git tag** matching `pyproject.toml` (example: version `0.1.0` → tag `v0.1.0`):

   ```bash
   git tag v0.1.0
   git push origin v0.1.0
   ```

2. Pipeline builds once, publishes to **TestPyPI**, then verifies `pip install askt==X.Y.Z` + `askt --version` / `askt --help`.
3. **Production promote:** a maintainer/admin approves the GitHub Environment deployment named `pypi`.
4. Same artifacts publish to **pypi.org**.
5. Only after production publish succeeds, a **public GitHub Release** is created for the tag.

TestPyPI success alone does **not** publish to production or create a GitHub Release.

### One-time GitHub / PyPI setup

1. Create GitHub Environments:
   - `testpypi` (optional reviewers)
   - `pypi` with **required reviewers** limited to repository **maintainers/admins** (this is the promote gate)
2. Configure [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) on **TestPyPI** and **PyPI** for this repository and `release.yml` (bind the `pypi` environment for production).
3. Ensure the workflow has `id-token: write` on publish jobs (already set).

### Production retry

If TestPyPI publish + verify already succeeded and promote was approved but production publish failed, re-run the failed production / release jobs for that workflow run (or re-run from the promote job) without forcing a conflicting re-upload of an identical version already on TestPyPI. Do not create a public GitHub Release until production PyPI succeeds.

### Verify TestPyPI manually

```bash
python -m venv /tmp/askt-testpypi && source /tmp/askt-testpypi/bin/activate
pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ askt==0.1.0
askt --version
```

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
