"""End-to-end tests: generate CLI output must pass `oye validate`. No network."""

import json
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock

import pytest

from corpus.loader import Entry, load_corpus
from oye.cli import main as oye_main
from oye.generate.__main__ import main as generate_main
from oye.generate.entries import write_jsonl

SRC = [
    Entry("oye-0001", "Me puedes decir mi saldo, por favor", "balance", "es-MX", ("slang",)),
    Entry("oye-0002", "Qué lío con la tarjeta", "card", "es-ES", ("slang",)),
]

# Colloquial (abbreviation "xfa") and with typos (lowercase, no opening marks).
GEMINI_ANSWER = json.dumps(
    [
        "me puedes decir cuanto tengo xfa",
        "dime el zaldo xfa",
        "necesito ver mi cuenta xfa",
        "muestrame los movimientos xfa",
    ]
)


def _source(tmp_path: Path) -> Path:
    path = tmp_path / "in.jsonl"
    write_jsonl(SRC, path)
    return path


def _assert_valid_synthetic(out: Path) -> None:
    entries = load_corpus(out)
    assert entries
    assert all(e.synthetic and e.features for e in entries)
    assert 3 * sum("typo" in e.features for e in entries) >= len(entries)
    assert oye_main(["validate", str(out)]) == 0


def test_fake_generator_output_passes_validate(tmp_path: Path) -> None:
    out = tmp_path / "out.jsonl"
    rc = generate_main(
        ["--generator", "fake", "--input", str(_source(tmp_path)), "--output", str(out)]
    )
    assert rc == 0
    _assert_valid_synthetic(out)


def test_gemini_generator_with_mocked_sdk_passes_validate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    genai = MagicMock()
    genai.Client.return_value.models.generate_content.return_value.text = GEMINI_ANSWER
    google = ModuleType("google")
    google.genai = genai  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    out = tmp_path / "out.jsonl"
    rc = generate_main(
        [
            "--generator",
            "gemini",
            "--input",
            str(_source(tmp_path)),
            "--output",
            str(out),
            "--per-entry",
            "4",
        ]
    )
    assert rc == 0
    genai.Client.assert_called_once_with(api_key="test-key")
    _assert_valid_synthetic(out)


def test_gemini_generator_without_key_fails_clearly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    out = tmp_path / "out.jsonl"
    rc = generate_main(
        ["--generator", "gemini", "--input", str(_source(tmp_path)), "--output", str(out)]
    )
    assert rc == 1
    err = capsys.readouterr().err
    assert "GEMINI_API_KEY" in err
    assert not out.exists()
