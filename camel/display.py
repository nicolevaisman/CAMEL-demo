"""Map model output to chat-friendly text."""

from __future__ import annotations

from camel.constants import TASK_DONE_TOKEN


def is_teacher_done(teacher_reply: str) -> bool:
    """True when the Teacher ends the session (exact token only)."""
    return teacher_reply.strip() == TASK_DONE_TOKEN


def format_teacher_for_chat(teacher_reply: str) -> str:
    """Hide TASK_DONE in the UI."""
    if is_teacher_done(teacher_reply):
        return "Task completed."
    return teacher_reply


def format_chunk_for_chat(role: str, partial: str) -> str:
    """Streaming text shown in the feed."""
    if role == "teacher" and is_teacher_done(partial):
        return format_teacher_for_chat(partial)
    return partial
