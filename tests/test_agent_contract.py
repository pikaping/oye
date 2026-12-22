"""Contract tests: FakeAgent and DialogflowCXAgent (fake client) behave alike."""

from types import SimpleNamespace as NS

import pytest

from corpus.loader import Entry
from oye.test.agent import Agent, AgentReply
from oye.test.dialogflow_cx import DialogflowCXAgent
from oye.test.fake import FakeAgent
from oye.test.report import summarize, summary_to_dict
from oye.test.runner import run_corpus
from tests.test_dialogflow_cx_agent import FULL_ENV, FakeClient

NONSENSE = "asdkj qwpo zzxx"
KNOWN = "buenas"


class _RoutingClient(FakeClient):
    """Dialogflow client answering 'saludo' to KNOWN and NO_MATCH to the rest."""

    def __init__(self):
        super().__init__(None)

    def detect_intent(self, request):
        self.requests.append(request)
        if request["query_input"]["text"]["text"] == KNOWN:
            match = NS(match_type="INTENT", intent=NS(display_name="saludo"), confidence=0.9)
        else:
            match = NS(match_type=NS(name="NO_MATCH"), intent=NS(display_name="x"), confidence=0.0)
        result = NS(response_messages=[NS(text=NS(text=["hola"]))], match=match)
        return NS(query_result=result)


def _fake() -> FakeAgent:
    return FakeAgent({KNOWN: AgentReply(text="hola", intent="saludo", confidence=0.9)})


def _real() -> DialogflowCXAgent:
    return DialogflowCXAgent(env=FULL_ENV, client=_RoutingClient())


@pytest.fixture(params=[_fake, _real], ids=["fake", "dialogflow_cx"])
def agent(request):
    return request.param()


def test_is_agent(agent):
    assert isinstance(agent, Agent)


def test_reply_returns_agent_reply(agent):
    reply = agent.reply(KNOWN, "s1")
    assert isinstance(reply, AgentReply)
    assert isinstance(reply.text, str)
    assert reply.intent == "saludo"
    assert reply.fallback is False


def test_nonsense_is_fallback_or_no_intent(agent):
    reply = agent.reply(NONSENSE, "s1")
    assert isinstance(reply, AgentReply)
    assert reply.fallback is True or reply.intent is None


def _entries():
    return [
        Entry("t-1", KNOWN, "saludo", "es-ES", ("slang",)),
        Entry("t-2", NONSENSE, "otro", "es-MX", ("typo",)),
    ]


def test_run_corpus_report_has_same_keys_for_real_and_fake():
    fake_report = summary_to_dict(summarize(run_corpus(_fake(), _entries())))
    real_report = summary_to_dict(summarize(run_corpus(_real(), _entries())))
    assert fake_report.keys() == real_report.keys()
    for key in fake_report:
        assert fake_report[key].keys() == real_report[key].keys()
