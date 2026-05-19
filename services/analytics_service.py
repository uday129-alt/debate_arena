"""Debate analytics — scoring, fallacies, sentiment, persuasion."""

from __future__ import annotations

from typing import Any

from database.models import DebateSession, ReasoningBlock


class AnalyticsService:
    def compute_session_metrics(self, session: DebateSession) -> dict[str, Any]:
        alpha_blocks: list[ReasoningBlock] = []
        beta_blocks: list[ReasoningBlock] = []

        for rnd in session.rounds:
            if rnd.alpha:
                alpha_blocks.append(rnd.alpha)
            if rnd.beta:
                beta_blocks.append(rnd.beta)

        alpha_fallacies = self._collect_fallacies(alpha_blocks)
        beta_fallacies = self._collect_fallacies(beta_blocks)

        return {
            "debate_scoring": {
                "alpha": session.judge_scores.get("alpha", 0.0),
                "beta": session.judge_scores.get("beta", 0.0),
                "winner": session.winner or "tie",
            },
            "alpha_avg_persuasion": self._avg_persuasion(alpha_blocks),
            "beta_avg_persuasion": self._avg_persuasion(beta_blocks),
            "alpha_sentiment": self._sentiment_breakdown(alpha_blocks),
            "beta_sentiment": self._sentiment_breakdown(beta_blocks),
            "alpha_fallacies": alpha_fallacies,
            "beta_fallacies": beta_fallacies,
            "alpha_fallacy_count": len(alpha_fallacies),
            "beta_fallacy_count": len(beta_fallacies),
            "total_rounds_completed": len(session.rounds),
        }

    @staticmethod
    def _avg_persuasion(blocks: list[ReasoningBlock]) -> float:
        if not blocks:
            return 0.0
        return sum(b.persuasion_score for b in blocks) / len(blocks)

    @staticmethod
    def _collect_fallacies(blocks: list[ReasoningBlock]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for block in blocks:
            for f in block.fallacies:
                key = f.strip().lower()
                if key and key not in seen:
                    seen.add(key)
                    ordered.append(f.strip())
        return ordered

    @staticmethod
    def _sentiment_breakdown(blocks: list[ReasoningBlock]) -> dict[str, Any]:
        if not blocks:
            return {"dominant": "neutral", "counts": {}}
        counts: dict[str, int] = {}
        for block in blocks:
            s = (block.sentiment or "neutral").lower()
            counts[s] = counts.get(s, 0) + 1
        dominant = max(counts, key=counts.get)
        return {"dominant": dominant, "counts": counts}
