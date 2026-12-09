"""Tests for the `oye validate` subcommand."""

import json
import tomllib
from pathlib import Path

from oye.cli import main

ROOT = Path(__file__).resolve().parent.parent


def _entry(**over):
    e = {
        "id": "oye-9001",
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }
    e.update(over)
    return e


def test_valid_file_exits_zero(tmp_path):
    f = tmp_path / "ok.jsonl"
    f.write_text(json.dumps(_entry()) + "\n", encoding="utf-8")
    assert main(["validate", str(f)]) == 0


def test_invalid_file_exits_one(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text("not json\n", encoding="utf-8")
    assert main(["validate", str(f)]) == 1


def test_default_path_validates_corpus():
    assert main(["validate"]) == 0


def test_no_command_returns_two(capsys):
    assert main([]) == 2
    assert "validate" in capsys.readouterr().out


def test_pyproject_declares_script():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["scripts"]["oye"] == "oye.cli:main"
