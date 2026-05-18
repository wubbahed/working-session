"""POST /api/v1/runs — start a run, GET — query, /stream — SSE progress.

Execution flow:
    POST /runs {kind, input}
      → uuid4(), INSERT run (status=pending)
      → asyncio.create_task(_execute(run_id, kind, input))
      → return {run_id}

    _execute:
      UPDATE run SET status=running
      try:
        output = await runner(input, on_progress)
        UPDATE run SET status=done, output, meta={latency_ms}
      except:
        UPDATE run SET status=error, error=str(e)

The frontend opens an SSE connection to /runs/{id}/stream after the POST
resolves to receive per-item progress events, terminated by a `done` or
`error` event.
"""
from __future__ import annotations

import asyncio
import datetime
import json
import time
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from sse_starlette.sse import EventSourceResponse

from app import runners
from app.db import Run, SessionLocal, get_session
from app.jobs import job_store

router = APIRouter(tags=["runs"])


class StartRunRequest(BaseModel):
    kind: str
    input: dict[str, Any]


class StartRunResponse(BaseModel):
    run_id: UUID


@router.get("/runners", operation_id="list_runners")
async def list_runners() -> list[str]:
    return runners.list_kinds()


@router.post("/runs", response_model=StartRunResponse, operation_id="start_run")
async def start_run(
    req: StartRunRequest,
    session: AsyncSession = Depends(get_session),
) -> StartRunResponse:
    try:
        runner = runners.get(req.kind)
    except KeyError as e:
        raise HTTPException(status_code=400, detail=str(e))

    run_id = uuid4()
    session.add(Run(id=run_id, kind=req.kind, input=req.input, status="pending"))
    await session.commit()

    job_store.create(run_id)
    asyncio.create_task(_execute(run_id, runner, req.input))
    return StartRunResponse(run_id=run_id)


@router.get("/runs", operation_id="list_runs")
async def list_runs(
    kind: str | None = None,
    status: str | None = None,
    limit: int = 50,
    session: AsyncSession = Depends(get_session),
) -> list[Run]:
    stmt = select(Run)
    if kind is not None:
        stmt = stmt.where(Run.kind == kind)
    if status is not None:
        stmt = stmt.where(Run.status == status)
    result = await session.execute(stmt.order_by(Run.created_at.desc()).limit(limit))
    return list(result.scalars().all())


@router.get("/runs/{run_id}", operation_id="get_run")
async def get_run(
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> Run:
    run = await session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: UUID):
    async def gen():
        async for event in job_store.subscribe(run_id):
            yield {"data": json.dumps(event, default=str)}

    return EventSourceResponse(gen())


async def _execute(run_id: UUID, runner, input: dict) -> None:
    """Background task: run the runner, persist final state, publish terminal event."""
    t0 = time.perf_counter()

    async def on_progress(event: dict) -> None:
        await job_store.publish(run_id, event)

    async with SessionLocal() as session:
        await _update_status(session, run_id, "running")

    try:
        output = await runner(input, on_progress)
    except Exception as e:  # noqa: BLE001 — top-level isolation
        async with SessionLocal() as session:
            await _update_terminal(session, run_id, status="error", error=str(e))
        await job_store.publish(run_id, {"type": "error", "run_id": str(run_id), "error": str(e)})
        return

    latency_ms = int((time.perf_counter() - t0) * 1000)
    async with SessionLocal() as session:
        await _update_terminal(
            session,
            run_id,
            status="done",
            output=output,
            meta={"latency_ms": latency_ms},
        )
    await job_store.publish(run_id, {"type": "done", "run_id": str(run_id), "output": output})


async def _update_status(session: AsyncSession, run_id: UUID, status: str) -> None:
    run = await session.get(Run, run_id)
    if run is None:
        return
    run.status = status
    run.updated_at = datetime.datetime.now(datetime.UTC)
    await session.commit()


async def _update_terminal(
    session: AsyncSession,
    run_id: UUID,
    *,
    status: str,
    output: dict | None = None,
    error: str | None = None,
    meta: dict | None = None,
) -> None:
    run = await session.get(Run, run_id)
    if run is None:
        return
    run.status = status
    if output is not None:
        run.output = output
    if error is not None:
        run.error = error
    if meta is not None:
        run.meta = meta
    run.updated_at = datetime.datetime.now(datetime.UTC)
    await session.commit()
