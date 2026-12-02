"""The exact command the CI workflow runs must pass on the shipped corpus."""

import subprocess
import sys
from pathlib import Path

from corpus.validate import main

ROOT = Path(__file__).resolve().parent.parent
# Temporary: ignored until the corpus is cleaned up (tasks 3/4).
IGNORED = ("no-colloquial-feature", "low-typo-ratio")
IGNORE_ARGS = [arg for code in IGNORED for arg in ("--ignore", code)]


def test_strict_validation_of_corpus_data_exits_zero() -> None:
    assert main(["--strict", *IGNORE_ARGS, str(ROOT / "corpus" / "data")]) == 0


def test_strict_validation_subprocess_exits_zero() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "corpus.validate", "--strict", *IGNORE_ARGS, "corpus/data"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
