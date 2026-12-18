"""Calls the backend. The frontend never sees any provider key."""

import json
import os
from pathlib import Path
from typing import Iterator

import requests
from dotenv import dotenv_values

DEFAULT_URL = "http://127.0.0.1:8000"
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class ApiError(Exception):
    """Message is written for the person using the app."""


def backend_url() -> str:
    # Read only BACKEND_URL from .env, so the keys are never loaded into this process.
    url = os.getenv("BACKEND_URL") or dotenv_values(ENV_FILE, encoding="utf-8-sig").get("BACKEND_URL")
    return (url or DEFAULT_URL).rstrip("/")


def _error_message(response: requests.Response) -> str:
    try:
        detail = response.json()["detail"]
    except (ValueError, KeyError, TypeError):
        return f"The backend returned an error (HTTP {response.status_code})."
    if isinstance(detail, list):  # FastAPI validation errors
        return "Please check your input. " + "; ".join(
            f"{item['loc'][-1]}: {item['msg']}" for item in detail
        )
    return str(detail)


def stream_research(query: str, depth: str, max_sources: int) -> Iterator[dict]:
    """Yield stage events and finally the result event. Raises ApiError on any failure."""
    payload = {"query": query, "depth": depth, "max_sources": max_sources}
    try:
        with requests.post(
            f"{backend_url()}/research/stream", json=payload, stream=True, timeout=(5, 330)
        ) as response:
            if response.status_code != 200:
                raise ApiError(_error_message(response))
            for line in response.iter_lines():
                if not line:
                    continue
                event = json.loads(line)
                if event["type"] == "error":
                    raise ApiError(event["detail"])
                yield event
                if event["type"] == "result":
                    return
    except requests.ConnectionError as exc:
        raise ApiError(
            "Cannot reach the backend. Start it with: uvicorn backend.app.main:app --reload"
        ) from exc
    except requests.Timeout as exc:
        raise ApiError("The backend took too long to respond.") from exc
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise ApiError("The connection to the backend broke. Please try again.") from exc
    raise ApiError("The backend stopped before sending a result. Check its terminal.")
