"""Command-line entry point for Oye (`oye` command)."""

from __future__ import annotations

import argparse
import sys

from corpus import validate as corpus_validate


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser with its subcommands."""
    parser = argparse.ArgumentParser(
        prog="oye", description="Test your agents with how people actually talk."
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    val = sub.add_parser("validate", help="validate Oye Corpus JSONL files")
    val.add_argument("paths", nargs="*", help="JSONL files or directories (default: corpus/data/)")
    val.add_argument("--strict", action="store_true", help="treat warnings as errors")
    val.add_argument(
        "--ignore", action="append", default=[], metavar="CODE",
        help="skip issues with this code (repeatable)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the `oye` CLI. Returns the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 2
    if args.command == "validate":
        forwarded: list[str] = list(args.paths)
        if args.strict:
            forwarded.append("--strict")
        for code in args.ignore:
            forwarded += ["--ignore", code]
        return corpus_validate.main(forwarded)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
