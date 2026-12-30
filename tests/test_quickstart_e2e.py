"""Run the exact command sequence of docs/quickstart.md through ``oye.cli.main``.

Offline: fake agent, corpus in ``tmp_path``, no network, no credentials.
"""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

import pytest

from oye.cli import main

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "quickstart.md"

ENTRIES = [
    ("ey q pasta me queda en la cuenta xfa", "check_balance", "es-ES", ["slang", "typo"]),
    ("oye cuanta lana tengo en la tarjeta?", "check_balance", "es-MX", ["slang", "typo"]),
    ("decime cuanta plata me queda, che", "check_balance", "es-AR", ["slang", "typo"]),
    ("bloqueame la tarjeta ya wey", "block_card", "es-MX", ["slang"]),
    ("kiero bloquear la tarjeta q la perdi", "block_card", "es-ES", ["slang", "typo"]),
    ("che me clavaron un cargo q no es mio", "report_fraud", "es-AR", ["slang", "typo"]),
]


@pytest.fixture
def corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data = tmp_path / "corpus" / "data"
    data.mkdir(parents=True)
    lines = [
        json.dumps(
            {
                "id": f"oye-{i:04d}",
                "text": text,
                "intent": intent,
                "region": region,
                "features": features,
                "synthetic": True,
            },
            ensure_ascii=False,
        )
        for i, (text, intent, region, features) in enumerate(ENTRIES, start=1)
    ]
    (data / "oye-es-001.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return data


def _doc_commands() -> list[list[str]]:
    text = DOC.read_text(encoding="utf-8")
    cmds = []
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        for line in block.splitlines():
            if line.startswith("oye "):
                cmds.append(shlex.split(line)[1:])
    return cmds


def _with_corpus(argv: list[str], corpus: Path) -> list[str]:
    """Insert the tmp corpus path as the positional path of corpus commands."""
    if argv[0] in ("validate", "stats", "run", "test"):
        return [argv[0], str(corpus), *argv[1:]]
    return argv


def test_quickstart_sequence(corpus: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cmds = _doc_commands()
    assert cmds, "no oye commands found in quickstart"
    results_dir = corpus.parent.parent / "oye-results"
    for argv in cmds:
        if "<earlier-file>" in " ".join(argv):
            saved = sorted(results_dir.glob("*.jsonl"))
            assert saved, "oye test did not save results"
            argv = [str(saved[0]) if a.endswith("<earlier-file>.jsonl") else a for a in argv]
        argv = _with_corpus(argv, corpus)
        if argv == ["--version"]:
            with pytest.raises(SystemExit) as exc:
                main(argv)
            assert exc.value.code == 0
            assert "oye" in capsys.readouterr().out.lower()
            continue
        code = main(argv)
        out = capsys.readouterr()
        if "--fail-under" in argv:
            assert code == 1, argv  # fake agent has 0% accuracy
            assert "--fail-under" in out.err
        else:
            assert code == 0, (argv, out.err)


def test_quickstart_outputs(corpus: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", str(corpus)]) == 0
    assert "0 error(s), 0 warning(s)" in capsys.readouterr().out

    assert main(["stats", str(corpus)]) == 0
    assert capsys.readouterr().out.strip()

    assert main(["run", "--agent", "fake", str(corpus)]) == 0
    md = capsys.readouterr().out
    assert "100" in md and "region" in md.lower()

    out_dir = corpus.parent.parent
    assert main(["run", "--agent", "fake", str(corpus), "--format", "html", "--output", "report.html"]) == 0
    assert "<html" in (out_dir / "report.html").read_text(encoding="utf-8").lower()
    assert main(["run", "--agent", "fake", str(corpus), "--format", "json", "--output", "report.json"]) == 0
    report = json.loads((out_dir / "report.json").read_text(encoding="utf-8"))
    assert report["overall"]["total"] == len(ENTRIES)

    # The report is written even when --fail-under fails.
    assert main(["run", "--agent", "fake", str(corpus), "--fail-under", "0.8", "--output", "r2.md"]) == 1
    assert (out_dir / "r2.md").exists()
    assert main(["run", "--agent", "fake", str(corpus), "--fail-under", "0"]) == 0
