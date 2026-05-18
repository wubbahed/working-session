"""In-memory pub/sub for job progress events.

Single-process by design. For multi-worker, swap for Redis pub/sub or Postgres
LISTEN/NOTIFY.
"""
from __future__ import annotations

import asyncio
from typing import AsyncIterator
from uuid import UUID


class JobStore:
    def __init__(self) -> None:
        self._queues: dict[UUID, asyncio.Queue] = {}

    def create(self, job_id: UUID) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._queues[job_id] = q
        return q

    async def publish(self, job_id: UUID, event: dict) -> None:
        if q := self._queues.get(job_id):
            await q.put(event)

    async def subscribe(self, job_id: UUID) -> AsyncIterator[dict]:
        q = self._queues.get(job_id)
        if q is None:
            return
        try:
            while True:
                event = await q.get()
                yield event
                if event.get("type") in {"done", "error"}:
                    break
        finally:
            self._queues.pop(job_id, None)


job_store = JobStore()
