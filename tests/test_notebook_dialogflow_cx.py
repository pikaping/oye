"""Checks for the Dialogflow CX notebook: valid, clean and runnable offline."""

from __future__ import annotations

import json
import re
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "notebooks" / "oye_corpus_dialogflow_cx.ipynb"

DIALOGFLOW_ENV = (
    "GOOGLE_CLOUD_PROJECT",
    "DIALOGFLOW_CX_LOCATION",
    "DIALOGFLOW_CX_AGENT_ID",
    "GOOGLE_APPLICATION_CREDENTIALS",
)


def _load() -> dict:
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def test_valid_nbformat_4() -> None:
    nb = _load()
    assert nb["nbformat"] == 4
    assert isinstance(nb["nbformat_minor"], int)
    assert isinstance(nb["metadata"], dict)
    assert nb["cells"]
    for cell in nb["cells"]:
        assert cell["cell_type"] in {"markdown", "code"}
        assert isinstance(cell["metadata"], dict)
        assert isinstance(cell["source"], (list, str))
        if cell["cell_type"] == "code":
            assert "outputs" in cell and "execution_count" in cell


def test_no_outputs_saved() -> None:
    for cell in _load()["cells"]:
        if cell["cell_type"] == "code":
            assert cell["outputs"] == []
            assert cell["execution_count"] is None


def test_no_secrets() -> None:
    raw = NOTEBOOK.read_text(encoding="utf-8")
    patterns = [
        r"AIza[0-9A-Za-z_\-]{20,}",
        r"ghp_[0-9A-Za-z]{20,}",
        r"sk-[0-9A-Za-z]{20,}",
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
        r'"private_key"',
        r"ya29\.[0-9A-Za-z_\-]+",
    ]
    for pattern in patterns:
        assert not re.search(pattern, raw), pattern


def _run_notebook() -> dict:
    namespace: dict = {"__name__": "__notebook__"}
    for cell in _load()["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        if source.lstrip().startswith(("%", "!")):
            continue
        exec(compile(source, str(NOTEBOOK), "exec"), namespace)
    return namespace


def test_code_cells_run_offline_with_fake_agent(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for name in DIALOGFLOW_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(ROOT)

    namespace = _run_notebook()

    from oye.test.fake import FakeAgent

    assert isinstance(namespace["agent"], FakeAgent)
    assert len(namespace["run"]) == len(namespace["phrases"]) > 0
    assert "Oye Test results" in namespace["report"]
    capsys.readouterr()


@pytest.mark.parametrize("missing", DIALOGFLOW_ENV)
def test_partial_env_still_uses_fake_agent(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], missing: str
) -> None:
    for name in DIALOGFLOW_ENV:
        monkeypatch.setenv(name, "x")
    monkeypatch.delenv(missing)
    monkeypatch.chdir(ROOT)

    namespace = _run_notebook()

    from oye.test.fake import FakeAgent

    assert isinstance(namespace["agent"], FakeAgent)
    capsys.readouterr()


def test_full_env_selects_dialogflow_agent_with_mocked_sdk(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[dict] = []

    class FakeSessionsClient:
        def __init__(self, client_options: dict | None = None) -> None:
            self.options = client_options

        def session_path(self, project: str, location: str, agent: str, sid: str) -> str:
            return f"projects/{project}/locations/{location}/agents/{agent}/sessions/{sid}"

        def detect_intent(self, request: dict) -> SimpleNamespace:
            calls.append(request)
            return SimpleNamespace(
                query_result=SimpleNamespace(
                    response_messages=[],
                    match=SimpleNamespace(
                        match_type=SimpleNamespace(name="NO_MATCH"),
                        intent=None,
                        confidence=0.0,
                    ),
                )
            )

    sdk = types.ModuleType("google.cloud.dialogflowcx_v3")
    sdk.SessionsClient = FakeSessionsClient  # type: ignore[attr-defined]
    cloud = types.ModuleType("google.cloud")
    cloud.dialogflowcx_v3 = sdk  # type: ignore[attr-defined]
    google = types.ModuleType("google")
    google.cloud = cloud  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.dialogflowcx_v3", sdk)

    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "proj-test")
    monkeypatch.setenv("DIALOGFLOW_CX_LOCATION", "europe-west1")
    monkeypatch.setenv("DIALOGFLOW_CX_AGENT_ID", "agent-test")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", "/nonexistent/key.json")
    monkeypatch.chdir(ROOT)

    namespace = _run_notebook()

    from oye.test.dialogflow_cx import DialogflowCXAgent

    agent = namespace["agent"]
    assert isinstance(agent, DialogflowCXAgent)
    assert isinstance(agent._client, FakeSessionsClient)
    assert agent._client.options == {"api_endpoint": "europe-west1-dialogflow.googleapis.com"}
    assert len(calls) == len(namespace["phrases"]) > 0
    assert namespace["run"].fallback_count == len(namespace["phrases"])
    capsys.readouterr()
