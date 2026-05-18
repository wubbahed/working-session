"""Pub/sub round-trip for the in-memory JobStore."""
from __future__ import annotations

from uuid import uuid4

from app.jobs import JobStore


async def test_publish_then_subscribe_terminates_on_done():
    store = JobStore()
    job_id = uuid4()
    store.create(job_id)

    await store.publish(job_id, {"type": "progress", "index": 0})
    await store.publish(job_id, {"type": "done"})

    events = []
    async for evt in store.subscribe(job_id):
        events.append(evt)

    assert events == [{"type": "progress", "index": 0}, {"type": "done"}]


async def test_subscribe_missing_job_yields_nothing():
    store = JobStore()
    events = [e async for e in store.subscribe(uuid4())]
    assert events == []
