"""Shared types for the CAMEL demo."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal, TypedDict

Role = Literal["teacher", "game_designer", "system"]


@dataclass
class Turn:
    role: Role
    content: str


class RunConfig(TypedDict):
    api_key: str | None
    model: str
    max_teacher_turns: int


class ChatMessage(TypedDict):
    role: Role
    content: str
    streaming: bool


TurnCallback = Callable[[Turn], None]
ChunkCallback = Callable[[Role, str], None]
