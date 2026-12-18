"""Thin wrapper around Tavily search."""

from dataclasses import dataclass

import requests
from tavily import TavilyClient
from tavily import errors as tavily_errors

from backend.app.services.errors import (
    ProviderAuthError,
    ProviderError,
    ProviderQuotaError,
    ProviderTimeoutError,
)

SEARCH_TIMEOUT_SECONDS = 30


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


class TavilySearch:
    def __init__(self, api_key: str, client=None):
        self.client = client or TavilyClient(api_key=api_key)

    def search(self, query: str, max_results: int) -> list[SearchResult]:
        try:
            data = self.client.search(
                query[:400],
                search_depth="basic",
                max_results=max_results,
                timeout=SEARCH_TIMEOUT_SECONDS,
            )
        except (tavily_errors.InvalidAPIKeyError, tavily_errors.MissingAPIKeyError) as exc:
            raise ProviderAuthError("Tavily rejected the API key. Check TAVILY_API_KEY in .env.") from exc
        except (tavily_errors.UsageLimitExceededError, tavily_errors.ForbiddenError) as exc:
            raise ProviderQuotaError("Tavily search limit reached or access refused.") from exc
        except (tavily_errors.TimeoutError, requests.Timeout) as exc:
            raise ProviderTimeoutError("The search service took too long to respond.") from exc
        except Exception as exc:  # any other provider or network problem
            raise ProviderError("The search service is temporarily unavailable.") from exc
        return parse_results(data)


def parse_results(data: dict) -> list[SearchResult]:
    results = []
    for item in (data or {}).get("results", []):
        url = str(item.get("url") or "").strip()
        if not url:
            continue
        title = " ".join(str(item.get("title") or url).split())
        snippet = str(item.get("content") or "").strip()
        results.append(SearchResult(title=title[:300], url=url, snippet=snippet[:1500]))
    return results
