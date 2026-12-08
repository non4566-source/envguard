"""Command-line interface for envguard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from . import __version__
from .sync import render_redacted_example
from .validator import ValidationReport, validate_files


def _format_text(report: ValidationReport, use_color: bool) -> str:
    red = "\033[31m" if use_color else ""
    yellow = "\033[33m" if use_color else ""
    green = "\033[32m" if use_color else ""
    reset = "\033[0m" if use_color else ""

    lines: List[str] = []
    for issue in report.issues:
        tag = f"{red}ERROR{reset}" if issue.severity == "error" else f"{yellow}WARN {reset}"
        loc = f" (line {issue.line_number})" if issue.line_number else ""
        lines.append(f"[{tag}] {issue.code}{loc}: {issue.message}")

    if report.ok:
        summary = (
            f"{green}PASS{reset}: {report.checked_keys} template key(s) checked, "
            f"0 errors, {len(report.warnings)} warning(s)."
        )
    else:
        summary = (
            f"{red}FAIL{reset}: {report.checked_keys} template key(s) checked, "
            f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)."
        )
    lines.append(summary)
    return "\n".join(lines)


def _cmd_check(args: argparse.Namespace) -> int:
    env_path = Path(args.env)
    example_path = Path(args.example)

    for label, path in ((".env", env_path), ("template", example_path)):
        if not path.is_file():
            print(f"envguard: {label} file not found: {path}", file=sys.stderr)
            return 2

    report = validate_files(env_path, example_path, strict=args.strict)

    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2))
    else:
        use_color = (not args.no_color) and sys.stdout.isatty()
        print(_format_text(report, use_color=use_color))

    return 0 if report.ok else 1


def _cmd_sync(args: argparse.Namespace) -> int:
    env_path = Path(args.env)
    if not env_path.is_file():
        print(f"envguard: .env file not found: {env_path}", file=sys.stderr)
        return 2

    rendered = render_redacted_example(env_path.read_text(encoding="utf-8"))
    if args.write:
        target = Path(args.example)
        target.write_text(rendered, encoding="utf-8")
        print(f"Wrote redacted template to {target}")
    else:
        print(rendered, end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envguard",
        description="Validate .env files against .env.example schemas.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Validate .env against .env.example")
    check_parser.add_argument("--env", default=".env", help="Path to .env file (default: .env)")
    check_parser.add_argument(
        "--example",
        default=".env.example",
        help="Path to template file (default: .env.example)",
    )
    check_parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat undocumented extra keys in .env as errors instead of warnings",
    )
    check_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text)",
    )
    check_parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    check_parser.set_defaults(func=_cmd_check)

    sync_parser = subparsers.add_parser(
        "sync",
        help="Generate a redacted .env.example from .env",
    )
    sync_parser.add_argument("--env", default=".env", help="Source .env file (default: .env)")
    sync_parser.add_argument(
        "--example",
        default=".env.example",
        help="Target template file when --write is used (default: .env.example)",
    )
    sync_parser.add_argument(
        "--write",
        action="store_true",
        help="Write output directly to --example instead of stdout",
    )
    sync_parser.set_defaults(func=_cmd_sync)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
