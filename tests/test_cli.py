"""CLI contract tests — invoke the real ``askt`` entry point."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from importlib.metadata import version


def _run_askt(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the installed ``askt`` console script when available, else ``-m``."""
    askt_bin = shutil.which("askt")
    if askt_bin:
        cmd = [askt_bin, *args]
    else:
        cmd = [sys.executable, "-m", "askt", *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    )


def test_help_exits_zero_on_stdout() -> None:
    result = _run_askt("--help")
    assert result.returncode == 0
    assert "askt" in result.stdout.lower() or "usage" in result.stdout.lower()
    assert result.stderr == "" or "usage" not in result.stderr.lower()


def test_version_matches_package_metadata() -> None:
    expected = version("askt")
    result = _run_askt("--version")
    assert result.returncode == 0
    assert expected in result.stdout
    assert result.stderr == ""


def test_bare_invoke_shows_help_and_exits_zero() -> None:
    result = _run_askt()
    assert result.returncode == 0
    assert "usage" in result.stdout.lower() or "askt" in result.stdout.lower()


def test_unknown_flag_fails_on_stderr() -> None:
    result = _run_askt("--not-a-real-flag")
    assert result.returncode != 0
    assert result.stderr.strip() != ""
