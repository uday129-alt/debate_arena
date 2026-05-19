"""Agent Beta — argues the CON / opposing position."""

from __future__ import annotations

from database.models import AgentSide
from agents.base_agent import BaseAgent


class BetaAgent(BaseAgent):
    name = "Agent Beta"
    side = AgentSide.BETA
    stance = "CON (opposing / critical)"
    color = "#ff00aa"

    def opponent_name(self) -> str:
        return "Agent Alpha"
