"""HTTP tests for /api/v1/raw endpoints."""
from __future__ import annotations

from app.db import RawRecord


async def test_list_raw_empty(client):
    r = await client.get("/api/v1/raw")
    assert r.status_code == 200
    assert r.json() == []


async def test_list_raw_filtered_by_source(client, session):
    session.add_all([
        RawRecord(source="a", data={"v": 1}, meta={}),
        RawRecord(source="a", data={"v": 2}, meta={}),
        RawRecord(source="b", data={"v": 3}, meta={}),
    ])
    await session.commit()

    r = await client.get("/api/v1/raw?source=a")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 2
    assert {row["source"] for row in rows} == {"a"}


async def test_list_sources_with_counts(client, session):
    session.add_all([
        RawRecord(source="a", data={}, meta={}),
        RawRecord(source="a", data={}, meta={}),
        RawRecord(source="b", data={}, meta={}),
    ])
    await session.commit()

    r = await client.get("/api/v1/raw/sources")
    assert r.status_code == 200
    body = r.json()
    by_source = {row["source"]: row["count"] for row in body}
    assert by_source == {"a": 2, "b": 1}


async def test_count_raw_with_filter(client, session):
    session.add_all([
        RawRecord(source="a", data={}, meta={}),
        RawRecord(source="b", data={}, meta={}),
    ])
    await session.commit()

    r = await client.get("/api/v1/raw/count?source=a")
    assert r.status_code == 200
    assert r.json() == {"count": 1}


async def test_get_raw_by_id(client, session):
    rec = RawRecord(source="a", data={"hi": "there"}, meta={})
    session.add(rec)
    await session.commit()
    await session.refresh(rec)

    r = await client.get(f"/api/v1/raw/{rec.id}")
    assert r.status_code == 200
    assert r.json()["data"] == {"hi": "there"}


async def test_get_raw_missing_returns_404(client):
    r = await client.get("/api/v1/raw/99999")
    assert r.status_code == 404
