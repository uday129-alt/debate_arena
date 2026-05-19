"""Multi-agent debate orchestration engine."""

from __future__ import annotations

import logging
from collections.abc import Generator
from typing import Any

from agents.alpha_agent import AlphaAgent
from agents.beta_agent import BetaAgent
from database.models import DebatePhase, DebateRound, DebateSession, ReasoningBlock
from services.analytics_service import AnalyticsService
from services.judge_service import JudgeService
from services.memory_manager import MemoryManager
from utils.streaming import StreamHandler

logger = logging.getLogger(__name__)


class DebateEngine:
    """Orchestrates Alpha vs Beta through structured debate rounds."""

    def __init__(self, stream_handler: StreamHandler | None = None) -> None:
        self.stream = stream_handler or StreamHandler()
        self.memory = MemoryManager()
        self.alpha = AlphaAgent(self.stream, self.memory)
        self.beta = BetaAgent(self.stream, self.memory)
        self.judge = JudgeService(self.stream)
        self.analytics = AnalyticsService()

    def create_session(self, topic: str, style: str, total_rounds: int) -> DebateSession:
        self.memory.clear(topic)
        return DebateSession(topic=topic, style=style, total_rounds=total_rounds)

    def phase_for_round(self, session: DebateSession, round_number: int) -> DebatePhase:
        if round_number == 1:
            return DebatePhase.MAIN_RESPONSE
        if round_number >= session.total_rounds:
            return DebatePhase.FINAL_SUMMARY
        return DebatePhase.REBUTTAL

    def stream_alpha_argument(
        self, session: DebateSession, round_number: int
    ) -> Generator[str, None, None]:
        phase = self.phase_for_round(session, round_number)
        history = self._build_history(session)
        prev_beta = self._last_response(session, "beta")
        return self.alpha.stream_argument(
            topic=session.topic,
            style=session.style,
            phase=phase,
            round_number=round_number,
            opponent_last=prev_beta,
            debate_history=history,
        )

    def stream_beta_argument(
        self,
        session: DebateSession,
        round_number: int,
        *,
        alpha_argument: str,
    ) -> Generator[str, None, None]:
        phase = self.phase_for_round(session, round_number)
        history = self._build_history(session)
        return self.beta.stream_argument(
            topic=session.topic,
            style=session.style,
            phase=phase,
            round_number=round_number,
            opponent_last=alpha_argument,
            debate_history=history,
        )

    def complete_round(
        self,
        session: DebateSession,
        round_number: int,
        alpha_text: str,
        beta_text: str,
    ) -> DebateRound:
        phase = self.phase_for_round(session, round_number)
        debate_round = DebateRound(round_number=round_number, phase=phase.value)
        debate_round.alpha = self.alpha.block_from_text(
            alpha_text, phase.value, session.topic
        )
        debate_round.beta = self.beta.block_from_text(
            beta_text, phase.value, session.topic
        )
        session.rounds.append(debate_round)
        session.updated_at = debate_round.created_at
        return debate_round

    def judge_debate(self, session: DebateSession) -> dict[str, Any]:
        """Run AI judge and return verdict with scores."""
        transcript = self.judge.build_transcript_text(session)
        verdict = self.judge.judge_debate(session.topic, transcript, session.style)

        session.judge_scores = {
            "alpha": float(verdict.get("alpha_score", 50)),
            "beta": float(verdict.get("beta_score", 50)),
        }
        session.winner = verdict.get("winner", "tie")
        session.status = "completed"
        return verdict

    def compute_analytics(self, session: DebateSession) -> dict[str, Any]:
        """Aggregate debate analytics from completed rounds (no extra API call)."""
        return self.analytics.compute_session_metrics(session)

    def _build_history(self, session: DebateSession) -> str:
        lines = []
        for rnd in session.rounds:
            if rnd.alpha:
                lines.append(f"Alpha (R{rnd.round_number}): {rnd.alpha.response[:300]}")
            if rnd.beta:
                lines.append(f"Beta (R{rnd.round_number}): {rnd.beta.response[:300]}")
        return "\n".join(lines[-10:])

    def _last_response(self, session: DebateSession, side: str) -> str:
        for rnd in reversed(session.rounds):
            block = rnd.alpha if side == "alpha" else rnd.beta
            if block:
                return block.response
        return ""
