"""Map model output to chat-friendly text."""

from __future__ import annotations

from camel.constants import TASK_DONE_TOKEN


def is_pm_done(pm_reply: str) -> bool:
    """True when the PM ends the session (exact token only)."""
    return pm_reply.strip() == TASK_DONE_TOKEN


def format_pm_for_chat(pm_reply: str) -> str:
    """Hide TASK_DONE in the UI."""
    if is_pm_done(pm_reply):
        return "Task completed."
    return pm_reply


def format_chunk_for_chat(role: str, partial: str) -> str:
    """Streaming text shown in the feed."""
    if role == "pm" and is_pm_done(partial):
        return format_pm_for_chat(partial)
    return partial
