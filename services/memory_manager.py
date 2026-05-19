"""Agent memory — in-session cache only."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from database.models import ReasoningBlock


class MemoryManager:
    """In-memory agent memory for the current debate session."""

    def __init__(self) -> None:
        self._store: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._reflections: dict[str, list[str]] = defaultdict(list)

    def store_turn(self, agent_side: str, topic: str, block: ReasoningBlock) -> None:
        key = self._key(agent_side, topic)
        entry = {
            "thought": block.thought,
            "evidence": block.evidence,
            "response": block.response,
            "confidence": block.confidence,
            "phase": block.phase,
        }
        self._store[key].append(entry)

    def store_reflection(self, agent_side: str, reflection: str) -> None:
        self._reflections[agent_side].append(reflection)

    def get_context(self, agent_side: str, topic: str, limit: int = 5) -> str:
        key = self._key(agent_side, topic)
        turns = self._store.get(key, [])[-limit:]
        if not turns:
            return ""
        lines = []
        for i, t in enumerate(turns, 1):
            lines.append(
                f"Turn {i}: {t.get('response', '')[:200]} "
                f"(confidence: {t.get('confidence', 0):.0%})"
            )
        return "\n".join(lines)

    def clear(self, topic: str | None = None) -> None:
        if topic is None:
            self._store.clear()
            self._reflections.clear()
        else:
            keys = [k for k in self._store if k.endswith(f":{topic}")]
            for k in keys:
                del self._store[k]

    @staticmethod
    def _key(agent_side: str, topic: str) -> str:
        return f"{agent_side}:{topic}"
