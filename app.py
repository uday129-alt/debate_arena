"""
AI Debate Arena — Streamlit application.
Rounds stream token-by-token; completed rounds stay on screen one at a time.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import get_settings
from services.debate_engine import DebateEngine
from utils.groq_errors import GroqApiError
from ui.components import (
    inject_custom_css,
    render_arena_header,
    render_completed_rounds,
    render_debate_header,
    stream_live_round,
)
from ui.layouts import render_bottom_panel, render_control_bar, render_main_arena, render_sidebar
from utils.helpers import build_transcript_markdown

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="AI Debate Arena",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session_state() -> None:
    defaults = {
        "engine": None,
        "session": None,
        "current_round": 0,
        "phase": "idle",
        "paused": False,
        "debate_running": False,
        "metrics": None,
        "verdict": None,
        "show_analytics": False,
        "api_error": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


@st.cache_resource
def get_engine() -> DebateEngine:
    return DebateEngine()


def load_css() -> None:
    css_file = ROOT / "assets" / "styles.css"
    if css_file.exists():
        st.markdown(f"<style>{css_file.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def advance_debate(engine: DebateEngine, settings: dict) -> bool:
    """
    Run at most one streaming round per script execution, then rerun.
    Returns True if the script should stop before the normal layout render.
    """
    session = st.session_state.session
    if not session or not st.session_state.debate_running or st.session_state.paused:
        return False

    total = settings["rounds"]
    done = len(session.rounds)

    render_debate_header(session)
    render_completed_rounds(session)

    if done < total:
        rnd = done + 1
        st.session_state.current_round = rnd
        st.session_state.phase = f"Round {rnd}/{total}"
        st.progress(done / total, text=f"Streaming round {rnd} of {total}…")
        try:
            stream_live_round(engine, session, rnd)
        except GroqApiError as exc:
            st.session_state.api_error = str(exc)
            st.session_state.session = session
            st.rerun()
        st.session_state.session = session
        st.rerun()

    if not st.session_state.verdict:
        try:
            with st.spinner("AI judge picking a winner…"):
                st.session_state.verdict = engine.judge_debate(session)
        except GroqApiError as exc:
            st.session_state.api_error = str(exc)
            st.session_state.session = session
            st.rerun()
        st.session_state.debate_running = False
        st.session_state.phase = "completed"
        st.session_state.session = session
        st.rerun()

    return False


def handle_vote(winner: str) -> None:
    session = st.session_state.session
    if not session:
        return
    session.user_vote = winner
    st.toast(f"Vote recorded for {winner.upper()}!")


def main() -> None:
    init_session_state()
    load_css()
    inject_custom_css()
    render_arena_header()

    settings_cfg = get_settings()
    engine = get_engine()
    st.session_state.engine = engine

    settings = render_sidebar(settings_ok=settings_cfg.groq_enabled)

    session = st.session_state.session
    debate_complete = bool(session and session.status == "completed")

    start, pause, resume, download, analytics_btn = render_control_bar(debate_complete)

    if not settings_cfg.groq_enabled:
        st.warning("Set **GROQ_API_KEY** in your `.env` file to run debates.")

    if start and settings_cfg.groq_enabled:
        st.session_state.session = engine.create_session(
            topic=settings["topic"],
            style=settings["style"],
            total_rounds=settings["rounds"],
        )
        st.session_state.current_round = 0
        st.session_state.paused = False
        st.session_state.debate_running = True
        st.session_state.metrics = None
        st.session_state.verdict = None
        st.session_state.show_analytics = False
        st.session_state.api_error = None
        st.session_state.phase = "starting"
        st.rerun()

    if pause:
        st.session_state.paused = True

    if resume:
        st.session_state.paused = False
        st.rerun()

    if download and st.session_state.session:
        md = build_transcript_markdown(st.session_state.session)
        st.download_button(
            "Download transcript (.md)",
            md,
            file_name=f"debate_{st.session_state.session.debate_id[:8]}.md",
            mime="text/markdown",
        )

    if analytics_btn and debate_complete:
        st.session_state.show_analytics = True
        if not st.session_state.metrics:
            st.session_state.metrics = engine.compute_analytics(st.session_state.session)

    # Stream one round per run (tokens appear live via st.write_stream)
    if settings_cfg.groq_enabled and st.session_state.debate_running:
        if st.session_state.api_error and st.session_state.session:
            render_debate_header(st.session_state.session)
            render_completed_rounds(st.session_state.session)
            st.error(st.session_state.api_error)
            if st.button("Retry", type="primary", key="retry_groq"):
                st.session_state.api_error = None
                st.rerun()
            return
        advance_debate(engine, settings)
        return

    if session and st.session_state.paused and st.session_state.debate_running:
        render_debate_header(session)
        render_completed_rounds(session)
        st.warning("Debate paused — click **Resume** to continue streaming the next round.")

    render_main_arena(
        st.session_state.session,
        current_round=st.session_state.current_round,
        phase=st.session_state.phase,
        verdict=st.session_state.verdict,
    )

    render_bottom_panel(
        st.session_state.session,
        st.session_state.metrics,
        st.session_state.verdict,
        show_analytics=st.session_state.show_analytics,
        on_vote=handle_vote,
    )


if __name__ == "__main__":
    main()
