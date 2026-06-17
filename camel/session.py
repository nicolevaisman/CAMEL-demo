"""Role-playing loop: Task Specifier → Teacher ↔ Game Designer."""

from __future__ import annotations

from dataclasses import dataclass, field

from camel.constants import TEACHER_FALLBACK_FIRST_REQUEST
from camel.display import format_teacher_for_chat, is_teacher_done
from camel.llm import Message, chat_completion, stream_chat_completion
from camel.prompts import (
    TEACHER_KICKOFF,
    TEACHER_RETRY_EARLY_DONE,
    build_game_designer_system,
    build_task_specify_prompt,
    build_teacher_system,
)
from camel.types import ChunkCallback, Role, Turn, TurnCallback


@dataclass
class RolePlayingSession:
    idea: str
    task: str = ""
    model: str = "gpt-4o-mini"
    api_key: str | None = None
    turns: list[Turn] = field(default_factory=list)
    completed: bool = False
    _teacher_history: list[Message] = field(default_factory=list)
    _game_designer_history: list[Message] = field(default_factory=list)

    def _generate(
        self,
        messages: list[Message],
        *,
        role: Role,
        temperature: float = 0.7,
        stream: bool = False,
        on_chunk: ChunkCallback | None = None,
    ) -> str:
        if stream and on_chunk:
            parts: list[str] = []
            for delta in stream_chat_completion(
                messages,
                model=self.model,
                api_key=self.api_key,
                temperature=temperature,
            ):
                parts.append(delta)
                on_chunk(role, "".join(parts))
            text = "".join(parts).strip()
        else:
            text = chat_completion(
                messages,
                model=self.model,
                api_key=self.api_key,
                temperature=temperature,
            )
        if not text:
            raise RuntimeError("Empty response from the model.")
        return text

    def _append_turn(
        self,
        role: Role,
        content: str,
        *,
        on_turn: TurnCallback | None = None,
    ) -> Turn:
        turn = Turn(role=role, content=content)
        self.turns.append(turn)
        if on_turn:
            on_turn(turn)
        return turn

    def _game_designer_turn_count(self) -> int:
        return sum(1 for t in self.turns if t.role == "game_designer")

    def specify_task(
        self,
        word_limit: int = 50,
        *,
        stream: bool = False,
        on_turn: TurnCallback | None = None,
        on_chunk: ChunkCallback | None = None,
    ) -> str:
        prompt = build_task_specify_prompt(self.idea, word_limit=word_limit)
        messages: list[Message] = [{"role": "user", "content": prompt}]
        self.task = self._generate(
            messages,
            role="system",
            temperature=0.8,
            stream=stream,
            on_chunk=on_chunk,
        )
        self._append_turn("system", self.task, on_turn=on_turn)
        return self.task

    def _init_histories(self) -> None:
        self._teacher_history = [
            {"role": "system", "content": build_teacher_system(self.task)}
        ]
        self._game_designer_history = [
            {"role": "system", "content": build_game_designer_system(self.task)}
        ]

    def _resolve_teacher_reply(
        self,
        teacher_reply: str,
        *,
        stream: bool,
        on_chunk: ChunkCallback | None,
    ) -> str:
        """Retry or substitute if Teacher signals done before the Game Designer speaks."""
        if not is_teacher_done(teacher_reply) or self._game_designer_turn_count() > 0:
            return teacher_reply

        self._teacher_history.append({"role": "assistant", "content": teacher_reply})
        self._teacher_history.append(
            {"role": "user", "content": TEACHER_RETRY_EARLY_DONE}
        )
        teacher_reply = self._generate(
            self._teacher_history,
            role="teacher",
            stream=stream,
            on_chunk=on_chunk,
        )
        if is_teacher_done(teacher_reply):
            return TEACHER_FALLBACK_FIRST_REQUEST
        return teacher_reply

    def _teacher_turn(
        self,
        *,
        first: bool,
        stream: bool,
        on_turn: TurnCallback | None,
        on_chunk: ChunkCallback | None,
    ) -> str:
        if first:
            self._teacher_history.append({"role": "user", "content": TEACHER_KICKOFF})

        raw = self._generate(
            self._teacher_history,
            role="teacher",
            stream=stream,
            on_chunk=on_chunk,
        )
        teacher_reply = self._resolve_teacher_reply(
            raw, stream=stream, on_chunk=on_chunk
        )
        designer_turns = self._game_designer_turn_count()

        self._teacher_history.append({"role": "assistant", "content": teacher_reply})
        self._append_turn(
            "teacher", format_teacher_for_chat(teacher_reply), on_turn=on_turn
        )

        if is_teacher_done(teacher_reply) and designer_turns > 0:
            self.completed = True
        return teacher_reply

    def _game_designer_turn(
        self,
        teacher_reply: str,
        *,
        stream: bool,
        on_turn: TurnCallback | None,
        on_chunk: ChunkCallback | None,
    ) -> None:
        self._game_designer_history.append(
            {"role": "user", "content": teacher_reply}
        )
        designer_reply = self._generate(
            self._game_designer_history,
            role="game_designer",
            stream=stream,
            on_chunk=on_chunk,
        )
        self._game_designer_history.append(
            {"role": "assistant", "content": designer_reply}
        )
        self._append_turn("game_designer", designer_reply, on_turn=on_turn)
        self._teacher_history.append({"role": "user", "content": designer_reply})

    def run(
        self,
        max_teacher_turns: int = 6,
        *,
        on_turn: TurnCallback | None = None,
        on_chunk: ChunkCallback | None = None,
        stream: bool = False,
    ) -> list[Turn]:
        self.turns.clear()
        self.completed = False

        self.specify_task(stream=stream, on_turn=on_turn, on_chunk=on_chunk)
        self._init_histories()

        for step in range(max_teacher_turns):
            if self.completed:
                break

            teacher_reply = self._teacher_turn(
                first=step == 0,
                stream=stream,
                on_turn=on_turn,
                on_chunk=on_chunk,
            )
            if self.completed:
                break

            self._game_designer_turn(
                teacher_reply,
                stream=stream,
                on_turn=on_turn,
                on_chunk=on_chunk,
            )

        return self.turns
