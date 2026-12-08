"""askt — CLI testing framework for skills / agent evaluation workflows."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__all__ = ["__version__", "get_version"]


def get_version() -> str:
    """Return the installed distribution version for package ``askt``."""
    try:
        return version("askt")
    except PackageNotFoundError:
        # Editable/source tree before metadata is available
        return "0.1.0"


__version__ = get_version()
