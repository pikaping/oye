import json

import pytest

from oye.cli import main

TXT = "# comment dni 12345678Z\nescribe a juan@example.com xfa\nhola q tal\n"


def test_txt_stdout_keeps_original(tmp_path, capsys):
    f = tmp_path / "a.txt"
    f.write_text(TXT, encoding="utf-8")
    assert main(["anonymize", str(f)]) == 0
    cap = capsys.readouterr()
    assert cap.out == "# comment dni 12345678Z\nescribe a <EMAIL> xfa\nhola q tal\n"
    assert "juan@example.com" not in cap.err
    assert "EMAIL" in cap.err
    assert f.read_text(encoding="utf-8") == TXT


def test_jsonl_output(tmp_path):
    f = tmp_path / "a.jsonl"
    rec = {"id": "x1", "text": "llamame al 612345678 xfa", "intent": "i"}
    f.write_text(json.dumps(rec) + "\n\n", encoding="utf-8")
    out = tmp_path / "o.jsonl"
    assert main(["anonymize", str(f), "--output", str(out)]) == 0
    lines = out.read_text(encoding="utf-8").split("\n")
    got = json.loads(lines[0])
    assert got["text"] == "llamame al <TELEFONO> xfa"
    assert got["id"] == "x1" and lines[1:] == ["", ""]
    assert "612345678" in f.read_text(encoding="utf-8")


def test_check_codes(tmp_path, capsys):
    dirty = tmp_path / "d.txt"
    dirty.write_text("mi mail es a@b.com\n", encoding="utf-8")
    clean = tmp_path / "c.txt"
    clean.write_text("ey q tal\n", encoding="utf-8")
    assert main(["anonymize", str(dirty), "--check"]) == 1
    assert capsys.readouterr().out == ""
    assert main(["anonymize", str(clean), "--check"]) == 0


def test_names(tmp_path, capsys):
    f = tmp_path / "n.txt"
    f.write_text("soy Marta y quiero saldo\n", encoding="utf-8")
    assert main(["anonymize", str(f), "--names", "marta,pepe"]) == 0
    assert capsys.readouterr().out == "soy <NOMBRE> y quiero saldo\n"


def test_unsupported_and_missing(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("x", encoding="utf-8")
    assert main(["anonymize", str(f)]) == 2
    assert main(["anonymize", str(tmp_path / "no.txt")]) == 2


def test_help(capsys):
    with pytest.raises(SystemExit) as e:
        main(["anonymize", "--help"])
    assert e.value.code == 0
    assert "--check" in capsys.readouterr().out
