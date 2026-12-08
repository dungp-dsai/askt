# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `askt doctor` — OpenAI-compatible LLM readiness report; **interactive TTY setup** when missing (`--setup`, `--non-interactive`, `--no-verify`); persists user `llm.json`
- `askt extract` — deterministic (default) and `--llm` intent/behavior extraction for any `SKILL.md` package; artifacts under `<skill>/.askt/`
- `askt generate` — dual-class candidates (script-checkable declarative specs + live-agent); auto-extract / `--refresh`
- Pluggable extract/generate engine registries (`--list-engines`, `--extractor` / `--generator`)
- LLM config resolution: environment full profile overrides saved user config; `--llm` reads either source

## [0.1.0] - 2026-12-07

### Added

- Initial `askt` CLI with `--help`, `--version`, and clear exit codes
- Pytest suite invoking the real `askt` console entry point
- GitHub Actions CI on CPython 3.10–3.13
- Release pipeline: version tag → TestPyPI → verify → maintainer promote → PyPI → GitHub Release

[Unreleased]: https://github.com/dungp-dsai/askt/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/dungp-dsai/askt/releases/tag/v0.1.0
