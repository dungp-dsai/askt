"""Bootstrap ``askt`` command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from askt import get_version


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="askt",
        description="CLI testing framework for skills / agent evaluation workflows.",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"askt {get_version()}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``askt`` CLI. Returns a process exit code."""
    parser = build_parser()
    args = list(sys.argv[1:] if argv is None else argv)

    # Bare invoke: show help and succeed (contracts/cli.md).
    if not args:
        parser.print_help(sys.stdout)
        return 0

    try:
        parser.parse_args(args)
    except SystemExit as exc:
        # argparse uses SystemExit for -h/--help (0) and errors (2).
        code = exc.code
        if code is None:
            return 0
        if isinstance(code, int):
            return code
        return 1

    # No subcommands yet: with only known global flags already handled by
    # argparse (help/version exit), any remaining successful parse means
    # nothing else to do — show help.
    parser.print_help(sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
