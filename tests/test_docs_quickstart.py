"""The quickstart must exist, be linked, cite real commands and be English."""

import re
from pathlib import Path

from oye.cli import build_parser

from tests.test_docs_english import _looks_spanish, _prose

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "quickstart.md"


def _subparsers() -> dict:
    parser = build_parser()
    for action in parser._actions:
        if hasattr(action, "choices") and isinstance(action.choices, dict):
            return action.choices
    raise AssertionError("no subparsers")


def _flags(sub) -> set[str]:
    return {opt for a in sub._actions for opt in a.option_strings}


def _commands(text: str) -> list[tuple[str, str]]:
    """Return (subcommand, full line) for each `oye <sub>` line in code blocks."""
    out = []
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        for line in block.splitlines():
            m = re.match(r"oye ([a-z][a-z-]*)\b", line.strip())
            if m:
                out.append((m.group(1), line))
    return out


def test_quickstart_exists() -> None:
    assert DOC.is_file()
    assert DOC.read_text(encoding="utf-8").startswith("# Quickstart")


def test_quickstart_is_linked() -> None:
    assert "(quickstart.md)" in (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    assert "docs/quickstart.md" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_cited_subcommands_exist() -> None:
    text = DOC.read_text(encoding="utf-8")
    subs = set(_subparsers())
    cmds = _commands(text)
    assert cmds
    assert {c for c, _ in cmds} <= subs
    cited = set(re.findall(r"`oye ([a-z][a-z-]*)`", text))
    assert cited <= subs, cited - subs


def test_cited_flags_exist() -> None:
    subs = _subparsers()
    for name, line in _commands(DOC.read_text(encoding="utf-8")):
        for flag in re.findall(r"--[a-z][a-z-]*", line):
            if flag == "--version":
                continue
            assert flag in _flags(subs[name]), (name, flag)


def test_relative_links_resolve() -> None:
    text = DOC.read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)#\s]+)\)", text)
    assert targets
    for target in targets:
        if re.match(r"[a-z]+://", target):
            continue
        assert (DOC.parent / target).exists(), target


def test_quickstart_has_no_cost_figures() -> None:
    assert not re.search(r"\$\d|€|\bUSD\b", DOC.read_text(encoding="utf-8"))


def test_quickstart_is_english() -> None:
    for line in _prose(DOC.read_text(encoding="utf-8")):
        assert not _looks_spanish(line), f"Spanish-looking text: {line!r}"
