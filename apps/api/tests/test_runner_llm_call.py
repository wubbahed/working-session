"""llm_call runner: one prompt in, one text result out."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.runners.llm_call import llm_call


async def test_llm_call_invokes_client_and_returns_text(monkeypatch):
    fake_call_text = AsyncMock(return_value="hello world")

    class FakeLLMClient:
        def __init__(self, provider, model):
            self.provider = provider
            self.model = model
            self.call_text = fake_call_text

    monkeypatch.setattr("app.runners.llm_call.LLMClient", FakeLLMClient)

    progress_events: list[dict] = []

    async def on_progress(e):
        progress_events.append(e)

    out = await llm_call(
        {"provider": "anthropic", "model": "claude-haiku-4-5", "prompt": "say hi"},
        on_progress,
    )
    assert out == {"text": "hello world", "model": "anthropic:claude-haiku-4-5"}
    fake_call_text.assert_awaited_once_with("say hi")
