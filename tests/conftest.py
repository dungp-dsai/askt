"""Shared pytest fixtures."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from support import FIXTURES


@pytest.fixture
def youtube_skill() -> Path:
    return FIXTURES / "youtube-watcher"


@pytest.fixture
def summarizer_skill() -> Path:
    return FIXTURES / "text-summarizer"


def _copy_skill(src: Path, dest: Path) -> Path:
    """Copy a fixture skill without any existing ``.askt/`` artifacts."""
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".askt", "__pycache__"))
    askt_dir = dest / ".askt"
    if askt_dir.exists():
        shutil.rmtree(askt_dir)
    return dest


@pytest.fixture
def clean_askt(tmp_path: Path, youtube_skill: Path) -> Path:
    """Copy skill into tmp so .askt writes do not dirty fixtures."""
    return _copy_skill(youtube_skill, tmp_path / youtube_skill.name)


@pytest.fixture
def clean_summarizer(tmp_path: Path, summarizer_skill: Path) -> Path:
    return _copy_skill(summarizer_skill, tmp_path / summarizer_skill.name)
