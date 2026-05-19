"""Groq / OpenAI-compatible API error helpers."""

from __future__ import annotations

import re

from openai import APIStatusError, RateLimitError


class GroqApiError(Exception):
    """User-facing API failure (rate limit, quota, etc.)."""

    def __init__(self, message: str, *, retry_after_seconds: float | None = None) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__(message)


def parse_retry_after_seconds(exc: BaseException) -> float | None:
    """Parse Groq 'try again in XmYs' from error message."""
    text = str(exc)
    match = re.search(r"try again in\s+(?:(\d+)m)?([\d.]+)s", text, re.IGNORECASE)
    if not match:
        return None
    minutes = int(match.group(1) or 0)
    seconds = float(match.group(2))
    return minutes * 60 + seconds


def format_rate_limit_message(exc: BaseException) -> str:
    wait = parse_retry_after_seconds(exc)
    if wait is not None:
        mins, secs = divmod(int(wait), 60)
        if mins:
            when = f"about **{mins} min {secs} sec**"
        else:
            when = f"about **{secs} sec**"
        return (
            "Groq daily token limit reached for this model. "
            f"Please wait {when}, then click **Retry** or use a smaller model in `.env` "
            f"(e.g. `llama-3.1-8b-instant`). "
            "[Groq console](https://console.groq.com/settings/billing)"
        )
    return (
        "Groq rate limit reached. Wait a few minutes, reduce rounds, or switch to a smaller "
        "model in `.env` (`GROQ_MODEL=llama-3.1-8b-instant`)."
    )


def is_rate_limit_error(exc: BaseException) -> bool:
    if isinstance(exc, RateLimitError):
        return True
    if isinstance(exc, APIStatusError) and exc.status_code == 429:
        return True
    return "rate_limit" in str(exc).lower() or "429" in str(exc)
