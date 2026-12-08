"""Shared test helpers (not fixtures)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "skills"


def run_askt(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    askt_bin = shutil.which("askt")
    if askt_bin:
        cmd = [askt_bin, *args]
    else:
        cmd = [sys.executable, "-m", "askt", *args]
    merged = {**os.environ, "PYTHONUNBUFFERED": "1"}
    if env:
        merged.update(env)
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
        env=merged,
    )
