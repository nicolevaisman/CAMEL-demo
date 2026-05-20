"""OpenAI chat API wrapper."""

from __future__ import annotations

import os
from typing import Generator

from openai import OpenAI

Message = dict[str, str]


def get_client(api_key: str | None = None) -> OpenAI:
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError(
            "Missing API key. Set OPENAI_API_KEY or enter a key in the sidebar."
        )
    return OpenAI(api_key=key)


def chat_completion(
    messages: list[Message],
    *,
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
    temperature: float = 0.7,
) -> str:
    client = get_client(api_key)
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )
    content = response.choices[0].message.content
    if not content:
        raise RuntimeError("Empty response from the model.")
    return content.strip()


def stream_chat_completion(
    messages: list[Message],
    *,
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
    temperature: float = 0.7,
) -> Generator[str, None, None]:
    client = get_client(api_key)
    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
