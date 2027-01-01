"""Command-line entry point for Oye (`oye` command)."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from corpus import validate as corpus_validate
from corpus.loader import CorpusError
from oye import __version__

DEFAULT_CORPUS = Path(__file__).resolve().parent.parent / "corpus" / "data"


def _rate(value: str) -> float:
    """Parse a float in the range 0.0..1.0 for argparse."""
    try:
        rate = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid rate: {value!r}") from None
    if not 0.0 <= rate <= 1.0:
        raise argparse.ArgumentTypeError(f"rate must be between 0.0 and 1.0, got {value}")
    return rate


def _limit(value: str) -> int:
    """Parse an integer >= 1 for argparse."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid limit: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"limit must be at least 1, got {value}")
    return number


def _timeout(value: str) -> float:
    """Parse a positive number of seconds for argparse."""
    try:
        seconds = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid timeout: {value!r}") from None
    if seconds <= 0:
        raise argparse.ArgumentTypeError(f"timeout must be greater than 0, got {value}")
    return seconds


def _add_run_options(parser_: argparse.ArgumentParser) -> None:
    """Add the options shared by `oye run` and `oye test`."""
    parser_.add_argument("--agent", choices=["fake", "dialogflow", "http", "vertex"], required=True)
    parser_.add_argument(
        "--url", default=None, metavar="URL",
        help="agent endpoint URL (default: $OYE_HTTP_URL); only with --agent http",
    )
    parser_.add_argument(
        "--timeout", type=_timeout, default=None, metavar="SECONDS",
        help="per-request timeout in seconds (default: 30); only with --agent http",
    )
    parser_.add_argument("paths", nargs="*", help="JSONL files or directories (default: corpus/data/)")
    parser_.add_argument("--format", choices=["markdown", "json", "html"], default="markdown")
    parser_.add_argument("--output", metavar="FILE", help="write the report to FILE instead of stdout")
    parser_.add_argument(
        "--fail-under", type=_rate, default=None, metavar="RATE",
        help="exit 1 if overall intent accuracy is below RATE (0.0 to 1.0)",
    )
    parser_.add_argument(
        "--limit", type=_limit, default=None, metavar="N",
        help="run only N phrases: the first N, or a random sample with --seed",
    )
    parser_.add_argument(
        "--seed", type=int, default=None, metavar="S",
        help="with --limit, pick a deterministic random sample of N phrases",
    )
    parser_.add_argument(
        "--language", default=None, metavar="CODE",
        help="language code sent to the agent (default: es); only with --agent dialogflow",
    )
    parser_.add_argument(
        "--environment", default=None, metavar="ENV",
        help="Dialogflow CX environment id (default: $DIALOGFLOW_CX_ENVIRONMENT or the "
        "draft environment); only with --agent dialogflow",
    )
    parser_.add_argument(
        "--simulate", action="store_true",
        help="run multi-turn simulated conversations instead of single phrases",
    )
    parser_.add_argument(
        "--simulator", choices=["fake", "gemini"], default=None,
        help="user simulator used with --simulate (default: fake; gemini needs GEMINI_API_KEY)",
    )
    parser_.add_argument(
        "--max-turns", type=_max_turns, default=6, metavar="N",
        help="with --simulate, maximum exchanges per conversation (default: 6)",
    )


def _max_turns(value: str) -> int:
    """Parse an integer >= 1 for argparse."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid max turns: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"max turns must be at least 1, got {value}")
    return number


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser with its subcommands."""
    parser = argparse.ArgumentParser(
        prog="oye", description="Test your agents with how people actually talk."
    )
    parser.add_argument("--version", action="version", version=f"oye {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    val = sub.add_parser("validate", help="validate Oye Corpus JSONL files")
    val.add_argument("paths", nargs="*", help="JSONL files or directories (default: corpus/data/)")
    val.add_argument("--strict", action="store_true", help="treat warnings as errors")
    val.add_argument(
        "--ignore", action="append", default=[], metavar="CODE",
        help="skip issues with this code (repeatable)",
    )
    run = sub.add_parser("run", help="alias of `oye test`: run corpus phrases through an agent")
    _add_run_options(run)
    test = sub.add_parser(
        "test", help="run corpus phrases through an agent, report and save results"
    )
    _add_run_options(test)
    test.add_argument(
        "--results-dir", default="oye-results", metavar="DIR",
        help="directory for the results JSONL file (default: oye-results/)",
    )
    test.add_argument(
        "--compare", default=None, metavar="PREVIOUS.jsonl",
        help="compare this run with a previous results file",
    )
    test.add_argument("--no-save", action="store_true", help="do not write a results file")
    sub.add_parser("anonymize", help="replace PII in a .txt or .jsonl file", add_help=False)
    sub.add_parser("stats", help="print style statistics of corpus files", add_help=False)
    return parser


def _expand(paths: list[str]) -> list[Path]:
    """Expand directories into their sorted `*.jsonl` files."""
    files: list[Path] = []
    for raw in paths or [str(DEFAULT_CORPUS)]:
        p = Path(raw)
        if p.is_dir():
            found = sorted(p.glob("*.jsonl"))
            if not found:
                print(f"warning: no *.jsonl files found in {raw}", file=sys.stderr)
            files.extend(found)
        else:
            files.append(p)
    return files


def _simulate(args: argparse.Namespace, agent: object, entries: list) -> int:
    """Run simulated conversations, print a text summary and optionally save them."""
    from oye.test.conversations import run_conversations, write_conversation_results
    from oye.test.simulate import ScriptedUserSimulator, UserSimulator

    simulator = args.simulator or "fake"
    if simulator == "gemini":
        from oye.test.gemini_user import GeminiUserSimulator

        shared = GeminiUserSimulator()  # raises GeminiConfigError without credentials

        def factory() -> UserSimulator:
            return shared
    else:

        def factory() -> UserSimulator:
            return ScriptedUserSimulator([])

    result = run_conversations(agent, factory, entries, max_turns=args.max_turns)  # type: ignore[arg-type]
    info = result.summary()
    lines = [
        f"conversations: {info['conversations']}",
        f"turns: {info['turns']}",
        f"fallback turns: {info['fallback_turns']}",
        f"fallback_end_rate: {info['fallback_end_rate'] * 100:.1f}%",
    ]
    text = "\n".join(lines) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    if not getattr(args, "no_save", True):
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        out_dir = Path(args.results_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        from oye.test.results import unique_results_path

        path = unique_results_path(out_dir, stamp, args.agent, "-conversations")
        write_conversation_results(result, path, {"agent": args.agent})
        print(f"results saved to {path}", file=sys.stderr)
    return 0


def _run(args: argparse.Namespace) -> int:
    from oye.test.report import render_json, render_markdown, summarize
    from oye.test.runner import load_phrases, run_corpus, select_phrases

    previous = None
    compare_path = getattr(args, "compare", None)
    if compare_path is not None and not args.simulate:
        from oye.test.compare import load_previous

        try:
            previous = load_previous(compare_path)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    try:
        if args.agent != "dialogflow" and (
            args.language is not None or args.environment is not None
        ):
            print(
                "error: --language and --environment only apply to --agent dialogflow",
                file=sys.stderr,
            )
            return 1
        if args.agent != "http" and (args.url is not None or args.timeout is not None):
            print("error: --url and --timeout only apply to --agent http", file=sys.stderr)
            return 1
        if args.agent == "fake":
            from oye.test.fake import FakeAgent

            agent = FakeAgent()
        elif args.agent == "vertex":
            from oye.test.vertex_ai import VertexAIAgent

            agent = VertexAIAgent()  # configured from the environment
        elif args.agent == "http":
            from oye.test.http_agent import HTTPAgent

            kwargs = {} if args.timeout is None else {"timeout": args.timeout}
            agent = HTTPAgent(url=args.url, **kwargs)  # falls back to $OYE_HTTP_URL
        else:
            from oye.test.dialogflow_cx import DialogflowCXAgent

            agent = DialogflowCXAgent(
                language_code=args.language or "es", environment=args.environment
            )
        files = _expand(args.paths)
        if not files:
            print("error: no *.jsonl files to run", file=sys.stderr)
            return 1
        phrases = load_phrases(*files)
        if not args.simulate and args.simulator is not None:
            print("warning: --simulator has no effect without --simulate", file=sys.stderr)
        if args.simulate:
            ignored = []
            if args.format != "markdown":
                ignored.append("--format")
            if args.fail_under is not None:
                ignored.append("--fail-under")
            if getattr(args, "compare", None) is not None:
                ignored.append("--compare")
            for flag in ignored:
                print(f"warning: {flag} is ignored with --simulate", file=sys.stderr)
            return _simulate(args, agent, select_phrases(phrases, args.limit, args.seed))
        run_result = run_corpus(agent, select_phrases(phrases, args.limit, args.seed))
        summary = summarize(run_result)
        from oye.test.results import result_to_dict

        current = [result_to_dict(r) for r in run_result.results]
        comparison = None
        if previous is not None:
            from oye.test.compare import compare_runs

            comparison = compare_runs(previous, current)
        if args.format == "html":
            from oye.test.html_report import render_html

            failures = [r for r in current if r.get("correct") is False]
            report = render_html(summary, failures=failures, comparison=comparison)
        elif args.format == "json":
            report = render_json(summary)
        else:
            report = render_markdown(summary)
        if not report.endswith("\n"):
            report += "\n"
        if args.output:
            Path(args.output).write_text(report, encoding="utf-8")
        else:
            sys.stdout.write(report)
        if comparison is not None and args.format != "html":
            from oye.test.compare import render_comparison

            text = render_comparison(comparison)
            if args.format == "json" and not args.output:
                sys.stderr.write("\n" + text)
            else:
                sys.stdout.write("\n" + text)
        if not getattr(args, "no_save", True):
            from oye.test.results import unique_results_path, write_results

            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
            out_dir = Path(args.results_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            results_path = unique_results_path(out_dir, stamp, args.agent)
            write_results(run_result, results_path, {"agent": args.agent})
            print(f"results saved to {results_path}", file=sys.stderr)
    except (CorpusError, OSError, ValueError, ImportError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    accuracy = summary.overall.intent_accuracy
    if args.fail_under is not None and accuracy < args.fail_under:
        print(
            f"error: intent accuracy {accuracy * 100:.1f}% "
            f"is below --fail-under {args.fail_under * 100:.1f}%",
            file=sys.stderr,
        )
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the `oye` CLI. Returns the process exit code."""
    raw = sys.argv[1:] if argv is None else list(argv)
    if raw and raw[0] == "anonymize":
        from corpus import anonymize as corpus_anonymize

        return corpus_anonymize.main(raw[1:])
    if raw and raw[0] == "stats":
        from corpus import stats as corpus_stats

        return corpus_stats.main(raw[1:])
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
    if args.command in ("run", "test"):
        return _run(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
