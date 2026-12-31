"""askt command-line interface: doctor, extract, generate."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from askt import get_version
from askt.artifacts.store import ArtifactError
from askt.extract import registry as extract_registry
from askt.extract.api import run_extract
from askt.generate import registry as generate_registry
from askt.generate.api import run_generate
from askt.llm.config import require_llm_config
from askt.llm.doctor import run_doctor
from askt.report.terminal import (
    emit_privacy_warning,
    print_extract_summary,
    print_generate_summary,
)
from askt.skill.loader import SkillLoadError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="askt",
        description=(
            "CLI testing framework for skills / agent evaluation workflows. "
            "Extract intents, generate dual-class test candidates, and check "
            "LLM readiness."
        ),
        epilog=(
            "Examples:\n"
            "  askt doctor\n"
            "  askt extract path/to/skill\n"
            "  askt extract path/to/skill --exclude skill-card.md\n"
            "  askt generate path/to/skill\n"
            "  askt generate path/to/skill --refresh\n"
            "  askt extract path/to/skill --llm\n"
            "\n"
            "Artifacts default to <skill>/.askt/ (recommend gitignoring .askt/). "
            "LLM setup: run `askt doctor` interactively, or set "
            "ASKT_LLM_BASE_URL / ASKT_LLM_API_KEY / ASKT_LLM_MODEL for CI."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"askt {get_version()}",
    )

    sub = parser.add_subparsers(dest="command")

    doctor = sub.add_parser(
        "doctor",
        help="Report LLM readiness; interactive setup on a TTY when missing",
        description=(
            "Check deterministic vs LLM-assisted readiness. On an interactive "
            "terminal, offers guided OpenAI-compatible setup when LLM is not "
            "configured. Use --setup to reconfigure. Use --non-interactive in CI."
        ),
    )
    doctor.add_argument(
        "--setup",
        action="store_true",
        help="Force interactive LLM setup / reconfigure (requires TTY)",
    )
    doctor.add_argument(
        "--non-interactive",
        action="store_true",
        help="Never prompt; print status and setup hints only",
    )
    doctor.add_argument(
        "--no-verify",
        action="store_true",
        help="During setup, skip the connectivity verification prompt",
    )
    doctor.set_defaults(handler="_doctor")

    extract = sub.add_parser(
        "extract",
        help="Extract intents and behaviors from a skill package",
        description=(
            "Deterministic by default. Use --llm for OpenAI-compatible classification. "
            "Writes <skill>/.askt/extract.json unless -o is set."
        ),
    )
    scope = extract.add_mutually_exclusive_group()
    scope.add_argument(
        "--intents-only",
        dest="scope",
        action="store_const",
        const="intents",
        help="Write intents.json without analyzing behaviors",
    )
    scope.add_argument(
        "--behaviors-only",
        dest="scope",
        action="store_const",
        const="behaviors",
        help="Write behaviors.json without classifying intents",
    )
    extract.set_defaults(scope="full")
    extract.add_argument("skill", nargs="?", help="Path to skill directory")
    extract.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Override artifact root directory (default: <skill>/.askt)",
    )
    extract.add_argument(
        "--llm",
        action="store_true",
        help="Use the llm extract engine (requires OpenAI-compatible config)",
    )
    extract.add_argument(
        "--extractor",
        metavar="NAME",
        help="Select extract engine by name (default: deterministic)",
    )
    extract.add_argument(
        "--list-engines",
        action="store_true",
        help="List extract engines and exit",
    )
    extract.set_defaults(handler="_extract")

    generate = sub.add_parser(
        "generate",
        help="Generate script-checkable and live-agent test candidates",
        description=(
            "Accepts a skill directory path. Auto-runs extract when "
            "<skill>/.askt/extract.json is missing; reuse unless --refresh. "
            "Deterministic by default; --llm opts into LLM generation."
        ),
    )
    generate.add_argument("skill", nargs="?", help="Path to skill directory")
    generate.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Override artifact root directory (default: <skill>/.askt)",
    )
    generate.add_argument(
        "--llm",
        action="store_true",
        help="Use the llm generate engine (and llm extract when auto-extracting)",
    )
    generate.add_argument(
        "--generator",
        metavar="NAME",
        help="Select generate engine by name (default: deterministic)",
    )
    generate.add_argument(
        "--extractor",
        metavar="NAME",
        help="Extract engine when auto-extract / --refresh runs",
    )
    generate.add_argument(
        "--refresh",
        action="store_true",
        help="Force re-extract before generate",
    )
    generate.add_argument(
        "--list-engines",
        action="store_true",
        help="List generate engines and exit",
    )
    generate.set_defaults(handler="_generate")

    for command in (extract, generate):
        command.add_argument(
            "--model",
            help="Hugging Face NLI ID or local directory. With --llm, chat model name.",
        )
        command.add_argument(
            "--exclude",
            action="append",
            default=[],
            metavar="PATTERN",
            help=(
                "Exclude matching file, directory, or glob pattern from extraction "
                "(repeatable, e.g. --exclude skill-card.md --exclude 'references/*.md')"
            ),
        )
    return parser


def _cmd_doctor(args: argparse.Namespace) -> int:
    return run_doctor(
        setup=bool(getattr(args, "setup", False)),
        non_interactive=bool(getattr(args, "non_interactive", False)),
        no_verify=bool(getattr(args, "no_verify", False)),
    )


def _resolve_engine_name(*, llm: bool, named: str | None, kind: str) -> str | None:
    if named and llm:
        print(
            f"error: pass either --llm or --{kind}, not both",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if llm:
        return "llm"
    return named


def _cmd_extract(args: argparse.Namespace) -> int:
    if args.list_engines:
        print(extract_registry.format_list())
        return 0
    if not args.skill:
        print("error: skill path is required (or use --list-engines)", file=sys.stderr)
        return 2

    try:
        engine_name = _resolve_engine_name(
            llm=args.llm, named=args.extractor, kind="extractor"
        )
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    if args.scope == "behaviors" and (args.model or engine_name == "llm"):
        print(
            "error: --behaviors-only cannot use a model",
            file=sys.stderr,
        )
        return 2
    llm_config = None
    if engine_name == "llm" or args.llm:
        try:
            llm_config = require_llm_config(args.model)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        emit_privacy_warning(privacy_ack=llm_config.privacy_ack)

    try:
        payload, out = run_extract(
            args.skill,
            scope=args.scope,
            model=args.model,
            engine_name=engine_name,
            output=args.output,
            llm_config=llm_config,
            exclude=args.exclude,
        )
    except (SkillLoadError, ArtifactError, KeyError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not args.llm:
        print("LLM enrichment skipped (deterministic mode).", file=sys.stdout)
    print_extract_summary(payload, str(out))
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    if args.list_engines:
        print(generate_registry.format_list())
        return 0
    if not args.skill:
        print("error: skill path is required (or use --list-engines)", file=sys.stderr)
        return 2

    try:
        engine_name = _resolve_engine_name(
            llm=args.llm, named=args.generator, kind="generator"
        )
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    llm_config = None
    use_llm_for_extract = bool(args.llm)
    if args.llm or engine_name == "llm":
        try:
            llm_config = require_llm_config(args.model)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        emit_privacy_warning(privacy_ack=llm_config.privacy_ack)

    extractor_name = args.extractor
    if use_llm_for_extract and extractor_name is None:
        extractor_name = "llm"

    try:
        payload, out = run_generate(
            args.skill,
            engine_name=engine_name,
            extractor_name=extractor_name,
            output=args.output,
            refresh=args.refresh,
            model=args.model,
            llm_config=llm_config,
            use_llm_for_extract=use_llm_for_extract,
            exclude=args.exclude,
        )
    except (SkillLoadError, ArtifactError, KeyError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not args.llm:
        print("LLM enrichment skipped (deterministic mode).", file=sys.stdout)
    print_generate_summary(payload, str(out))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``askt`` CLI. Returns a process exit code."""
    parser = build_parser()
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        parser.print_help(sys.stdout)
        return 0

    try:
        ns = parser.parse_args(args)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        if isinstance(code, int):
            return code
        return 1

    command = getattr(ns, "command", None)
    if command == "doctor":
        return _cmd_doctor(ns)
    if command == "extract":
        return _cmd_extract(ns)
    if command == "generate":
        return _cmd_generate(ns)

    parser.print_help(sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
