"""The `--version` flag prints `oye <version>` and exits 0."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

import oye
from oye.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_main_version_prints_and_exits(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"oye {oye.__version__}"


def test_module_version_subprocess() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "oye", "--version"],
        capture_output=True, text=True, cwd=ROOT, check=False,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == f"oye {oye.__version__}"


def test_version_is_single_sourced_in_pyproject() -> None:
    import tomllib

    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" in data["project"]["dynamic"]
    assert data["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "oye.__version__"}


def test_version_wins_over_subcommand(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version", "validate"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"oye {oye.__version__}"
