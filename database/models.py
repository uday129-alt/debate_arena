"""Data models for in-session debate state."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid4())


class DebatePhase(str, Enum):
    TOPIC_ANALYSIS = "topic_analysis"
    INITIAL_REASONING = "initial_reasoning"
    EVIDENCE = "evidence_gathering"
    MAIN_RESPONSE = "main_response"
    REBUTTAL = "rebuttal"
    REFLECTION = "reflection"
    FINAL_SUMMARY = "final_summary"


class AgentSide(str, Enum):
    ALPHA = "alpha"
    BETA = "beta"


@dataclass
class ReasoningBlock:
    thought: str
    evidence: str
    response: str
    confidence: float
    phase: str = "main_response"
    reflection: str = ""
    citations: list[str] = field(default_factory=list)
    persuasion_score: float = 0.0
    sentiment: str = "neutral"
    fallacies: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReasoningBlock":
        return cls(
            thought=data.get("thought", ""),
            evidence=data.get("evidence", ""),
            response=data.get("response", ""),
            confidence=float(data.get("confidence", 0.5)),
            phase=data.get("phase", "main_response"),
            reflection=data.get("reflection", ""),
            citations=list(data.get("citations", [])),
            persuasion_score=float(data.get("persuasion_score", 0.0)),
            sentiment=data.get("sentiment", "neutral"),
            fallacies=list(data.get("fallacies", [])),
        )


@dataclass
class DebateRound:
    round_number: int
    alpha: ReasoningBlock | None = None
    beta: ReasoningBlock | None = None
    phase: str = DebatePhase.MAIN_RESPONSE.value
    created_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "round_number": self.round_number,
            "phase": self.phase,
            "created_at": self.created_at,
        }
        if self.alpha:
            payload["alpha"] = self.alpha.to_dict()
        if self.beta:
            payload["beta"] = self.beta.to_dict()
        return payload


@dataclass
class DebateSession:
    topic: str
    style: str
    total_rounds: int
    debate_id: str = field(default_factory=new_id)
    status: str = "active"
    rounds: list[DebateRound] = field(default_factory=list)
    winner: str | None = None
    user_vote: str | None = None
    judge_scores: dict[str, float] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    transcript: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "_id": self.debate_id,
            "debate_id": self.debate_id,
            "topic": self.topic,
            "style": self.style,
            "total_rounds": self.total_rounds,
            "status": self.status,
            "rounds": [r.to_dict() for r in self.rounds],
            "winner": self.winner,
            "user_vote": self.user_vote,
            "judge_scores": self.judge_scores,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "transcript": self.transcript,
        }
