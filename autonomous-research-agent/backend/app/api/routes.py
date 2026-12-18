"""HTTP endpoints. They validate input, run the workflow and translate errors."""

import json
import logging
import traceback
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from backend.app.config import ConfigError, get_settings
from backend.app.graph.workflow import Services, build_services, run_research, stream_research
from backend.app.schemas import ResearchRequest, ResearchResponse
from backend.app.services.errors import ProviderError

logger = logging.getLogger(__name__)
router = APIRouter()


def services_factory() -> Callable[[], Services]:
    """A factory (not the services) so that bad input is rejected before keys are checked."""
    return lambda: build_services(get_settings())


def describe_error(exc: Exception) -> tuple[int, str]:
    """Turn any exception into a status code and a message that is safe to show."""
    if isinstance(exc, ProviderError):
        return exc.status_code, str(exc)
    if isinstance(exc, ConfigError):
        return 500, str(exc)
    # Log where it happened but not the message, which could contain sensitive data.
    frames = "".join(traceback.format_tb(exc.__traceback__))
    logger.error("Unexpected %s\n%s", type(exc).__name__, frames)
    return 500, "Unexpected internal error. See the backend terminal for the error type."


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/research", response_model=ResearchResponse)
def research(request: ResearchRequest, factory=Depends(services_factory)) -> ResearchResponse:
    try:
        return run_research(factory(), request)
    except Exception as exc:
        status, detail = describe_error(exc)
        raise HTTPException(status_code=status, detail=detail) from None


@router.post("/research/stream")
def research_stream(request: ResearchRequest, factory=Depends(services_factory)) -> StreamingResponse:
    """Same as /research, as newline-delimited JSON: stage events, then result or error."""
    try:
        services = factory()
    except Exception as exc:
        status, detail = describe_error(exc)
        raise HTTPException(status_code=status, detail=detail) from None

    def events():
        try:
            for event in stream_research(services, request):
                yield json.dumps(event) + "\n"
        except Exception as exc:  # the HTTP status is already sent, so report it in the stream
            status, detail = describe_error(exc)
            yield json.dumps({"type": "error", "status": status, "detail": detail}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")
