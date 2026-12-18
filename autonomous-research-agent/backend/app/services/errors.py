"""Errors from outside services, each with a safe message and an HTTP status."""


class ProviderError(Exception):
    """An upstream service (LLM or search) failed. The message is safe to show users."""

    status_code = 502


class ProviderQuotaError(ProviderError):
    """Rate limit or quota reached."""


class ProviderAuthError(ProviderError):
    """The provider rejected our key or model name."""


class ProviderTimeoutError(ProviderError):
    status_code = 504


class InvalidModelOutput(ProviderError):
    """The model did not return the structure we asked for, even after a retry."""
