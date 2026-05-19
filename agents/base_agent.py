"""Base autonomous debate agent with ReAct + reflection support."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from database.models import AgentSide, DebatePhase, ReasoningBlock
from prompts.debate_prompts import (
    agent_system_prompt,
    reflection_prompt,
    rebuttal_prompt,
)
from services.memory_manager import MemoryManager
from services.prompt_manager import PromptManager
from utils.helpers import clamp, extract_json
from utils.streaming import StreamHandler


class BaseAgent(ABC):
    name: str = "Agent"
    side: AgentSide = AgentSide.ALPHA
    stance: str = "PRO"
    color: str = "#00f5ff"

    def __init__(
        self,
        stream_handler: StreamHandler | None = None,
        memory: MemoryManager | None = None,
    ) -> None:
        self.stream = stream_handler or StreamHandler()
        self.memory = memory or MemoryManager()
        self.prompts = PromptManager()
        self._reflection_notes: list[str] = []

    @abstractmethod
    def opponent_name(self) -> str:
        pass

    def system_prompt(self, topic: str, style: str) -> str:
        return agent_system_prompt(
            self.name,
            self.side.value,
            topic,
            style,
            self.stance,
            self.opponent_name(),
        )

    def generate_turn(
        self,
        *,
        topic: str,
        style: str,
        phase: DebatePhase,
        round_number: int,
        opponent_last: str = "",
        debate_history: str = "",
    ) -> ReasoningBlock:
        """Generate a structured reasoning block for the current phase."""
        memory_ctx = self.memory.get_context(self.side.value, topic)
        reflection_ctx = "\n".join(self._reflection_notes[-3:])

        user_content = self.prompts.build_turn_prompt(
            phase=phase,
            topic=topic,
            round_number=round_number,
            opponent_last=opponent_last,
            debate_history=debate_history,
            memory_context=memory_ctx,
            reflection_context=reflection_ctx,
        )

        if phase == DebatePhase.REBUTTAL and opponent_last:
            user_content = rebuttal_prompt(topic, opponent_last, self.stance)

        messages = [
            {"role": "system", "content": self.system_prompt(topic, style)},
            {"role": "user", "content": user_content},
        ]

        data = self._call_structured(messages)
        block = self._parse_block(data, phase.value)
        self.memory.store_turn(self.side.value, topic, block)
        return block

    def stream_turn(
        self,
        *,
        topic: str,
        style: str,
        phase: DebatePhase,
        round_number: int,
        opponent_last: str = "",
        debate_history: str = "",
    ):
        """Stream raw tokens for live UI, then parse into ReasoningBlock."""
        memory_ctx = self.memory.get_context(self.side.value, topic)
        reflection_ctx = "\n".join(self._reflection_notes[-3:])

        user_content = self.prompts.build_turn_prompt(
            phase=phase,
            topic=topic,
            round_number=round_number,
            opponent_last=opponent_last,
            debate_history=debate_history,
            memory_context=memory_ctx,
            reflection_context=reflection_ctx,
        )

        messages = [
            {"role": "system", "content": self.system_prompt(topic, style)},
            {"role": "user", "content": user_content + "\n\nOutput valid JSON only."},
        ]

        return self.stream.stream_text(messages)

    _PLAIN_ARGUMENT_SUFFIX = (
        "\n\nReply with ONLY your public debate argument as plain text "
        "(3-6 sentences). No JSON, labels, or markdown headings."
    )

    def stream_argument(
        self,
        *,
        topic: str,
        style: str,
        phase: DebatePhase,
        round_number: int,
        opponent_last: str = "",
        debate_history: str = "",
    ):
        """Stream the public argument word-by-word for live UI."""
        memory_ctx = self.memory.get_context(self.side.value, topic)
        reflection_ctx = "\n".join(self._reflection_notes[-3:])

        user_content = self.prompts.build_turn_prompt(
            phase=phase,
            topic=topic,
            round_number=round_number,
            opponent_last=opponent_last,
            debate_history=debate_history,
            memory_context=memory_ctx,
            reflection_context=reflection_ctx,
        )

        if phase == DebatePhase.REBUTTAL and opponent_last:
            user_content = rebuttal_prompt(topic, opponent_last, self.stance)

        messages = [
            {"role": "system", "content": self.system_prompt(topic, style)},
            {"role": "user", "content": user_content + self._PLAIN_ARGUMENT_SUFFIX},
        ]
        return self.stream.stream_text(messages)

    def block_from_text(self, text: str, phase: str, topic: str) -> ReasoningBlock:
        """Build a reasoning block from streamed plain-text argument."""
        block = ReasoningBlock(
            thought="",
            evidence="",
            response=text.strip(),
            confidence=0.5,
            phase=phase,
        )
        self.memory.store_turn(self.side.value, topic, block)
        return block

    def reflect(self, last_block: ReasoningBlock, opponent_block: ReasoningBlock | None) -> str:
        """Self-reflection phase after a round."""
        opp_text = opponent_block.response if opponent_block else "No opponent response yet."
        messages = [
            {"role": "system", "content": f"You are {self.name}. Be honest and analytical."},
            {
                "role": "user",
                "content": reflection_prompt(self.name, last_block.response, opp_text),
            },
        ]
        data = self._call_structured(messages)
        reflection = data.get("reflection", "")
        improvements = data.get("improvements", [])
        if improvements:
            note = f"{reflection} Next: {'; '.join(improvements)}"
            self._reflection_notes.append(note)
            reflection = note
        self.memory.store_reflection(self.side.value, reflection)
        return reflection

    def _call_structured(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        raw = self.stream.complete(messages, json_mode=True)
        return extract_json(raw)

    def _parse_block(self, data: dict[str, Any], phase: str) -> ReasoningBlock:
        return ReasoningBlock(
            thought=data.get("thought", ""),
            evidence=data.get("evidence", ""),
            response=data.get("response", ""),
            confidence=clamp(float(data.get("confidence", 0.5))),
            phase=phase,
            citations=list(data.get("citations", [])),
            persuasion_score=clamp(float(data.get("persuasion_score", 0.5))),
            sentiment=data.get("sentiment", "neutral"),
            fallacies=list(data.get("fallacies_detected", data.get("fallacies", []))),
        )
