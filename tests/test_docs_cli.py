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
    subs = set(_subparsers())
    cited = set(re.findall(r"oye ([a-z][a-z-]*)\b", text))
    # "oye command" is prose, not a subcommand; "oye <version>" does not match.
    cited -= {"command", "corpus"}
    assert cited <= subs, cited - subs


def test_every_subcommand_has_a_section() -> None:
    text = DOC.read_text(encoding="utf-8")
    for name in _subparsers():
        assert f"## `oye {name}`" in text, name


def test_version_flag_documented() -> None:
    assert "oye --version" in DOC.read_text(encoding="utf-8")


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
    for name, sub in _subparsers().items():
        section = text.split(f"## `oye {name}`")[1].split("\n## ")[0]
        for flag in _flags(sub) - {"-h", "--help"}:
            assert f"`{flag}" in section, (name, flag)


def test_dialogflow_doc_links_cli_doc() -> None:
    text = (ROOT / "docs" / "dialogflow-cx.md").read_text(encoding="utf-8")
    assert "cli.md" in text


def test_doc_documents_simulate_warnings_and_result_suffix() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "ignored" in text
    assert "`--format`, `--fail-under` and `--compare`" in text
    assert "stderr" in text
    assert "`--simulator` without `--simulate`" in text
    assert "`-N` suffix" in text
    multiturn = (ROOT / "docs" / "multiturn.md").read_text(encoding="utf-8")
    assert "`-N` suffix" in multiturn
    assert "`--simulator` without `--simulate`" in multiturn


def test_doc_mentions_corpus_stats_module() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "python -m corpus.stats" in text
    assert "corpus.stats" in text.split("## `oye stats`")[1].split("\n## ")[0]


def test_doc_mentions_html_format() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "{markdown,json,html}" in text
    assert "html-report.md" in text
    assert (ROOT / "docs" / "html-report.md").exists()
