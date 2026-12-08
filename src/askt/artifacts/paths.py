"""Default and override paths for ``<skill>/.askt/`` artifacts."""

from __future__ import annotations

from pathlib import Path

from askt.artifacts.schema import (
    DEFAULT_ASKT_DIRNAME,
    EXTRACT_FILENAME,
    GENERATE_FILENAME,
)


def artifact_root(skill_path: Path, output: Path | None = None) -> Path:
    if output is not None:
        return output.expanduser().resolve()
    return (skill_path / DEFAULT_ASKT_DIRNAME).resolve()


def extract_path(skill_path: Path, output: Path | None = None) -> Path:
    return artifact_root(skill_path, output) / EXTRACT_FILENAME


def generate_path(skill_path: Path, output: Path | None = None) -> Path:
    return artifact_root(skill_path, output) / GENERATE_FILENAME
