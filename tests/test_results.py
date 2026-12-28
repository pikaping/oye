"""Tests for oye.test.results."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from corpus.loader import Entry
from oye import __version__
from oye.test.agent import AgentReply
from oye.test.fake import FakeAgent
from oye.test.results import read_results, result_to_dict, write_results
from oye.test.runner import run_corpus

ENTRIES = [
    Entry(id="t-001", text="ola kiero pizza", intent="order", region="mx", features=("typo",)),
    Entry(id="t-002", text="q tal tio", intent="greet", region="es", features=()),
    Entry(id="t-003", text="nose", intent="order", region="ar", features=("slang",)),
]


def _run():
    agent = FakeAgent(
        {
            "ola kiero pizza": AgentReply(text="ok", intent="order"),
            "q tal tio": AgentReply(text="ok", intent="other"),
        }
    )
    return run_corpus(agent, ENTRIES)


def test_header(tmp_path: Path) -> None:
    path = tmp_path / "out.jsonl"
    write_results(_run(), path, {"agent": "fake"})
    header, _ = read_results(path)
    assert header["oye_version"] == __version__
    assert header["agent"] == "fake"
    assert header["phrases"] == 3
    ts = datetime.fromisoformat(header["timestamp"])
    assert ts.utcoffset() == timedelta(0)


def test_round_trip(tmp_path: Path) -> None:
    run = _run()
    path = tmp_path / "out.jsonl"
    write_results(run, path, {"agent": "fake"})
    _, rows = read_results(path)
    assert rows == [result_to_dict(r) for r in run.results]
    assert [r["id"] for r in rows] == ["t-001", "t-002", "t-003"]
    assert [r["correct"] for r in rows] == [True, False, False]
    assert [r["fallback"] for r in rows] == [False, False, True]
    assert rows[0]["features"] == ["typo"]
    assert rows[2]["actual_intent"] is None
    assert rows[0]["expected_intent"] == "order"


def test_keeps_text_exactly(tmp_path: Path) -> None:
    path = tmp_path / "out.jsonl"
    write_results(_run(), path, {})
    assert "ola kiero pizza" in path.read_text(encoding="utf-8")
    assert read_results(path)[0]["agent"] == ""


def test_read_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        read_results(path)


def test_read_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text('{"a": 1}\nnot json\n', encoding="utf-8")
    with pytest.raises(ValueError, match=":2:"):
        read_results(path)


def test_unique_results_path_avoids_existing(tmp_path):
    from oye.test.results import unique_results_path

    first = unique_results_path(tmp_path, "20260101T000000Z", "fake")
    assert first.name == "20260101T000000Z-fake.jsonl"
    first.write_text("x", encoding="utf-8")
    second = unique_results_path(tmp_path, "20260101T000000Z", "fake")
    assert second != first and second.name == "20260101T000000Z-fake-2.jsonl"
    second.write_text("x", encoding="utf-8")
    assert unique_results_path(tmp_path, "20260101T000000Z", "fake").name.endswith("-3.jsonl")
    assert unique_results_path(tmp_path, "20260101T000000Z", "fake", "-conversations").name == (
        "20260101T000000Z-fake-conversations.jsonl"
    )
