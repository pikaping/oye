"""Tests for DialogflowCXAgent with a simulated SDK (no network, no credentials)."""

import builtins
from types import SimpleNamespace as NS

import pytest

from oye.test.agent import Agent
from oye.test.dialogflow_cx import DialogflowCXAgent, DialogflowCXConfigError

FULL_ENV = {
    "GOOGLE_CLOUD_PROJECT": "p",
    "DIALOGFLOW_CX_LOCATION": "global",
    "DIALOGFLOW_CX_AGENT_ID": "a",
    "GOOGLE_APPLICATION_CREDENTIALS": "/tmp/key.json",
}


class FakeClient:
    def __init__(self, result):
        self.result = result
        self.requests = []

    def session_path(self, project, location, agent, session):
        return f"projects/{project}/locations/{location}/agents/{agent}/sessions/{session}"

    def detect_intent(self, request):
        self.requests.append(request)
        return NS(query_result=self.result)


def _result(match_type, intent="saludo", confidence=0.9, texts=("hola",)):
    return NS(
        response_messages=[NS(text=NS(text=list(texts)))],
        match=NS(
            match_type=match_type,
            intent=NS(display_name=intent),
            confidence=confidence,
        ),
    )


def _agent(result):
    client = FakeClient(result)
    return DialogflowCXAgent(env=FULL_ENV, client=client), client


def test_implements_agent():
    agent, _ = _agent(_result("INTENT"))
    assert isinstance(agent, Agent)


def test_missing_config_lists_variables():
    with pytest.raises(DialogflowCXConfigError) as err:
        DialogflowCXAgent(env={})
    msg = str(err.value)
    for name in FULL_ENV:
        if name != "GOOGLE_APPLICATION_CREDENTIALS":
            assert name in msg
    assert "GOOGLE_APPLICATION_CREDENTIALS" not in msg


def test_missing_credentials_falls_back_to_adc(monkeypatch):
    created: list = []
    _install_fake_sdk(monkeypatch, created)
    _install_fake_auth(monkeypatch, creds="adc-creds")
    env = {k: v for k, v in FULL_ENV.items() if k != "GOOGLE_APPLICATION_CREDENTIALS"}
    DialogflowCXAgent(env=env)
    assert created[0] == {"client_options": {}, "credentials": "adc-creds"}


def test_adc_failure_explains_setup(monkeypatch):
    _install_fake_sdk(monkeypatch, [])
    _install_fake_auth(monkeypatch, fail=True)
    env = {k: v for k, v in FULL_ENV.items() if k != "GOOGLE_APPLICATION_CREDENTIALS"}
    with pytest.raises(DialogflowCXConfigError) as err:
        DialogflowCXAgent(env=env)
    msg = str(err.value)
    assert "GOOGLE_APPLICATION_CREDENTIALS" in msg
    assert "gcloud auth application-default login" in msg


def test_sdk_not_installed(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name.startswith("google"):
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(DialogflowCXConfigError, match=r"oye\[dialogflow\]"):
        DialogflowCXAgent(env=FULL_ENV)


def test_maps_matched_intent():
    agent, client = _agent(_result("INTENT", "saludo", 0.87, ("hola", "qué tal")))
    reply = agent.reply("buenas", "s1")
    assert reply.intent == "saludo"
    assert reply.confidence == 0.87
    assert reply.fallback is False
    assert reply.text == "hola qué tal"
    req = client.requests[0]
    assert req["session"].endswith("/agents/a/sessions/s1")
    assert req["query_input"]["text"]["text"] == "buenas"


def test_no_match_is_fallback():
    agent, _ = _agent(_result(NS(name="NO_MATCH"), "Default Fallback", 0.0))
    reply = agent.reply("asdf", "s1")
    assert reply.fallback is True
    assert reply.intent is None


def test_no_input_is_fallback():
    agent, _ = _agent(_result(NS(name="NO_INPUT"), "x", 0.3))
    reply = agent.reply("", "s1")
    assert reply.fallback is True
    assert reply.intent is None


def test_no_match_object_is_fallback():
    agent, _ = _agent(NS(response_messages=[], match=None))
    reply = agent.reply("kk", "s1")
    assert reply.fallback is True
    assert reply.text == ""
    assert reply.confidence == 0.0


def test_enum_like_match_type_maps_intent():
    agent, _ = _agent(_result(NS(name="INTENT"), "pedir_cita", 0.55, ("vale",)))
    reply = agent.reply("kiero cita pa mañana", "s2")
    assert (reply.intent, reply.confidence, reply.fallback) == ("pedir_cita", 0.55, False)


def test_multiple_messages_joined():
    result = NS(
        response_messages=[NS(text=NS(text=["uno", "dos"])), NS(text=None), NS(text=NS(text=["tres"]))],
        match=NS(match_type="INTENT", intent=NS(display_name="i"), confidence=0.5),
    )
    agent, _ = _agent(result)
    assert agent.reply("ey", "s").text == "uno dos tres"


def test_injected_client_needs_no_credentials():
    env = {k: v for k, v in FULL_ENV.items() if k != "GOOGLE_APPLICATION_CREDENTIALS"}
    agent = DialogflowCXAgent(env=env, client=FakeClient(_result("INTENT")))
    assert agent.reply("hla", "s").intent == "saludo"


def test_missing_only_lists_absent_variables():
    env = dict(FULL_ENV)
    del env["DIALOGFLOW_CX_AGENT_ID"]
    with pytest.raises(DialogflowCXConfigError) as err:
        DialogflowCXAgent(env=env)
    msg = str(err.value)
    assert "DIALOGFLOW_CX_AGENT_ID" in msg
    assert "Set these environment variables: DIALOGFLOW_CX_AGENT_ID." in msg


def test_explicit_args_override_env():
    client = FakeClient(_result("INTENT"))
    agent = DialogflowCXAgent(project="px", location="eu", agent_id="ax", client=client, env={})
    agent.reply("q", "s9")
    assert client.requests[0]["session"].startswith("projects/px/locations/eu/agents/ax/")


def test_module_imports_without_sdk(monkeypatch):
    import importlib
    import sys

    # A None entry in sys.modules makes any import of the SDK raise ImportError.
    monkeypatch.setitem(sys.modules, "google.cloud.dialogflowcx_v3", None)
    mod = importlib.import_module("oye.test.dialogflow_cx")
    assert mod.DialogflowCXAgent is not None


def _install_fake_sdk(monkeypatch, created):
    import sys
    import types

    class SessionsClient:
        def __init__(self, client_options=None, **kwargs):
            created.append(client_options if not kwargs else {"client_options": client_options, **kwargs})

    mod = types.ModuleType("google.cloud.dialogflowcx_v3")
    mod.SessionsClient = SessionsClient
    google = types.ModuleType("google")
    cloud = types.ModuleType("google.cloud")
    cloud.dialogflowcx_v3 = mod
    google.cloud = cloud
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.dialogflowcx_v3", mod)


def _install_fake_auth(monkeypatch, creds=None, fail=False):
    import sys
    import types

    class DefaultCredentialsError(Exception):
        pass

    auth = types.ModuleType("google.auth")
    exceptions = types.ModuleType("google.auth.exceptions")
    exceptions.DefaultCredentialsError = DefaultCredentialsError

    def default():
        if fail:
            raise DefaultCredentialsError("none")
        return creds, "proj"

    auth.default = default
    auth.exceptions = exceptions
    monkeypatch.setattr(sys.modules["google"], "auth", auth, raising=False)
    monkeypatch.setitem(sys.modules, "google.auth", auth)
    monkeypatch.setitem(sys.modules, "google.auth.exceptions", exceptions)


def test_builds_sdk_client_global_and_regional(monkeypatch):
    created: list = []
    _install_fake_sdk(monkeypatch, created)
    DialogflowCXAgent(env=FULL_ENV)
    DialogflowCXAgent(env={**FULL_ENV, "DIALOGFLOW_CX_LOCATION": "europe-west1"})
    assert created[0] == {}
    assert created[1] == {"api_endpoint": "europe-west1-dialogflow.googleapis.com"}


# --- error handling and retries ---

def _flaky_client(errors, result=None):
    result = result or _result("INTENT")

    class Flaky(FakeClient):
        def __init__(self):
            super().__init__(result)
            self.calls = 0

        def detect_intent(self, request):
            self.calls += 1
            if self.calls <= len(errors):
                raise errors[self.calls - 1]
            return super().detect_intent(request=request)

    return Flaky()


def _make_exc(name):
    return type(name, (Exception,), {})("boom")


def test_transient_error_is_retried():
    from oye.test.dialogflow_cx import DialogflowCXAgent

    sleeps: list[float] = []
    client = _flaky_client([_make_exc("ServiceUnavailable"), _make_exc("DeadlineExceeded")])
    agent = DialogflowCXAgent(env=FULL_ENV, client=client, sleep=sleeps.append)
    assert agent.reply("hola", "s1").intent == "saludo"
    assert client.calls == 3
    assert len(sleeps) == 2


def test_transient_error_exhausts_retries():
    from oye.test.dialogflow_cx import DialogflowCXAgent, DialogflowCXError

    client = _flaky_client([_make_exc("ResourceExhausted")] * 5)
    agent = DialogflowCXAgent(env=FULL_ENV, client=client, retries=1, sleep=lambda s: None)
    with pytest.raises(DialogflowCXError, match="ResourceExhausted"):
        agent.reply("hola", "s1")
    assert client.calls == 2


def test_zero_retries_fails_first_time():
    from oye.test.dialogflow_cx import DialogflowCXAgent, DialogflowCXError

    client = _flaky_client([_make_exc("ServiceUnavailable")])
    agent = DialogflowCXAgent(env=FULL_ENV, client=client, retries=0, sleep=lambda s: None)
    with pytest.raises(DialogflowCXError):
        agent.reply("hola", "s1")
    assert client.calls == 1


@pytest.mark.parametrize("name,hint", [("NotFound", "not found"), ("PermissionDenied", "permission denied")])
def test_permanent_error_fails_immediately(name, hint):
    from oye.test.dialogflow_cx import DialogflowCXAgent, DialogflowCXError

    sleeps: list[float] = []
    client = _flaky_client([_make_exc(name)] * 5)
    agent = DialogflowCXAgent(env=FULL_ENV, client=client, sleep=sleeps.append)
    with pytest.raises(DialogflowCXError, match=hint):
        agent.reply("hola", "s1")
    assert client.calls == 1
    assert sleeps == []


def test_unknown_error_is_wrapped():
    from oye.test.dialogflow_cx import DialogflowCXAgent, DialogflowCXError

    client = _flaky_client([_make_exc("Weird")])
    agent = DialogflowCXAgent(env=FULL_ENV, client=client, sleep=lambda s: None)
    with pytest.raises(DialogflowCXError, match="Weird"):
        agent.reply("hola", "s1")
    assert client.calls == 1


def _session_and_lang(agent, client):
    agent.reply("hola", "s1")
    req = client.requests[-1]
    return req["session"], req["query_input"]["language_code"]


def test_no_environment_keeps_default_session_path():
    agent, client = _agent(_result("INTENT"))
    session, lang = _session_and_lang(agent, client)
    assert session == "projects/p/locations/global/agents/a/sessions/s1"
    assert lang == "es"


def test_environment_arg_builds_environment_session_path():
    client = FakeClient(_result("INTENT"))
    agent = DialogflowCXAgent(
        env=FULL_ENV, client=client, environment="prod", language_code="en"
    )
    session, lang = _session_and_lang(agent, client)
    assert session == "projects/p/locations/global/agents/a/environments/prod/sessions/s1"
    assert lang == "en"


def test_environment_read_from_env_var():
    client = FakeClient(_result("INTENT"))
    agent = DialogflowCXAgent(
        env={**FULL_ENV, "DIALOGFLOW_CX_ENVIRONMENT": "staging"}, client=client
    )
    session, _ = _session_and_lang(agent, client)
    assert "/agents/a/environments/staging/sessions/s1" in session
