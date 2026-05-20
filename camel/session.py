"""Role-playing loop: Task Specifier → Product Manager ↔ Programmer."""

from __future__ import annotations

from dataclasses import dataclass, field

from camel.constants import PM_FALLBACK_FIRST_REQUEST
from camel.display import format_pm_for_chat, is_pm_done
from camel.llm import Message, chat_completion, stream_chat_completion
from camel.prompts import (
    PM_KICKOFF,
    PM_RETRY_EARLY_DONE,
    build_pm_system,
    build_programmer_system,
    build_task_specify_prompt,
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
    _pm_history: list[Message] = field(default_factory=list)
    _programmer_history: list[Message] = field(default_factory=list)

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

    def _programmer_turn_count(self) -> int:
        return sum(1 for t in self.turns if t.role == "programmer")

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
        self._pm_history = [
            {"role": "system", "content": build_pm_system(self.task)}
        ]
        self._programmer_history = [
            {"role": "system", "content": build_programmer_system(self.task)}
        ]

    def _resolve_pm_reply(
        self,
        pm_reply: str,
        *,
        stream: bool,
        on_chunk: ChunkCallback | None,
    ) -> str:
        """Retry or substitute if PM signals done before the Programmer speaks."""
        if not is_pm_done(pm_reply) or self._programmer_turn_count() > 0:
            return pm_reply

        self._pm_history.append({"role": "assistant", "content": pm_reply})
        self._pm_history.append({"role": "user", "content": PM_RETRY_EARLY_DONE})
        pm_reply = self._generate(
            self._pm_history,
            role="pm",
            stream=stream,
            on_chunk=on_chunk,
        )
        if is_pm_done(pm_reply):
            return PM_FALLBACK_FIRST_REQUEST
        return pm_reply

    def _pm_turn(
        self,
        *,
        first: bool,
        stream: bool,
        on_turn: TurnCallback | None,
        on_chunk: ChunkCallback | None,
    ) -> str:
        if first:
            self._pm_history.append({"role": "user", "content": PM_KICKOFF})

        raw = self._generate(
            self._pm_history,
            role="pm",
            stream=stream,
            on_chunk=on_chunk,
        )
        pm_reply = self._resolve_pm_reply(raw, stream=stream, on_chunk=on_chunk)
        programmer_turns = self._programmer_turn_count()

        self._pm_history.append({"role": "assistant", "content": pm_reply})
        self._append_turn("pm", format_pm_for_chat(pm_reply), on_turn=on_turn)

        if is_pm_done(pm_reply) and programmer_turns > 0:
            self.completed = True
        return pm_reply

    def _programmer_turn(
        self,
        pm_reply: str,
        *,
        stream: bool,
        on_turn: TurnCallback | None,
        on_chunk: ChunkCallback | None,
    ) -> None:
        self._programmer_history.append({"role": "user", "content": pm_reply})
        prog_reply = self._generate(
            self._programmer_history,
            role="programmer",
            stream=stream,
            on_chunk=on_chunk,
        )
        self._programmer_history.append(
            {"role": "assistant", "content": prog_reply}
        )
        self._append_turn("programmer", prog_reply, on_turn=on_turn)
        self._pm_history.append({"role": "user", "content": prog_reply})

    def run(
        self,
        max_turns: int = 6,
        *,
        on_turn: TurnCallback | None = None,
        on_chunk: ChunkCallback | None = None,
        stream: bool = False,
    ) -> list[Turn]:
        self.turns.clear()
        self.completed = False

        self.specify_task(stream=stream, on_turn=on_turn, on_chunk=on_chunk)
        self._init_histories()

        for step in range(max_turns):
            if self.completed:
                break

            pm_reply = self._pm_turn(
                first=step == 0,
                stream=stream,
                on_turn=on_turn,
                on_chunk=on_chunk,
            )
            if self.completed:
                break

            self._programmer_turn(
                pm_reply,
                stream=stream,
                on_turn=on_turn,
                on_chunk=on_chunk,
            )

        return self.turns
