"""Tests for `oye run --agent http` (local server on 127.0.0.1, no external network)."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from oye.cli import main


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        json.loads(self.rfile.read(length))
        body = json.dumps(
            {"text": "tu saldo", "intent": "check_balance", "confidence": 0.9}
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        pass


@pytest.fixture
def server_url():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/chat"
    server.shutdown()
    server.server_close()


def _corpus(tmp_path):
    entry = {
        "id": "oye-9000",
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(entry) + "\n", encoding="utf-8")
    return f


def test_http_agent_with_url_flag(tmp_path, server_url, capsys):
    f = _corpus(tmp_path)
    args = ["run", "--agent", "http", "--url", server_url, "--timeout", "5", str(f)]
    assert main([*args, "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["overall"]["total"] == 1
    assert report["overall"]["intent_accuracy"] == 1.0


def test_http_agent_url_from_env(tmp_path, server_url, monkeypatch, capsys):
    monkeypatch.setenv("OYE_HTTP_URL", server_url)
    f = _corpus(tmp_path)
    assert main(["run", "--agent", "http", str(f)]) == 0
    assert capsys.readouterr().out.strip()


def test_http_agent_missing_url_errors(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("OYE_HTTP_URL", raising=False)
    f = _corpus(tmp_path)
    assert main(["run", "--agent", "http", str(f)]) == 1
    err = capsys.readouterr().err
    assert "OYE_HTTP_URL" in err
    assert "Traceback" not in err


def test_http_rejects_language_and_environment(tmp_path, capsys):
    f = _corpus(tmp_path)
    assert main(["run", "--agent", "http", "--url", "http://x", str(f), "--language", "en"]) == 1
    assert "only apply to --agent dialogflow" in capsys.readouterr().err


def test_url_rejected_for_other_agents(tmp_path, capsys):
    f = _corpus(tmp_path)
    assert main(["run", "--agent", "fake", "--url", "http://x", str(f)]) == 1
    assert "only apply to --agent http" in capsys.readouterr().err


def test_invalid_timeout_rejected(tmp_path):
    f = _corpus(tmp_path)
    with pytest.raises(SystemExit):
        main(["run", "--agent", "http", "--timeout", "0", str(f)])
