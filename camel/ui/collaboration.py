"""Run a live role-playing session and stream turns into the chat feed."""

from __future__ import annotations

from camel.display import format_chunk_for_chat
from camel.session import RolePlayingSession
from camel.types import ChatMessage, Role, RunConfig, Turn
from camel.ui.bubbles import render_feed


def turns_to_messages(turns: list[Turn]) -> list[ChatMessage]:
    return [
        {"role": t.role, "content": t.content, "streaming": False} for t in turns
    ]


def run_collaboration(
    idea: str,
    cfg: RunConfig,
    feed_placeholder,
) -> RolePlayingSession:
    messages: list[ChatMessage] = []

    def refresh() -> None:
        render_feed(feed_placeholder, messages)

    def upsert(role: Role, content: str, *, streaming: bool) -> None:
        if messages and messages[-1].get("streaming") and messages[-1]["role"] == role:
            messages[-1] = {
                "role": role,
                "content": content,
                "streaming": streaming,
            }
        else:
            messages.append(
                {"role": role, "content": content, "streaming": streaming}
            )
        refresh()

    def on_chunk(role: Role, partial: str) -> None:
        upsert(role, format_chunk_for_chat(role, partial), streaming=True)

    def on_turn(turn: Turn) -> None:
        upsert(turn.role, turn.content, streaming=False)

    refresh()

    session = RolePlayingSession(
        idea=idea,
        model=cfg["model"],
        api_key=cfg["api_key"],
    )
    session.run(
        max_teacher_turns=cfg["max_teacher_turns"],
        on_turn=on_turn,
        on_chunk=on_chunk,
        stream=True,
    )
    return session
