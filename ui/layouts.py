"""Page layout orchestration for the debate arena."""

from __future__ import annotations

import streamlit as st

from config import DEBATE_TOPICS, MAX_DEBATE_ROUNDS
from database.models import DebateSession
from prompts.debate_prompts import DEBATE_STYLES
from ui.components import (
    render_analytics_panel,
    render_arena_header,
    render_debate_by_rounds,
    render_voting_controls,
    render_winner_banner,
)


def render_sidebar(settings_ok: bool) -> dict:
    with st.sidebar:
        st.markdown("### Debate setup")
        topic = st.selectbox(
            "Topic",
            options=DEBATE_TOPICS,
            key="debate_topic",
            help="Choose a topic for the agents to debate.",
        )
        rounds = st.selectbox(
            "Number of rounds",
            options=list(range(1, MAX_DEBATE_ROUNDS + 1)),
            index=2,
            format_func=lambda n: f"{n} round{'s' if n != 1 else ''}",
            key="debate_rounds",
        )
        style = st.selectbox("Debate style", list(DEBATE_STYLES.keys()), key="debate_style")

        st.divider()
        if settings_ok:
            st.success("API ready")
            st.caption(
                "Hit daily limits? Set `GROQ_MODEL=llama-3.1-8b-instant` and "
                "`DEBATE_MAX_TOKENS=512` in `.env`."
            )
        else:
            st.error("Add GROQ_API_KEY to your .env file")

        return {
            "topic": topic,
            "style": style,
            "rounds": rounds,
        }


def render_control_bar(debate_complete: bool) -> tuple[bool, bool, bool, bool, bool]:
    c1, c2, c3, c4, c5 = st.columns([2, 1, 1, 1, 1])
    with c1:
        start = st.button("Start debate", type="primary", use_container_width=True)
    with c2:
        pause = st.button("Pause", use_container_width=True)
    with c3:
        resume = st.button("Resume", use_container_width=True)
    with c4:
        download = st.button("Transcript", use_container_width=True)
    with c5:
        analytics = st.button(
            "Analytics",
            use_container_width=True,
            disabled=not debate_complete,
            help="View scoring, fallacies, sentiment, and persuasion after the debate ends.",
        )
    return start, pause, resume, download, analytics


def render_main_arena(
    session: DebateSession | None,
    *,
    current_round: int,
    phase: str,
    verdict: dict | None,
) -> None:
    if session and session.status != "completed":
        progress = current_round / max(session.total_rounds, 1)
        st.progress(progress, text=f"Round {current_round} of {session.total_rounds} · {phase}")

    render_winner_banner(verdict, session)
    render_debate_by_rounds(session)


def render_bottom_panel(
    session: DebateSession | None,
    metrics: dict | None,
    verdict: dict | None,
    show_analytics: bool,
    on_vote,
) -> None:
    if show_analytics and metrics:
        st.divider()
        render_analytics_panel(metrics, verdict)

    if session and session.status == "completed":
        st.divider()
        render_voting_controls(session, on_vote)
