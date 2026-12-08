"""Allow ``python -m askt``."""

from __future__ import annotations

from askt.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
