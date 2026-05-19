"""Centralized prompt construction for debate phases."""

from __future__ import annotations

from database.models import DebatePhase
from prompts.debate_prompts import topic_analysis_prompt


class PromptManager:
    PHASE_INSTRUCTIONS: dict[DebatePhase, str] = {
        DebatePhase.TOPIC_ANALYSIS: "Analyze the topic and outline your strategic approach.",
        DebatePhase.INITIAL_REASONING: "Form your opening thesis and core arguments.",
        DebatePhase.EVIDENCE: "Gather and present the strongest evidence for your stance.",
        DebatePhase.MAIN_RESPONSE: "Deliver your main debate argument for this round.",
        DebatePhase.REBUTTAL: "Directly counter the opponent's latest points.",
        DebatePhase.REFLECTION: "Summarize lessons learned; prepare improved arguments.",
        DebatePhase.FINAL_SUMMARY: "Deliver closing remarks and your strongest final case.",
    }

    def build_turn_prompt(
        self,
        *,
        phase: DebatePhase,
        topic: str,
        round_number: int,
        opponent_last: str,
        debate_history: str,
        memory_context: str,
        reflection_context: str,
    ) -> str:
        phase_instruction = self.PHASE_INSTRUCTIONS.get(phase, "Continue the debate.")

        parts = [
            f"DEBATE TOPIC: {topic}",
            f"ROUND: {round_number}",
            f"PHASE: {phase.value}",
            f"TASK: {phase_instruction}",
        ]

        if memory_context:
            parts.append(f"AGENT MEMORY:\n{memory_context}")
        if reflection_context:
            parts.append(f"PRIOR REFLECTIONS:\n{reflection_context}")
        if debate_history:
            parts.append(f"DEBATE SO FAR:\n{debate_history}")
        if opponent_last:
            parts.append(f"OPPONENT'S LAST ARGUMENT:\n{opponent_last}")

        parts.append(
            "Follow ReAct: Thought → Evidence → Response. Output structured JSON."
        )
        return "\n\n".join(parts)

    def topic_analysis(self, topic: str) -> str:
        return topic_analysis_prompt(topic)
