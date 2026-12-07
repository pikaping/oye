"""Command line: ``python -m oye.generate --generator fake --input in.jsonl --output out.jsonl``."""

from __future__ import annotations

import argparse
import sys

from corpus.loader import CorpusError, load_corpus
from oye.generate.base import FakeVariantGenerator, VariantGenerator
from oye.generate.batch import BatchQualityError, generate_batch
from oye.generate.entries import write_jsonl


def _build_generator(name: str) -> VariantGenerator:
    if name == "fake":
        return FakeVariantGenerator()
    from oye.generate.gemini import GeminiVariantGenerator  # only built on request

    return GeminiVariantGenerator()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="oye.generate", description="Generate synthetic corpus variants."
    )
    parser.add_argument("--generator", choices=("fake", "gemini"), default="fake")
    parser.add_argument("--input", required=True, help="source corpus JSONL")
    parser.add_argument("--output", required=True, help="JSONL file for the new entries")
    parser.add_argument("--per-entry", type=int, default=4)
    args = parser.parse_args(argv)
    try:
        entries = load_corpus(args.input)
        generator = _build_generator(args.generator)
        batch = generate_batch(entries, generator, args.per_entry)
    except (CorpusError, BatchQualityError, RuntimeError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    write_jsonl(batch, args.output)
    print(f"wrote {len(batch)} entries to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
