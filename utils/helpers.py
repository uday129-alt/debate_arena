"""Shared utility helpers."""

from __future__ import annotations

import json
import re
from typing import Any


def extract_json(text: str) -> dict[str, Any]:
    """Parse JSON from LLM output, tolerating markdown fences."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group())
        raise


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def format_confidence(score: float) -> str:
    pct = int(clamp(score) * 100)
    if pct >= 80:
        return f"🟢 {pct}%"
    if pct >= 50:
        return f"🟡 {pct}%"
    return f"🔴 {pct}%"


def truncate(text: str, max_len: int = 120) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def build_transcript_markdown(session: Any) -> str:
    """Build downloadable markdown transcript from a debate session."""
    lines = [
        f"# Debate Transcript: {session.topic}",
        f"**Style:** {session.style} | **Rounds:** {session.total_rounds}",
        "",
    ]
    for rnd in session.rounds:
        lines.append(f"## Round {rnd.round_number}")
        if rnd.alpha:
            lines.extend(_block_to_md("Agent Alpha", rnd.alpha))
        if rnd.beta:
            lines.extend(_block_to_md("Agent Beta", rnd.beta))
        lines.append("")
    if session.winner:
        lines.append(f"**Winner:** {session.winner}")
    return "\n".join(lines)


def _block_to_md(label: str, block: Any) -> list[str]:
    return [
        f"### {label}",
        f"**Thought:** {block.thought}",
        f"**Evidence:** {block.evidence}",
        f"**Response:** {block.response}",
        f"**Confidence:** {block.confidence:.0%}",
        "",
    ]
