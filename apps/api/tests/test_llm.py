"""Tests for the slim multi-provider LLM client.

We mock the SDK clients at the boundary: monkeypatch the symbol used inside
LLMClient so no real API calls happen.
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.llm import LLMClient


class _FakeAnthropicResp:
    def __init__(self, text: str, tin: int = 10, tout: int = 5) -> None:
        self.content = [SimpleNamespace(type="text", text=text)]
        self.usage = SimpleNamespace(input_tokens=tin, output_tokens=tout)


def _patch_anthropic(monkeypatch, fake_text: str) -> None:
    fake_resp = _FakeAnthropicResp(fake_text)

    class FakeAnthropic:
        def __init__(self, **_):
            self.messages = SimpleNamespace(create=MagicMock(return_value=fake_resp))

    monkeypatch.setattr("app.llm.anthropic.Anthropic", FakeAnthropic)


async def test_call_text_anthropic_returns_text(monkeypatch):
    _patch_anthropic(monkeypatch, "hello world")
    client = LLMClient("anthropic", "claude-haiku-4-5")
    out = await client.call_text("say hi")
    assert out == "hello world"


from pydantic import BaseModel


class _Greeting(BaseModel):
    greeting: str
    excitement: int


async def test_call_anthropic_validates_against_schema(monkeypatch):
    _patch_anthropic(monkeypatch, '{"greeting": "hi", "excitement": 3}')
    client = LLMClient("anthropic", "claude-haiku-4-5")
    resp = await client.call("greet me", _Greeting)
    assert isinstance(resp.parsed, _Greeting)
    assert resp.parsed.greeting == "hi"
    assert resp.parse_attempts == 1


async def test_call_retries_on_validation_failure(monkeypatch):
    """First response is malformed; client retries and second response parses."""
    bad = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="not json at all")],
        usage=SimpleNamespace(input_tokens=10, output_tokens=2),
    )
    good = SimpleNamespace(
        content=[SimpleNamespace(type="text", text='{"greeting":"hi","excitement":3}')],
        usage=SimpleNamespace(input_tokens=10, output_tokens=2),
    )
    create_mock = MagicMock(side_effect=[bad, good])

    class FakeAnthropic:
        def __init__(self, **_):
            self.messages = SimpleNamespace(create=create_mock)

    monkeypatch.setattr("app.llm.anthropic.Anthropic", FakeAnthropic)
    client = LLMClient("anthropic", "claude-haiku-4-5")
    resp = await client.call("greet me", _Greeting)
    assert resp.parsed.greeting == "hi"
    assert resp.parse_attempts == 2
    assert create_mock.call_count == 2


async def test_call_raises_after_max_attempts(monkeypatch):
    bad = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="garbage")],
        usage=SimpleNamespace(input_tokens=10, output_tokens=2),
    )

    class FakeAnthropic:
        def __init__(self, **_):
            self.messages = SimpleNamespace(create=MagicMock(return_value=bad))

    monkeypatch.setattr("app.llm.anthropic.Anthropic", FakeAnthropic)
    client = LLMClient("anthropic", "claude-haiku-4-5")
    with pytest.raises(RuntimeError, match="failed to produce valid output"):
        await client.call("greet me", _Greeting)
