"""Full-screen chat view."""

from __future__ import annotations

import streamlit as st

from camel.ui.state import clear_chat_session
from camel.ui.bubbles import inject_chat_layout, render_feed
from camel.ui.collaboration import run_collaboration, turns_to_messages


def render_chat_screen() -> None:
    inject_chat_layout()

    cfg = st.session_state.get("run_cfg")
    idea = st.session_state.get("idea_for_run", "")

    if not cfg or not idea:
        st.warning("No active session.")
        if st.button("← Back to Setup"):
            st.session_state.page = "setup"
            st.rerun()
        st.stop()

    with st.container(border=True):
        bar_l, bar_m, bar_r = st.columns([1, 5, 1])
        with bar_l:
            if st.button("← Exit", use_container_width=True):
                st.session_state.page = "setup"
                clear_chat_session()
                st.rerun()
        with bar_m:
            short = idea if len(idea) <= 90 else idea[:87] + "..."
            st.markdown(f"**CAMEL** · {short}")
        with bar_r:
            session = st.session_state.get("session")
            if session:
                with st.popover("Info"):
                    st.write("**Task**", session.task)
                    st.write(
                        "**Status**",
                        "Done" if session.completed else "Stopped",
                    )

    feed_placeholder = st.empty()

    if st.session_state.get("chat_run_pending"):
        st.session_state.chat_run_pending = False
        try:
            session = run_collaboration(idea, cfg, feed_placeholder)
            st.session_state.session = session
            st.session_state.chat_just_finished = True
            if session.completed:
                st.toast("Task completed", icon="✅")
            else:
                st.toast("Stopped at max turns", icon="⚠️")
        except Exception as exc:
            st.error(f"Error: {exc}")

    session = st.session_state.get("session")
    if session and not st.session_state.pop("chat_just_finished", False):
        render_feed(feed_placeholder, turns_to_messages(session.turns))
