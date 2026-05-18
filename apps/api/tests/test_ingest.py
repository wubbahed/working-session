"""Ingest CLI: file_kind derivation, _iter_records for JSON / NDJSON / arrays."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlmodel import select

from app.db import RawRecord
from app.ingest import _iter_records, file_kind, ingest


def test_file_kind_strips_date_and_index():
    assert file_kind(Path("extract_result_2026-05-12.json")) == "extract_result"
    assert file_kind(Path("extract_result_2026-05-12 (2).json")) == "extract_result"
    assert file_kind(Path("parse-v3.json")) == "parse"
    assert file_kind(Path("simple.json")) == "simple"


def test_iter_records_single_object(tmp_path):
    p = tmp_path / "one.json"
    p.write_text(json.dumps({"a": 1}))
    records = list(_iter_records(p))
    assert records == [(0, {"a": 1})]


def test_iter_records_array(tmp_path):
    p = tmp_path / "arr.json"
    p.write_text(json.dumps([{"a": 1}, {"b": 2}]))
    records = list(_iter_records(p))
    assert records == [(0, {"a": 1}), (1, {"b": 2})]


def test_iter_records_ndjson(tmp_path):
    p = tmp_path / "lines.ndjson"
    p.write_text('{"a":1}\n{"a":2}\n')
    records = list(_iter_records(p))
    assert records == [(0, {"a": 1}), (1, {"a": 2})]


async def test_ingest_writes_rows(tmp_path, session, monkeypatch):
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def fake_session_maker():
        yield session

    monkeypatch.setattr("app.ingest.SessionLocal", fake_session_maker)

    f = tmp_path / "extract_result_2026-05-12.json"
    f.write_text(json.dumps([{"id": 1}, {"id": 2}]))

    await ingest(f)

    result = await session.execute(select(RawRecord))
    rows = result.scalars().all()
    assert len(rows) == 2
    assert {r.source for r in rows} == {"extract_result"}
    assert {r.data["id"] for r in rows} == {1, 2}
    assert rows[0].meta["filename"] == f.name
