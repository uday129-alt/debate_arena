"""AI Judge — scores debates and detects logical fallacies."""

from __future__ import annotations

from typing import Any

from prompts.debate_prompts import judge_prompt
from utils.helpers import extract_json
from utils.streaming import StreamHandler


class JudgeService:
    def __init__(self, stream_handler: StreamHandler | None = None) -> None:
        self.stream = stream_handler or StreamHandler()

    def judge_debate(self, topic: str, transcript: str, style: str) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": "You are an impartial AI debate judge."},
            {"role": "user", "content": judge_prompt(topic, transcript, style)},
        ]
        raw = self.stream.complete(messages, json_mode=True)
        return extract_json(raw)

    def build_transcript_text(self, session: Any) -> str:
        lines = []
        for rnd in session.rounds:
            lines.append(f"--- Round {rnd.round_number} ---")
            if rnd.alpha:
                lines.append(f"Alpha: {rnd.alpha.response}")
            if rnd.beta:
                lines.append(f"Beta: {rnd.beta.response}")
        return "\n".join(lines)
