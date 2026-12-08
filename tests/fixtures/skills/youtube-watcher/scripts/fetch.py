"""Fetch YouTube metadata — fixture script for askt extract tests."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch YouTube metadata")
    parser.add_argument("url", help="YouTube URL")
    parser.add_argument("-o", "--output", help="Optional output path")
    return parser


def fetch(url: str) -> dict:
    # Fixture only — real network not required for extract AST scan
    if "youtube" not in url:
        raise ValueError("invalid URL")
    return {"url": url, "title": "example"}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        data = fetch(args.url)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
