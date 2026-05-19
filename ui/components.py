"""Reusable Streamlit UI components."""

from __future__ import annotations

from typing import Any

import streamlit as st

from database.models import DebateRound, DebateSession, ReasoningBlock


def inject_custom_css() -> None:
    from pathlib import Path

    css_path = Path(__file__).resolve().parent.parent / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_arena_header() -> None:
    st.markdown(
        """
        <motion-div class="arena-header">
        <h1>AI Debate Arena</h1>
        <p>Two AI agents debate your chosen topic — pick settings in the sidebar, then start.</p>
        </motion-div>
        """,
        unsafe_allow_html=True,
    )


def compute_win_margin(verdict: dict[str, Any] | None, session: DebateSession | None) -> dict[str, Any]:
    """Return winner label, scores, and margin % over the losing bot."""
    alpha = float((verdict or {}).get("alpha_score", session.judge_scores.get("alpha", 50) if session else 50))
    beta = float((verdict or {}).get("beta_score", session.judge_scores.get("beta", 50) if session else 50))
    winner = (verdict or {}).get("winner") or (session.winner if session else "tie") or "tie"

    if winner == "alpha":
        name = "Agent Alpha (PRO)"
        margin_pct = ((alpha - beta) / beta * 100) if beta > 0 else (alpha - beta)
    elif winner == "beta":
        name = "Agent Beta (CON)"
        margin_pct = ((beta - alpha) / alpha * 100) if alpha > 0 else (beta - alpha)
    else:
        name = "Tie"
        margin_pct = 0.0

    return {
        "winner": winner,
        "winner_name": name,
        "alpha_score": alpha,
        "beta_score": beta,
        "margin_pct": abs(margin_pct),
    }


def render_winner_banner(verdict: dict[str, Any] | None, session: DebateSession | None) -> None:
    if not session or session.status != "completed":
        return
    if not verdict and not session.judge_scores:
        return

    info = compute_win_margin(verdict, session)
    st.markdown("### Debate result")

    if info["winner"] == "tie":
        st.info(
            f"**It's a tie** — Alpha {info['alpha_score']:.0f}% · Beta {info['beta_score']:.0f}%"
        )
    else:
        st.success(
            f"**{info['winner_name']} wins** by **{info['margin_pct']:.1f}%** "
            f"over the other bot "
            f"(Alpha {info['alpha_score']:.0f}% vs Beta {info['beta_score']:.0f}%)"
        )


def render_agent_argument(block: ReasoningBlock | None, agent_label: str, card_class: str) -> None:
    if not block:
        st.caption(f"{agent_label} — no response")
        return
    st.markdown(f'<motion-div class="{card_class}">', unsafe_allow_html=True)
    st.markdown(f"**{agent_label}**")
    st.markdown(
        f'<motion-div class="response-block">{block.response}</motion-div>',
        unsafe_allow_html=True,
    )
    st.markdown("</motion-div>", unsafe_allow_html=True)


def render_round_section(debate_round: DebateRound) -> None:
    n = debate_round.round_number
    with st.container(border=True):
        st.markdown(f"#### Round {n}")
        left, right = st.columns(2)
        with left:
            render_agent_argument(debate_round.alpha, "Agent Alpha (PRO)", "agent-alpha-card")
        with right:
            render_agent_argument(debate_round.beta, "Agent Beta (CON)", "agent-beta-card")


def render_debate_header(session: DebateSession | None) -> None:
    if not session:
        st.info("Start a debate to see Agent Alpha and Agent Beta argue round by round.")
        return
    st.markdown(f"### {session.topic}")
    st.caption(f"Style: {session.style}")


def render_completed_rounds(session: DebateSession) -> None:
    """Show only rounds that have fully finished (not the one currently streaming)."""
    for debate_round in session.rounds:
        render_round_section(debate_round)


def render_debate_by_rounds(session: DebateSession | None) -> None:
    if not session:
        st.info("Start a debate to see Agent Alpha and Agent Beta argue round by round.")
        return
    render_debate_header(session)
    if not session.rounds and session.status != "completed":
        return
    render_completed_rounds(session)


def stream_live_round(engine, session: DebateSession, round_number: int) -> None:
    """Stream one round live: Alpha speaks, then Beta responds."""
    with st.container(border=True):
        st.markdown(f"#### Round {round_number}")
        left, right = st.columns(2)
        with left:
            st.markdown("**Agent Alpha (PRO)**")
            st.markdown('<motion-div class="agent-alpha-card">', unsafe_allow_html=True)
            alpha_text = st.write_stream(
                engine.stream_alpha_argument(session, round_number)
            )
            st.markdown("</motion-div>", unsafe_allow_html=True)
        with right:
            st.markdown("**Agent Beta (CON)**")
            st.markdown('<motion-div class="agent-beta-card">', unsafe_allow_html=True)
            alpha_argument = alpha_text if isinstance(alpha_text, str) else ""
            beta_text = st.write_stream(
                engine.stream_beta_argument(
                    session, round_number, alpha_argument=alpha_argument
                )
            )
            st.markdown("</motion-div>", unsafe_allow_html=True)

    alpha_final = alpha_text if isinstance(alpha_text, str) else ""
    beta_final = beta_text if isinstance(beta_text, str) else ""
    engine.complete_round(session, round_number, alpha_final, beta_final)


def render_analytics_panel(metrics: dict[str, Any], verdict: dict[str, Any] | None = None) -> None:
    st.subheader("Debate analytics")

    scoring = metrics.get("debate_scoring", {})
    st.markdown("#### Debate scoring")
    c1, c2, c3 = st.columns(3)
    c1.metric("Agent Alpha (PRO)", f"{scoring.get('alpha', 0):.0f} / 100")
    c2.metric("Agent Beta (CON)", f"{scoring.get('beta', 0):.0f} / 100")
    winner = scoring.get("winner", "tie")
    c3.metric("Judge pick", str(winner).upper())

    if verdict and verdict.get("reasoning"):
        st.caption(verdict["reasoning"])

    st.markdown("#### Persuasion score")
    p1, p2 = st.columns(2)
    p1.metric("Alpha persuasion", f"{metrics.get('alpha_avg_persuasion', 0):.0%}")
    p2.metric("Beta persuasion", f"{metrics.get('beta_avg_persuasion', 0):.0%}")

    st.markdown("#### Sentiment analysis")
    s1, s2 = st.columns(2)
    alpha_sent = metrics.get("alpha_sentiment", {})
    beta_sent = metrics.get("beta_sentiment", {})
    s1.write(f"**Alpha:** {alpha_sent.get('dominant', 'neutral').title()}")
    if alpha_sent.get("counts"):
        s1.caption(", ".join(f"{k}: {v}" for k, v in alpha_sent["counts"].items()))
    s2.write(f"**Beta:** {beta_sent.get('dominant', 'neutral').title()}")
    if beta_sent.get("counts"):
        s2.caption(", ".join(f"{k}: {v}" for k, v in beta_sent["counts"].items()))

    st.markdown("#### Logical fallacy detection")
    f1, f2 = st.columns(2)
    alpha_f = metrics.get("alpha_fallacies", [])
    beta_f = metrics.get("beta_fallacies", [])
    with f1:
        st.write(f"**Alpha** ({metrics.get('alpha_fallacy_count', 0)} detected)")
        if alpha_f:
            for item in alpha_f:
                st.markdown(f"- {item}")
        else:
            st.caption("None detected")
    with f2:
        st.write(f"**Beta** ({metrics.get('beta_fallacy_count', 0)} detected)")
        if beta_f:
            for item in beta_f:
                st.markdown(f"- {item}")
        else:
            st.caption("None detected")

    judge_fallacies = (verdict or {}).get("logical_fallacies")
    if isinstance(judge_fallacies, dict) and judge_fallacies:
        with st.expander("Judge notes on fallacies"):
            st.json(judge_fallacies)


def render_voting_controls(session: DebateSession, on_vote) -> None:
    st.subheader("Your vote")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Alpha (PRO)", use_container_width=True, type="primary", key="vote_alpha"):
            on_vote("alpha")
    with col2:
        if st.button("Tie", use_container_width=True, key="vote_tie"):
            on_vote("tie")
    with col3:
        if st.button("Beta (CON)", use_container_width=True, key="vote_beta"):
            on_vote("beta")

    if session.user_vote:
        st.success(f"You voted for **{session.user_vote.upper()}**")
