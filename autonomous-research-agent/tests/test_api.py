import json

import pytest

from backend.app.services.errors import ProviderQuotaError
from tests.fakes import FakeLLM, services

TOPIC = {"query": "Generative AI in healthcare"}


def test_tc11_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("query", ["", "   ", "ab", "x" * 501])
def test_tc01_empty_or_badly_sized_query_is_rejected(client, query):
    response = client.post("/research", json={"query": query})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "query"


def test_tc02_valid_topic_runs_the_workflow(client, use_services):
    fake = use_services()
    response = client.post("/research", json=TOPIC)
    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "completed"
    assert body["sources"][0]["source_id"] == "S1"
    assert body["findings"][0]["source_ids"] == ["S1"]
    assert body["claim_checks"][0]["status"] == "supported"
    assert "## References" in body["report_markdown"]
    assert len(fake.llm.calls) == 3  # planner, analyst, fact checker (limit is 4)


@pytest.mark.parametrize("depth,count", [("basic", 3), ("medium", 5), ("deep", 7)])
def test_depth_sets_number_of_questions(client, use_services, depth, count):
    fake = use_services()
    body = client.post("/research", json={**TOPIC, "depth": depth}).json()
    assert len(body["plan"]["questions"]) == count
    assert len(fake.search.queries) == count


@pytest.mark.parametrize("max_sources", [2, 16, 1000])
def test_tc03_source_limit_outside_range_is_rejected(client, max_sources):
    response = client.post("/research", json={**TOPIC, "max_sources": max_sources})
    assert response.status_code == 422


def test_unknown_depth_is_rejected(client):
    assert client.post("/research", json={**TOPIC, "depth": "huge"}).status_code == 422


@pytest.mark.parametrize("path", ["/research", "/research/stream"])
def test_tc12_missing_key_gives_clear_secret_safe_error(client, monkeypatch, path):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-SECRET-VALUE")
    response = client.post(path, json=TOPIC)
    assert response.status_code == 500
    assert "GOOGLE_API_KEY" in response.json()["detail"]
    assert "SECRET" not in response.text


class QuotaLLM(FakeLLM):
    def generate_json(self, *args, **kwargs):
        raise ProviderQuotaError("Gemini quota or rate limit reached.")


def test_tc10_quota_exceeded_is_a_friendly_upstream_error(client, use_services):
    use_services(services(llm=QuotaLLM()))
    response = client.post("/research", json=TOPIC)
    assert response.status_code == 502
    assert response.json() == {"detail": "Gemini quota or rate limit reached."}


def test_unexpected_error_does_not_leak_details(client, use_services, caplog):
    secret = "-".join(["sk", "123"])  # built at runtime, like a real key

    class BrokenLLM(FakeLLM):
        def generate_json(self, *args, **kwargs):
            raise RuntimeError(f"internal detail {secret}")

    use_services(services(llm=BrokenLLM()))
    response = client.post("/research", json=TOPIC)
    assert response.status_code == 500
    assert secret not in response.text
    assert secret not in caplog.text


def _events(client):
    response = client.post("/research/stream", json=TOPIC)
    assert response.headers["content-type"].startswith("application/x-ndjson")
    return [json.loads(line) for line in response.text.splitlines()]


def test_stream_sends_stages_in_order_then_result(client, use_services):
    use_services()
    events = _events(client)
    done = [e["stage"] for e in events if e["type"] == "stage" and e["status"] == "done"]
    assert done == ["planner", "search", "extract", "analyst", "fact_checker", "report"]
    assert events[-1]["type"] == "result"
    assert events[-1]["result"]["status"] == "completed"


def test_stream_reports_errors_as_an_event(client, use_services):
    use_services(services(llm=QuotaLLM()))
    assert _events(client)[-1] == {
        "type": "error",
        "status": 502,
        "detail": "Gemini quota or rate limit reached.",
    }
