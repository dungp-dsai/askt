# Feature Specification: Bootstrap End-to-End Delivery Pipeline

**Feature Branch**: `001-bootstrap-e2e-pipeline`

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "setup end-to-end pipeline with the first cli, first test, first ci runs and cd to publish to pypi to test"

## Clarifications

### Session 2026-12-07

- Q: After TestPyPI publish and verification succeed for a version, should production PyPI publish for that same version proceed automatically in the same release run, or wait for a separate human approval? → A: Gated — after TestPyPI success, production publish waits for an explicit human approval / promote action
- Q: When should the GitHub Release for a version be created relative to the TestPyPI publish and the human-promoted production PyPI publish? → A: Create GitHub Release only after production pypi.org publish succeeds (post-promote)
- Q: What event should start the TestPyPI publish path for a new version? → A: Pushing a version git tag (e.g. `v0.1.0`) starts TestPyPI publish
- Q: Which Python versions must the first `askt` package and CI test suite support for this bootstrap? → A: CPython 3.10, 3.11, 3.12, and 3.13
- Q: Who is allowed to approve the human promote that publishes a TestPyPI-gated version to production PyPI? → A: Only repository maintainers / admins (or an equivalent named releaser role)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Install and Run the First CLI (Priority: P1)

A new user installs the `askt` package and runs the `askt` command. They see a working CLI that identifies itself, shows help, and exits with clear success or failure codes—establishing the product’s primary surface before any advanced testing features exist.

**Why this priority**: Without a real, installable CLI entry point, there is no product to test, automate, or publish. This is the foundation every later story depends on.

**Independent Test**: Install the package locally (editable or from a built distribution), run `askt --help` and `askt --version` (or equivalent), and confirm readable output on stdout and a successful exit code.

**Acceptance Scenarios**:

1. **Given** the package is installed in a clean environment, **When** the user runs `askt --help`, **Then** they see concise usage for the `askt` command and the process exits successfully.
2. **Given** the package is installed, **When** the user runs `askt --version` (or an equivalent version command), **Then** they see the current package version on stdout and the process exits successfully.
3. **Given** the package is installed, **When** the user runs `askt` with an unrecognized argument, **Then** an error message is written to stderr and the process exits with a non-zero code.

---

### User Story 2 - First Automated Test Proves the CLI Works (Priority: P1)

A contributor adds or runs the first automated test suite. At least one test invokes the real `askt` entry point and verifies basic CLI behavior, so quality gating starts on day one.

**Why this priority**: The constitution requires test-every-feature; the bootstrap itself must dogfood that rule. CI and release gates are meaningless without a failing/passing test signal.

**Independent Test**: Run the project’s automated test command locally; the suite includes at least one test that exercises the installed/console `askt` entry point and passes.

**Acceptance Scenarios**:

1. **Given** a developer has a local checkout with dependencies available, **When** they run the project’s standard test command, **Then** all tests pass and at least one test covers invoking the real `askt` CLI.
2. **Given** the CLI version or help output is broken, **When** the automated suite runs, **Then** the relevant test fails with a clear failure message.

---

### User Story 3 - First CI Run Gates Changes (Priority: P2)

A contributor opens a pull request or pushes to the main collaboration branch. Continuous integration automatically runs the test suite and reports pass/fail so broken changes cannot merge unnoticed.

**Why this priority**: Automated remote verification is required before trustworthy releases; it is the bridge between local tests and publishable artifacts.

**Independent Test**: Trigger CI on a sample change; observe that the pipeline runs the automated tests and surfaces a clear success or failure status on the change.

**Acceptance Scenarios**:

1. **Given** a change is pushed or a pull request is opened against the default branch, **When** CI starts, **Then** the automated test suite runs without requiring manual intervention on each supported Python version (3.10–3.13).
2. **Given** the automated tests fail in CI on any supported Python version, **When** the contributor views the change status, **Then** the failure is visible and the change is blocked from merge by project policy (status check required or equivalent documented gate).
3. **Given** the automated tests pass in CI on all supported Python versions, **When** the contributor views the change status, **Then** a successful status is reported.

---

### User Story 4 - CD Publishes TestPyPI First, Then Production PyPI (Priority: P2)

A releaser (or automated release trigger) cuts a versioned release. Continuous deployment always publishes that version to **test.pypi.org (TestPyPI) first** and verifies the package is installable and runnable as `askt`. Production publish to **pypi.org** for the **same version** MUST wait for an **explicit human approval / promote action** after that TestPyPI gate succeeds. The public **GitHub Release** for that version MUST be created **only after** production pypi.org publish succeeds. Production publish and GitHub Release MUST NOT occur if TestPyPI publish/verification failed, was skipped, or if promotion was never approved.

**Why this priority**: Synchronized public distribution is a constitutional goal; mandating TestPyPI-before-PyPI, human promote, and post-production GitHub Release prevents advertising a version users cannot yet install from pypi.org.

**Independent Test**: Trigger a release-style CD run; confirm TestPyPI receives the version first and install + `askt` succeeds; confirm neither production PyPI nor a public GitHub Release exists until human promote and successful production publish; after that, confirm pypi.org and GitHub Release both show the same version; TestPyPI failure or missing promote leaves production and GitHub Release unpublished.

**Acceptance Scenarios**:

1. **Given** a version git tag (e.g. `v0.1.0`) is pushed, **When** the CD publish path runs, **Then** a distribution matching that version is published to test.pypi.org before any attempt to publish to pypi.org or create a public GitHub Release.
2. **Given** a successful TestPyPI publish for version V, **When** verification runs, **Then** installing `askt==V` from test.pypi.org in a clean environment makes `askt` available and reporting version V.
3. **Given** TestPyPI publish or post-publish verification for version V fails, **When** the CD path continues, **Then** production pypi.org is not updated, no public GitHub Release for V is created, and the release is reported as failed.
4. **Given** TestPyPI publish and verification for version V succeed, **When** no human promote has been given, **Then** production pypi.org is not updated and no public GitHub Release for V is created.
5. **Given** TestPyPI publish and verification for version V succeed and a repository maintainer/admin (or equivalent named releaser) explicitly promotes version V, **When** the production publish step runs successfully, **Then** the same version V is published to pypi.org and is installable such that `askt` reports version V.
6. **Given** a user without maintainer/admin (or equivalent releaser) privileges attempts to promote version V, **When** the promote action is requested, **Then** production publish is denied and pypi.org remains unchanged for V.
7. **Given** production pypi.org publish for version V has succeeded, **When** the GitHub Release step runs, **Then** a public GitHub Release for version V exists using the same version string.
8. **Given** production pypi.org publish for version V fails after promote, **When** the release path finishes, **Then** no public GitHub Release for V is created (or it is not published as the successful release), and the run is reported as failed/partial.
9. **Given** publish credentials for either index are missing or invalid, **When** CD attempts the corresponding publish, **Then** the job fails with a clear error; if TestPyPI credentials fail, production and GitHub Release MUST NOT proceed.
10. **Given** the same version was already published to an index, **When** CD attempts to republish that version to that index, **Then** the pipeline fails safely without corrupting existing package metadata.

---

### Edge Cases

- What happens when the user invokes `askt` with no arguments—does it show help (success) or a usage error (non-zero)? Default: show help and exit successfully, matching common CLI conventions.
- How does CI behave when the repository has no prior CI configuration? The first CI definition MUST be introduced by this feature and run on the first applicable event.
- How does CD behave for non-release commits (ordinary pushes/PRs)? Publish MUST NOT run; only test/CI verification runs. Only a pushed version git tag starts the TestPyPI publish path.
- What if a non-version tag or malformed version tag is pushed? CD MUST NOT publish; the run fails or is skipped with a clear explanation.
- What happens if package metadata (name, version, description) is incomplete at publish time? Build/publish MUST fail before upload with a clear error.
- How are accidental production publishes prevented? CD MUST refuse to publish to pypi.org unless (1) TestPyPI publish and verification for that exact version succeeded and (2) an explicit human approval / promote action was recorded for that version by a **repository maintainer/admin (or equivalent named releaser role)**. Success of TestPyPI alone MUST NOT publish to production; write-access contributors without that role MUST NOT be able to promote.
- What if TestPyPI succeeds but the releaser never promotes? Version V remains available on TestPyPI only; production pypi.org stays unchanged; no public GitHub Release for V is created; the release is incomplete until promoted or explicitly abandoned per project process.
- What if TestPyPI succeeds and promote is approved but production publish fails? The release MUST be reported as failed/partial; no public GitHub Release for V is created; operators MUST be able to retry production publish (and then GitHub Release) for that already-verified, already-promoted version without re-requiring a conflicting TestPyPI re-upload when the version already exists on TestPyPI.
- May a public GitHub Release exist before pypi.org has the version? No — the public GitHub Release MUST be created only after production pypi.org publish succeeds.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The product MUST expose a primary command-line entry point named `askt` after installation.
- **FR-002**: Users MUST be able to display CLI help via a standard help invocation (`askt --help` or equivalent).
- **FR-003**: Users MUST be able to display the installed package version via a standard version invocation.
- **FR-004**: The CLI MUST write successful primary output to stdout and errors to stderr, and MUST use non-zero exit codes for failures.
- **FR-005**: The project MUST include at least one automated test that invokes the real `askt` entry point and asserts correct basic behavior (help and/or version).
- **FR-006**: Contributors MUST be able to run the full automated test suite with a single documented local command.
- **FR-007**: Continuous integration MUST automatically run the automated test suite on pull requests and on pushes to the default branch.
- **FR-008**: CI MUST report a clear pass/fail status for each run; failing tests MUST prevent a green status.
- **FR-020**: The installable package and CI MUST support CPython **3.10, 3.11, 3.12, and 3.13**; CI MUST run the automated test suite on each of those versions.
- **FR-009**: Continuous deployment MUST publish each release version to test.pypi.org (TestPyPI) **before** any publish to pypi.org (production PyPI).
- **FR-010**: CD MUST verify that the TestPyPI-published package for that version installs and that `askt` runs and reports the published version **before** production publish is eligible.
- **FR-011**: CD MUST NOT publish to pypi.org if TestPyPI publish or verification for that version failed or was skipped.
- **FR-012**: After successful TestPyPI publish and verification, production publish to pypi.org MUST wait for an **explicit human approval / promote action** for that version by a **repository maintainer/admin (or equivalent named releaser role)**; TestPyPI success alone MUST NOT publish to production; users without that role MUST NOT be able to promote.
- **FR-013**: After successful TestPyPI publish, verification, **and** human promote for version V, CD MUST publish the **same version string** V to pypi.org.
- **FR-014**: CD publish to TestPyPI MUST be triggered only by pushing a **version git tag** (e.g. `v0.1.0`), not by ordinary PR or branch push CI runs; production publish MUST be triggered only by the promote action after that gate.
- **FR-015**: Packages published via CD to either index MUST be installable such that `askt` runs and reports the published version.
- **FR-016**: GitHub release identity and package version for a given release MUST use the same version string across GitHub, TestPyPI, and production PyPI.
- **FR-017**: CD MUST create the public GitHub Release for version V **only after** production pypi.org publish for V has succeeded; CD MUST NOT create a public GitHub Release for V after TestPyPI alone or before production publish success.
- **FR-018**: Documentation for contributors MUST describe how to run tests locally, what CI checks, how to cut a release by pushing a version git tag, how a human promotes a version to production PyPI, and that the GitHub Release appears after successful production publish.
- **FR-019**: The version encoded in the git tag MUST match the package version published to TestPyPI and (after promote) to production PyPI and the GitHub Release.

### Key Entities

- **CLI Invocation**: A single run of `askt` with arguments, stdout/stderr streams, and an exit code.
- **Automated Test Run**: A local or CI execution of the project’s test suite, including at least one CLI smoke/integration check.
- **CI Run**: An automated pipeline execution tied to a code change, with overall status (pass/fail).
- **Version Git Tag**: The release trigger—a git tag whose name identifies the semantic version (e.g. `v0.1.0`); pushing it starts the TestPyPI publish path.
- **Release Publication**: A versioned build artifact published to a package index, identified by package name `askt` and a semantic version string matching the version git tag.
- **TestPyPI Gate**: The mandatory first publish + install/run verification on test.pypi.org for a version; production publish remains ineligible until this gate passes.
- **Production Promote**: An explicit human approval action, restricted to repository maintainers/admins (or an equivalent named releaser role), that authorizes publishing an already TestPyPI-gated version to pypi.org; required in addition to the TestPyPI Gate.
- **Production PyPI Publication**: The second-stage publish of the same version to pypi.org, allowed only after a successful TestPyPI Gate **and** a Production Promote.
- **GitHub Release**: The public, versioned GitHub Release artifact/notes for the same version string; created only after Production PyPI Publication succeeds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new user can install `askt` and confirm it works (`--help` and `--version`) in under 5 minutes following project docs.
- **SC-002**: 100% of merges to the default branch are covered by an automated CI test run that includes the first CLI test on each of CPython 3.10–3.13.
- **SC-003**: The automated test suite completes locally in under 2 minutes on a typical developer machine for this bootstrap scope (single local Python version).
- **SC-004**: A releaser can complete TestPyPI publish and verify install + `askt --version` in under 15 minutes; after human promote, production PyPI publish for the same version completes in under 10 additional minutes of pipeline time.
- **SC-005**: 100% of ordinary (non-release) CI runs do not publish any package to test.pypi.org or pypi.org.
- **SC-006**: After a successful TestPyPI publish, an independent install from test.pypi.org succeeds on the first attempt for a correctly versioned release.
- **SC-007**: 100% of production pypi.org publishes in this pipeline are preceded by both a successful TestPyPI publish/verification **and** an explicit promote by a maintainer/admin (or equivalent releaser) for the same version; zero production publishes bypass either gate or succeed via unauthorized promote.
- **SC-008**: When TestPyPI publish/verification fails, or when promote is not given, production pypi.org remains unchanged and no public GitHub Release is created for that version in 100% of runs.
- **SC-009**: 100% of public GitHub Releases created by this pipeline are created only after a successful production pypi.org publish for the same version; zero public GitHub Releases are published from TestPyPI-only success.
- **SC-010**: Contributors can identify pass/fail for the first CI check without reading pipeline logs in more than 90% of runs (status is visible on the change).

## Assumptions

- The repository starts greenfield for product code: this feature introduces the first installable CLI, first automated test, first CI definition, and first CD publish path (TestPyPI, then human-promoted production PyPI, then GitHub Release).
- Every CD release starts when a **version git tag** is pushed; it **always** publishes to **test.pypi.org first** and verifies install/run; production **pypi.org** publish happens only after an **explicit human promote**; the public **GitHub Release** is created only after production publish succeeds—this gated sequence is in-scope for the bootstrap feature, not deferred.
- GitHub Release for the same version is part of the synchronized release identity (constitution §V) with production PyPI; TestPyPI is the mandatory pre-production gate, not a substitute for production or for the public GitHub Release.
- The first CLI is intentionally minimal: help, version, and correct exit-code behavior are in scope; full skill/agent test runner behavior is out of scope.
- Supported runtimes for bootstrap are CPython **3.10, 3.11, 3.12, and 3.13**; other interpreters (PyPy, etc.) are out of scope.
- Package name and console script remain `askt` per the constitution.
- Semantic versioning is used; the first published version may be a pre-1.0 release (e.g., `0.1.0` or a pre-release tag).
- CI/CD runs on the project’s GitHub repository using GitHub-native automation.
- Required publish credentials for both TestPyPI and production PyPI are provisioned out-of-band as repository secrets; this feature specifies that publish fails clearly without them, not how secrets are stored in an organization vault.
- Production promote authorization is limited to repository **maintainers/admins** (or an equivalent named releaser role); ordinary write collaborators cannot promote.
- Default empty-argument CLI behavior is “show help, exit 0.”
- Retry of production publish after a prior successful TestPyPI gate and promote for the same version is allowed when production failed; forcing a duplicate TestPyPI upload of an immutable already-published version is not required.
