"""The only file that talks to Gemini. Agents call generate_json() and get a validated object."""

import logging
import time
from typing import Callable, Optional, TypeVar

import httpx2  # the HTTP library used inside google-genai
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel

from backend.app.services.errors import (
    InvalidModelOutput,
    ProviderAuthError,
    ProviderError,
    ProviderQuotaError,
    ProviderTimeoutError,
)

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

RETRYABLE_CODES = {429, 500, 503}


class GeminiLLM:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: int = 60,
        retry_delay_seconds: int = 20,
        max_prompt_chars: int = 70000,
        client=None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.model = model
        self.retry_delay_seconds = retry_delay_seconds
        self.max_prompt_chars = max_prompt_chars
        self.sleep = sleep
        self.client = client or genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=timeout_seconds * 1000,
                # Turn off the SDK's own retries so that our limit below is the real limit.
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: type[T],
        check: Optional[Callable[[T], None]] = None,
    ) -> T:
        """One LLM call, with at most one retry (bad output, rate limit or server busy).

        `check` may raise ValueError to reject output that parses but is unusable.
        """
        prompt = prompt[: self.max_prompt_chars]
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema.model_json_schema(),
        )
        for attempt in (1, 2):
            try:
                response = self.client.models.generate_content(
                    model=self.model, contents=prompt, config=config
                )
                result = schema.model_validate_json(response.text or "")
                if check:
                    check(result)
                return result
            except ValueError as exc:  # includes pydantic.ValidationError
                logger.warning("LLM returned invalid output (attempt %s)", attempt)
                if attempt == 2:
                    raise InvalidModelOutput(
                        "The language model returned an invalid response twice. Please try again."
                    ) from exc
            except genai_errors.APIError as exc:
                logger.warning("LLM API error %s %s (attempt %s)", exc.code, exc.status, attempt)
                if exc.code not in RETRYABLE_CODES or attempt == 2:
                    raise self._friendly(exc) from exc
                self.sleep(self.retry_delay_seconds)
            except httpx2.TimeoutException as exc:
                raise ProviderTimeoutError("The language model took too long to respond.") from exc
            except httpx2.HTTPError as exc:
                raise ProviderError("Could not connect to the language model service.") from exc
        raise AssertionError("unreachable")

    def _friendly(self, exc: genai_errors.APIError) -> ProviderError:
        if exc.code == 429:
            return ProviderQuotaError(
                "Gemini quota or rate limit reached. Wait a minute (or until tomorrow for the "
                "daily free limit) and try again."
            )
        if exc.code in (401, 403) or (exc.code == 400 and "api key" in str(exc.message).lower()):
            return ProviderAuthError("Gemini rejected the API key. Check GOOGLE_API_KEY in .env.")
        if exc.code == 404:
            return ProviderAuthError(
                f"Gemini model '{self.model}' was not found. Check LLM_MODEL in .env."
            )
        return ProviderError("The language model service is temporarily unavailable.")
