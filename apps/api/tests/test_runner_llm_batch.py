"""llm_batch runner: a prompt template over N inputs, emits per-item progress."""
from __future__ import annotations

from unittest.mock import AsyncMock

from app.db import RawRecord
from app.runners.llm_batch import llm_batch


async def test_llm_batch_inline_inputs(monkeypatch):
    fake_call_text = AsyncMock(side_effect=["A1", "A2", "A3"])

    class FakeLLMClient:
        def __init__(self, provider, model):
            self.call_text = fake_call_text

    monkeypatch.setattr("app.runners.llm_batch.LLMClient", FakeLLMClient)

    progress: list[dict] = []

    async def on_progress(e):
        progress.append(e)

    out = await llm_batch(
        {
            "provider": "anthropic",
            "model": "claude-haiku-4-5",
            "prompt_template": "answer: {input}",
            "inputs": ["a", "b", "c"],
        },
        on_progress,
    )
    assert out == {"results": [
        {"input": "a", "text": "A1"},
        {"input": "b", "text": "A2"},
        {"input": "c", "text": "A3"},
    ]}
    assert [e["index"] for e in progress] == [0, 1, 2]
    assert all(e["total"] == 3 for e in progress)


async def test_llm_batch_record_ids_loads_from_db(monkeypatch, session):
    """When `record_ids` is provided, the runner pulls those raw_record rows."""
    session.add_all([
        RawRecord(source="x", data={"name": "alpha"}, meta={}),
        RawRecord(source="x", data={"name": "beta"}, meta={}),
    ])
    await session.commit()

    # Build a session_maker that yields *this* test session so the runner can use it.
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def fake_session_maker():
        yield session

    monkeypatch.setattr("app.runners.llm_batch.SessionLocal", fake_session_maker)

    fake_call_text = AsyncMock(side_effect=["got alpha", "got beta"])

    class FakeLLMClient:
        def __init__(self, provider, model):
            self.call_text = fake_call_text

    monkeypatch.setattr("app.runners.llm_batch.LLMClient", FakeLLMClient)

    async def on_progress(e):
        pass

    out = await llm_batch(
        {
            "provider": "anthropic",
            "model": "claude-haiku-4-5",
            "prompt_template": "describe: {input}",
            "record_ids": [1, 2],
        },
        on_progress,
    )
    assert len(out["results"]) == 2
    assert out["results"][0]["text"] == "got alpha"
