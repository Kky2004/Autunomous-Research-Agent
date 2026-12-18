from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors as genai_errors

from backend.app.agents.planner import plan_research
from backend.app.services.errors import (
    InvalidModelOutput,
    ProviderAuthError,
    ProviderQuotaError,
    ProviderTimeoutError,
)
from backend.app.services.llm import GeminiLLM
from backend.app.schemas import PlanDraft

GOOD = '{"questions": ["a?", "b?", "c?"]}'


class FakeClient:
    """Returns (or raises) the given outcomes one by one."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0
        self.models = self

    def generate_content(self, **kwargs):
        self.calls += 1
        self.last = kwargs
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(text=outcome)


def api_error(code, status="ERROR", message="provider message"):
    cls = genai_errors.ClientError if code < 500 else genai_errors.ServerError
    return cls(code, {"error": {"code": code, "status": status, "message": message}})


def make(*outcomes, **kwargs):
    client = FakeClient(*outcomes)
    waits = []
    llm = GeminiLLM("key", "test-model", client=client, sleep=waits.append, **kwargs)
    return llm, client, waits


def test_asks_for_structured_json():
    llm, client, _ = make(GOOD)
    assert llm.generate_json("sys", "prompt", PlanDraft).questions == ["a?", "b?", "c?"]
    config = client.last["config"]
    assert config.response_mime_type == "application/json"
    assert "questions" in config.response_json_schema["properties"]


def test_tc09_malformed_output_is_retried_once():
    llm, client, _ = make("not json", GOOD)
    llm.generate_json("sys", "prompt", PlanDraft)
    assert client.calls == 2


@pytest.mark.parametrize("bad", ["not json", '{"wrong": 1}', None])
def test_tc09_malformed_twice_fails_clearly(bad):
    llm, client, _ = make(bad, bad)
    with pytest.raises(InvalidModelOutput):
        llm.generate_json("sys", "prompt", PlanDraft)
    assert client.calls == 2


def test_planner_rejects_too_few_questions():
    llm, client, _ = make('{"questions": ["only one?"]}', GOOD)
    assert len(plan_research(llm, "topic", "basic").questions) == 3
    assert client.calls == 2


@pytest.mark.parametrize("code", [429, 503])
def test_rate_limit_or_busy_server_is_retried_after_a_wait(code):
    llm, client, waits = make(api_error(code), GOOD, retry_delay_seconds=7)
    llm.generate_json("sys", "prompt", PlanDraft)
    assert client.calls == 2
    assert waits == [7]


def test_tc10_quota_twice_gives_friendly_error():
    llm, client, _ = make(api_error(429), api_error(429))
    with pytest.raises(ProviderQuotaError, match="rate limit"):
        llm.generate_json("sys", "prompt", PlanDraft)
    assert client.calls == 2


@pytest.mark.parametrize(
    "error,name",
    [(api_error(400, message="API key not valid."), "GOOGLE_API_KEY"), (api_error(404), "LLM_MODEL")],
)
def test_wrong_key_or_model_is_not_retried(error, name):
    llm, client, _ = make(error)
    with pytest.raises(ProviderAuthError, match=name):
        llm.generate_json("sys", "prompt", PlanDraft)
    assert client.calls == 1


def test_timeout():
    llm, _, _ = make(httpx2.ReadTimeout("slow"))
    with pytest.raises(ProviderTimeoutError):
        llm.generate_json("sys", "prompt", PlanDraft)


def test_prompt_size_is_capped():
    llm, client, _ = make(GOOD, max_prompt_chars=100)
    llm.generate_json("sys", "x" * 5000, PlanDraft)
    assert len(client.last["contents"]) == 100
