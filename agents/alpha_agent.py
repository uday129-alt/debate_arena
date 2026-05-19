"""Agent Alpha — argues the PRO / affirmative position."""

from __future__ import annotations

from database.models import AgentSide
from agents.base_agent import BaseAgent


class AlphaAgent(BaseAgent):
    name = "Agent Alpha"
    side = AgentSide.ALPHA
    stance = "PRO (affirmative / supporting)"
    color = "#00f5ff"

    def opponent_name(self) -> str:
        return "Agent Beta"
