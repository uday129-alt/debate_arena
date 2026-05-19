"""Groq streaming utilities (OpenAI-compatible API) for live token delivery."""

from __future__ import annotations

import logging
import time
from collections.abc import Generator, Iterator
from typing import Any

from openai import APIStatusError, OpenAI, RateLimitError

from config import get_settings
from utils.groq_errors import (
    GroqApiError,
    format_rate_limit_message,
    is_rate_limit_error,
    parse_retry_after_seconds,
)
from utils.helpers import extract_json

logger = logging.getLogger(__name__)

# Short retry only when Groq says wait is brief (avoids blocking Streamlit for minutes).
_MAX_AUTO_WAIT_SEC = 25
_MAX_RETRIES = 1


class StreamHandler:
    """Handles Groq chat completions and incremental UI updates."""

    def __init__(self) -> None:
        settings = get_settings()
        self.client = (
            OpenAI(
                api_key=settings.groq_api_key,
                base_url=settings.groq_base_url,
            )
            if settings.groq_api_key
            else None
        )
        self.model = settings.groq_model
        self.fallback_model = settings.groq_fallback_model
        self.max_tokens = settings.max_tokens
        self.temperature = settings.temperature

    @property
    def available(self) -> bool:
        return self.client is not None

    def _models_to_try(self) -> list[str]:
        models = [self.model]
        if self.fallback_model and self.fallback_model not in models:
            models.append(self.fallback_model)
        return models

    def _handle_api_error(self, exc: BaseException, *, model: str) -> GroqApiError:
        if is_rate_limit_error(exc):
            logger.warning("Groq rate limit on model %s: %s", model, exc)
            return GroqApiError(
                format_rate_limit_message(exc),
                retry_after_seconds=parse_retry_after_seconds(exc),
            )
        logger.exception("Groq API error on model %s", model)
        return GroqApiError(f"Groq API error: {exc}")

    def _maybe_wait(self, exc: BaseException, attempt: int) -> bool:
        """Sleep and retry if wait time is short. Returns True if caller should retry."""
        if attempt >= _MAX_RETRIES:
            return False
        wait = parse_retry_after_seconds(exc)
        if wait is None or wait > _MAX_AUTO_WAIT_SEC:
            return False
        logger.info("Rate limited; retrying in %.1fs", wait)
        time.sleep(wait)
        return True

    def stream_text(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
    ) -> Generator[str, None, None]:
        """Yield text tokens as they arrive from Groq."""
        if not self.client:
            demo = (
                "Configure GROQ_API_KEY in .env for live AI debate streaming. "
                "This is a short demo line shown token-by-token."
            )
            yield from self._mock_stream_chunks(demo)
            return

        last_error: GroqApiError | None = None
        for model in self._models_to_try():
            for attempt in range(_MAX_RETRIES + 1):
                try:
                    stream = self.client.chat.completions.create(
                        model=model,
                        messages=messages,
                        temperature=temperature if temperature is not None else self.temperature,
                        max_tokens=self.max_tokens,
                        stream=True,
                    )
                    for chunk in stream:
                        delta = chunk.choices[0].delta.content
                        if delta:
                            yield delta
                    return
                except (RateLimitError, APIStatusError) as exc:
                    if is_rate_limit_error(exc) and self._maybe_wait(exc, attempt):
                        continue
                    last_error = self._handle_api_error(exc, model=model)
                    break
                except Exception as exc:
                    last_error = self._handle_api_error(exc, model=model)
                    break

        if last_error:
            raise last_error
        raise GroqApiError("Groq request failed with no response.")

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = True,
        temperature: float | None = None,
    ) -> str:
        """Non-streaming completion for structured parsing."""
        if not self.client:
            return self._mock_response(messages)

        kwargs: dict[str, Any] = {
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": self.max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        last_error: GroqApiError | None = None
        for model in self._models_to_try():
            kwargs["model"] = model
            for attempt in range(_MAX_RETRIES + 1):
                try:
                    response = self.client.chat.completions.create(**kwargs)
                    return response.choices[0].message.content or ""
                except (RateLimitError, APIStatusError) as exc:
                    if is_rate_limit_error(exc) and self._maybe_wait(exc, attempt):
                        continue
                    last_error = self._handle_api_error(exc, model=model)
                    break
                except Exception as exc:
                    last_error = self._handle_api_error(exc, model=model)
                    break

        if last_error:
            raise last_error
        raise GroqApiError("Groq request failed with no response.")

    def stream_and_collect(
        self,
        messages: list[dict[str, str]],
    ) -> tuple[Iterator[str], list[str]]:
        """Return a generator for UI streaming plus a collector for full text."""
        buffer: list[str] = []

        def _gen() -> Generator[str, None, None]:
            for token in self.stream_text(messages, temperature=self.temperature):
                buffer.append(token)
                yield token

        return _gen(), buffer

    def complete_json(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        raw = self.complete(messages, json_mode=True)
        return extract_json(raw)

    def _mock_response(self, messages: list[dict[str, str]]) -> str:
        """Demo mode when GROQ_API_KEY is missing."""
        return (
            '{"thought": "Demo mode — add GROQ_API_KEY for real reasoning.", '
            '"evidence": "Placeholder evidence for local UI testing.", '
            '"response": "This is a simulated debate response. Configure your Groq API key for live AI agents.", '
            '"confidence": 0.65, "citations": ["demo"], "persuasion_score": 0.6, '
            '"sentiment": "neutral", "fallacies_detected": []}'
        )

    def _mock_stream_chunks(self, text: str, chunk_size: int = 3):
        """Yield demo text in small chunks so streaming UI can be tested."""
        for i in range(0, len(text), chunk_size):
            yield text[i : i + chunk_size]
