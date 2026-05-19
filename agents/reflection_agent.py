"""Dedicated reflection and meta-analysis agent."""

from __future__ import annotations

from typing import Any

from utils.helpers import extract_json
from utils.streaming import StreamHandler


class ReflectionAgent:
    """Evaluates debate quality, fallacies, and cross-agent insights."""

    def __init__(self, stream_handler: StreamHandler | None = None) -> None:
        self.stream = stream_handler or StreamHandler()

    def analyze_round(
        self,
        topic: str,
        alpha_response: str,
        beta_response: str,
    ) -> dict[str, Any]:
        messages = [
            {
                "role": "system",
                "content": "You are a debate analyst. Output JSON only.",
            },
            {
                "role": "user",
                "content": f"""Topic: {topic}

Agent Alpha said: {alpha_response}
Agent Beta said: {beta_response}

Analyze both arguments. Return JSON:
{{
  "stronger_side": "alpha|beta|tie",
  "alpha_fallacies": [],
  "beta_fallacies": [],
  "fact_check_notes": [],
  "sentiment_alpha": "neutral",
  "sentiment_beta": "neutral",
  "summary": "one paragraph"
}}""",
            },
        ]
        raw = self.stream.complete(messages, json_mode=True)
        return extract_json(raw)
