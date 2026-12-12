"""Tests for the ``possible-pii`` check in corpus.validate."""

from __future__ import annotations

import json
from pathlib import Path

from corpus.validate import main, validate_paths


def _write(tmp_path: Path, text: str) -> Path:
    entry = {
        "id": "oye-0001",
        "text": text,
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }
    path = tmp_path / "t.jsonl"
    path.write_text(json.dumps(entry, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def test_phone_is_flagged_as_error(tmp_path: Path) -> None:
    path = _write(tmp_path, "oye llamame al 612 345 678 xfa")
    issues = [i for i in validate_paths([path]) if i.code == "possible-pii"]
    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "612" not in issues[0].message
    assert main([str(path)]) == 1


def test_ignore_allows_pii(tmp_path: Path) -> None:
    path = _write(tmp_path, "oye llamame al 612 345 678 xfa")
    assert main([str(path), "--ignore", "possible-pii"]) == 0


def test_placeholders_are_not_pii(tmp_path: Path) -> None:
    path = _write(
        tmp_path, "mi mail es <EMAIL> y mi tel <TELEFONO> <DNI> <IBAN> <TARJETA> <DIRECCION> <NOMBRE>"
    )
    assert [i for i in validate_paths([path]) if i.code == "possible-pii"] == []
    assert main([str(path)]) == 0
