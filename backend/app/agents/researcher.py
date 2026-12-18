"""Researcher: search each question, remove duplicates, give each source an ID. No LLM here."""

import math
from datetime import datetime, timezone
from itertools import zip_longest

from backend.app.schemas import Source
from backend.app.services.errors import ProviderAuthError, ProviderError
from backend.app.utils.urls import dedupe_key


def collect_sources(search, questions: list[str], max_sources: int, warnings: list[str]) -> list[Source]:
    per_question = max(3, math.ceil(max_sources / len(questions)) + 2)
    result_lists = []
    last_error = None
    for number, question in enumerate(questions, start=1):
        try:
            result_lists.append(search.search(question, per_question))
        except ProviderAuthError:
            raise  # a wrong key will not fix itself
        except ProviderError as exc:
            last_error = exc
            warnings.append(f"Search failed for question {number}: {exc}")
    if not result_lists and last_error:
        raise last_error

    # Take the best result of every question first, then the second best, and so on.
    sources: list[Source] = []
    seen: set[str] = set()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for round_of_results in zip_longest(*result_lists):
        for result in round_of_results:
            if result is None or len(sources) >= max_sources:
                continue
            key = dedupe_key(result.url)
            if key is None or key in seen:
                continue
            seen.add(key)
            sources.append(
                Source(
                    source_id=f"S{len(sources) + 1}",  # assigned by code, never by the LLM
                    title=result.title,
                    url=result.url,  # as given: some sites need the trailing slash
                    snippet=result.snippet,
                    retrieved_at=now,
                )
            )
    return sources


def cap_content(sources: list[Source], per_source: int, total: int) -> list[Source]:
    """Share the text budget between pages, so the prompt size stays bounded."""
    pages = sum(1 for s in sources if s.content)
    limit = min(per_source, total // pages) if pages else per_source
    return [s.model_copy(update={"content": s.content[:limit]}) for s in sources]
