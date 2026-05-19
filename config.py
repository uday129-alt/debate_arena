"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

GROQ_BASE_URL = "https://api.groq.com/openai/v1"

DEBATE_TOPICS = [
    "Is AI dangerous to humanity?",
    "Should AGI be regulated by governments?",
    "Remote work vs office work — which is better?",
    "React vs Angular for modern web apps",
    "Best startup ideas in 2026",
    "Should social media be banned for minors?",
    "Is nuclear energy the future of clean power?",
    "Universal basic income — pros and cons",
    "Climate change: individual action vs policy",
    "Space exploration vs fixing problems on Earth",
]

MAX_DEBATE_ROUNDS = 3


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str
    groq_fallback_model: str
    groq_base_url: str
    max_tokens: int
    temperature: float

    @property
    def groq_enabled(self) -> bool:
        return bool(self.groq_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        groq_fallback_model=os.getenv("GROQ_FALLBACK_MODEL", "llama-3.1-8b-instant"),
        groq_base_url=os.getenv("GROQ_BASE_URL", GROQ_BASE_URL),
        max_tokens=int(os.getenv("DEBATE_MAX_TOKENS", "512")),
        temperature=float(os.getenv("DEBATE_TEMPERATURE", "0.7")),
    )
