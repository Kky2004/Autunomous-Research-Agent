"""All settings come from environment variables (loaded from .env by main.py)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = "gemini-3.5-flash-lite"
PLACEHOLDER = "replace_with_your_key"


class ConfigError(Exception):
    """A setting is missing or wrong. The message never contains a secret."""


def load_env_file() -> None:
    # utf-8-sig also accepts files saved with a BOM by Windows editors.
    load_dotenv(PROJECT_ROOT / ".env", encoding="utf-8-sig")


@dataclass(frozen=True)
class Settings:
    # repr=False keeps the keys out of logs and error messages.
    google_api_key: str = field(default="", repr=False)
    tavily_api_key: str = field(default="", repr=False)
    llm_model: str = DEFAULT_MODEL
    max_chars_per_source: int = 6000
    max_total_source_chars: int = 48000
    max_prompt_chars: int = 70000
    llm_timeout_seconds: int = 60
    llm_retry_delay_seconds: int = 20
    run_timeout_seconds: int = 300

    def missing_keys(self) -> list[str]:
        keys = {"GOOGLE_API_KEY": self.google_api_key, "TAVILY_API_KEY": self.tavily_api_key}
        return [name for name, value in keys.items() if value in ("", PLACEHOLDER)]

    def require_keys(self) -> None:
        missing = self.missing_keys()
        if missing:
            raise ConfigError(
                f"Server is not configured: {', '.join(missing)} missing. "
                "Add it to the .env file and restart the backend."
            )


def _int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit():
        raise ConfigError(f"{name} must be a whole number.")
    return int(raw)


def get_settings() -> Settings:
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        tavily_api_key=os.getenv("TAVILY_API_KEY", "").strip(),
        llm_model=os.getenv("LLM_MODEL", "").strip() or DEFAULT_MODEL,
        max_chars_per_source=_int("MAX_CHARS_PER_SOURCE", 6000),
        max_total_source_chars=_int("MAX_TOTAL_SOURCE_CHARS", 48000),
        max_prompt_chars=_int("MAX_PROMPT_CHARS", 70000),
        llm_timeout_seconds=_int("LLM_TIMEOUT_SECONDS", 60),
        llm_retry_delay_seconds=_int("LLM_RETRY_DELAY_SECONDS", 20),
        run_timeout_seconds=_int("RUN_TIMEOUT_SECONDS", 300),
    )
