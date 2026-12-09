"""The CLI doc must exist and only cite commands and flags the parser has."""

import re
from pathlib import Path

from oye.cli import build_parser

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "cli.md"


def _subparsers() -> dict:
    parser = build_parser()
    for action in parser._actions:
        if hasattr(action, "choices") and isinstance(action.choices, dict):
            return action.choices
    raise AssertionError("no subparsers")


def _flags(sub) -> set[str]:
    return {opt for a in sub._actions for opt in a.option_strings}


def test_doc_mentions_install_and_env_vars() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "pip install -e ." in text
    assert "oye[dialogflow]" in text
    assert "dialogflow-cx.md" in text
    for name in (
        "GOOGLE_CLOUD_PROJECT",
        "DIALOGFLOW_CX_LOCATION",
        "DIALOGFLOW_CX_AGENT_ID",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ):
        assert name in text


def test_doc_has_no_cost_figures() -> None:
    assert not re.search(r"[$€]|\bUSD\b", DOC.read_text(encoding="utf-8"))


def test_cited_commands_exist() -> None:
    text = DOC.read_text(encoding="utf-8")
    subs = _subparsers()
    cited = set(re.findall(r"`?oye (validate|run)\b", text))
    assert cited == {"validate", "run"}
    assert cited <= set(subs)


def test_cited_flags_exist_in_parser() -> None:
    text = DOC.read_text(encoding="utf-8")
    subs = _subparsers()
    for name in ("validate", "run"):
        section = text.split(f"## `oye {name}`")[1].split("\n## ")[0]
        cited = set(re.findall(r"--[a-z][a-z-]*", section))
        assert cited, name
        assert cited <= _flags(subs[name]), (name, cited - _flags(subs[name]))


def test_every_parser_flag_is_documented() -> None:
    text = DOC.read_text(encoding="utf-8")
    for sub in _subparsers().values():
        for flag in _flags(sub) - {"-h", "--help"}:
            assert flag in text


def test_dialogflow_doc_links_cli_doc() -> None:
    text = (ROOT / "docs" / "dialogflow-cx.md").read_text(encoding="utf-8")
    assert "cli.md" in text
