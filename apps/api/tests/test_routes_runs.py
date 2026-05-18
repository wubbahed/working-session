"""HTTP tests for /api/v1/runs and /api/v1/runners."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest_asyncio
from sqlmodel import select

from app.db import Run


@pytest_asyncio.fixture
async def runs_uses_test_db(monkeypatch, session_maker):
    """Force `app.routes.runs.SessionLocal` to use the test's in-memory engine."""

    @asynccontextmanager
    async def fake_session_local():
        async with session_maker() as s:
            yield s

    monkeypatch.setattr("app.routes.runs.SessionLocal", fake_session_local)


async def test_list_runners_includes_built_ins(client):
    r = await client.get("/api/v1/runners")
    assert r.status_code == 200
    kinds = r.json()
    assert "llm_call" in kinds
    assert "llm_batch" in kinds


async def test_start_run_returns_id_and_persists(
    client, session_maker, runs_uses_test_db, monkeypatch
):
    fake_call_text = AsyncMock(return_value="ok!")

    class FakeLLMClient:
        def __init__(self, provider, model):
            self.call_text = fake_call_text

    monkeypatch.setattr("app.runners.llm_call.LLMClient", FakeLLMClient)

    r = await client.post(
        "/api/v1/runs",
        json={
            "kind": "llm_call",
            "input": {"provider": "anthropic", "model": "x", "prompt": "hi"},
        },
    )
    assert r.status_code == 200
    run_id = r.json()["run_id"]
    assert isinstance(run_id, str)

    # Wait briefly for the background task to finish writing the result row.
    for _ in range(100):
        async with session_maker() as s:
            result = await s.execute(select(Run))
            rows = result.scalars().all()
            if rows and rows[0].status == "done":
                break
        await asyncio.sleep(0.02)

    async with session_maker() as s:
        result = await s.execute(select(Run))
        rows = result.scalars().all()
    assert len(rows) == 1
    assert rows[0].status == "done"
    assert rows[0].output == {"text": "ok!", "model": "anthropic:x"}


async def test_start_run_unknown_kind_returns_400(client):
    r = await client.post(
        "/api/v1/runs", json={"kind": "no_such_runner", "input": {}}
    )
    assert r.status_code == 400


async def test_get_run_by_id(client, session):
    from uuid import uuid4

    rid = uuid4()
    session.add(
        Run(id=rid, kind="llm_call", input={"prompt": "hi"}, status="done", output={"text": "x"})
    )
    await session.commit()

    r = await client.get(f"/api/v1/runs/{rid}")
    assert r.status_code == 200
    body = r.json()
    assert body["kind"] == "llm_call"
    assert body["status"] == "done"
    assert body["output"] == {"text": "x"}


async def test_list_runs_filters_by_kind(client, session):
    from uuid import uuid4

    session.add_all([
        Run(id=uuid4(), kind="llm_call", input={}, status="done"),
        Run(id=uuid4(), kind="llm_batch", input={}, status="done"),
    ])
    await session.commit()

    r = await client.get("/api/v1/runs?kind=llm_call")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 1
    assert rows[0]["kind"] == "llm_call"
