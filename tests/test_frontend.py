from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

import frontend.api_client as api_client
from backend.app.graph.workflow import stream_research
from backend.app.schemas import ResearchRequest
from tests.fakes import services

APP = str(Path(__file__).resolve().parents[1] / "frontend" / "streamlit_app.py")


def submit(topic="Generative AI in healthcare"):
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.text_area[0].input(topic)
    return app.button[0].click().run()


def test_ui_shows_progress_report_labels_and_sources(monkeypatch):
    events = list(stream_research(services(), ResearchRequest(query="Generative AI")))
    monkeypatch.setattr(api_client, "stream_research", lambda *args: iter(events))
    app = submit()
    assert not app.exception and not app.error
    page = " ".join(m.value for m in app.markdown)
    assert "Executive summary" in page
    assert "Supported" in page
    assert "https://example.com/a" in page
    assert [t.label for t in app.tabs][1] == "Findings and claim checks"


def test_ui_shows_a_friendly_error(monkeypatch):
    def fail(*args):
        raise api_client.ApiError("Gemini quota or rate limit reached.")
        yield

    monkeypatch.setattr(api_client, "stream_research", fail)
    app = submit()
    assert not app.exception
    assert app.error[0].value == "Gemini quota or rate limit reached."


def test_ui_rejects_an_empty_topic():
    app = submit("  ")
    assert "at least 3 characters" in app.error[0].value


def test_client_explains_when_backend_is_not_running(monkeypatch):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(requests, "post", refuse)
    with pytest.raises(api_client.ApiError, match="uvicorn"):
        list(api_client.stream_research("topic", "basic", 5))
