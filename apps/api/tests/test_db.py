"""Smoke tests for the SQLModel tables and async session helper."""
from __future__ import annotations

from uuid import uuid4

from sqlmodel import select

from app.db import RawRecord, Run


async def test_raw_record_round_trip(session):
    rec = RawRecord(source="extract_result", data={"k": "v"}, meta={"file": "x.json"})
    session.add(rec)
    await session.commit()

    result = await session.execute(select(RawRecord))
    rows = result.scalars().all()
    assert len(rows) == 1
    assert rows[0].source == "extract_result"
    assert rows[0].data == {"k": "v"}


async def test_run_round_trip(session):
    rid = uuid4()
    run = Run(
        id=rid,
        kind="llm_call",
        input={"prompt": "hi"},
        output=None,
        meta={},
        status="pending",
    )
    session.add(run)
    await session.commit()

    result = await session.execute(select(Run).where(Run.id == rid))
    fetched = result.scalars().one()
    assert fetched.kind == "llm_call"
    assert fetched.status == "pending"
    assert fetched.input == {"prompt": "hi"}
