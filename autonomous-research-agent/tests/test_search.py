import pytest
from tavily import errors as tavily_errors

from backend.app.agents.researcher import cap_content, collect_sources
from backend.app.services.errors import (
    ProviderAuthError,
    ProviderError,
    ProviderQuotaError,
    ProviderTimeoutError,
)
from backend.app.tools.web_search import SearchResult, TavilySearch, parse_results
from backend.app.utils.urls import normalize_url


class ListSearch:
    def __init__(self, by_query):
        self.by_query = by_query

    def search(self, query, max_results):
        value = self.by_query[query]
        if isinstance(value, Exception):
            raise value
        return [SearchResult("t", url, "s") for url in value]


def test_search_results_are_parsed_and_bad_rows_skipped():
    data = {"results": [{"url": "https://a.com", "title": " A\n title ", "content": "c"}, {"title": "no url"}]}
    assert parse_results(data) == [SearchResult("A title", "https://a.com", "c")]


def test_url_normalization():
    assert normalize_url("HTTPS://Example.com:443/path/?utm_source=x&id=2#top") == "https://example.com/path?id=2"
    assert normalize_url("ftp://example.com/file") is None
    assert normalize_url("javascript:alert(1)") is None


def test_tc04_duplicate_urls_are_removed_and_ids_assigned_by_code():
    search = ListSearch(
        {
            "q1": ["https://a.com/x", "https://b.com"],
            "q2": ["http://www.a.com/x/#frag", "https://a.com/x?utm_medium=y", "https://c.com"],
        }
    )
    sources = collect_sources(search, ["q1", "q2"], 8, [])
    assert [s.url for s in sources] == ["https://a.com/x", "https://b.com", "https://c.com"]
    assert [s.source_id for s in sources] == ["S1", "S2", "S3"]


def test_original_url_is_kept_for_fetching():
    sources = collect_sources(ListSearch({"q": ["https://a.com/dir/"]}), ["q"], 5, [])
    assert sources[0].url == "https://a.com/dir/"


def test_source_limit_is_shared_between_questions():
    search = ListSearch({"q1": [f"https://one.com/{i}" for i in range(9)], "q2": ["https://two.com"]})
    sources = collect_sources(search, ["q1", "q2"], 3, [])
    assert [s.url for s in sources] == ["https://one.com/0", "https://two.com", "https://one.com/1"]


def test_one_failed_search_does_not_stop_the_run():
    warnings = []
    search = ListSearch({"q1": ProviderError("down"), "q2": ["https://a.com"]})
    assert len(collect_sources(search, ["q1", "q2"], 5, warnings)) == 1
    assert "question 1" in warnings[0]


def test_all_searches_failing_is_an_error():
    search = ListSearch({"q1": ProviderQuotaError("limit")})
    with pytest.raises(ProviderQuotaError):
        collect_sources(search, ["q1"], 5, [])


@pytest.mark.parametrize(
    "raised,expected",
    [
        (tavily_errors.InvalidAPIKeyError("bad"), ProviderAuthError),
        (tavily_errors.UsageLimitExceededError("limit"), ProviderQuotaError),
        (tavily_errors.TimeoutError(30), ProviderTimeoutError),
        (RuntimeError("tvly-secret"), ProviderError),
    ],
)
def test_tavily_errors_become_safe_errors(raised, expected):
    class Client:
        def search(self, *args, **kwargs):
            raise raised

    with pytest.raises(expected) as caught:
        TavilySearch("key", client=Client()).search("q", 3)
    assert "tvly" not in str(caught.value)


def test_page_text_budget_is_shared():
    sources = collect_sources(ListSearch({"q": ["https://a.com", "https://b.com"]}), ["q"], 5, [])
    sources = [s.model_copy(update={"content": "x" * 10000}) for s in sources]
    assert [len(s.content) for s in cap_content(sources, 6000, 8000)] == [4000, 4000]
    assert [len(s.content) for s in cap_content(sources, 3000, 48000)] == [3000, 3000]
