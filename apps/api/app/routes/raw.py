"""GET /api/v1/raw — raw_record listing, filtering, and drilldown."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import func, select

from app.db import RawRecord, get_session

router = APIRouter(prefix="/raw", tags=["raw"])


@router.get("", operation_id="list_raw_records")
async def list_raw(
    source: str | None = None,
    limit: int = 50,
    session: AsyncSession = Depends(get_session),
) -> list[RawRecord]:
    stmt = select(RawRecord)
    if source is not None:
        stmt = stmt.where(RawRecord.source == source)
    result = await session.execute(stmt.order_by(RawRecord.id).limit(limit))
    return list(result.scalars().all())


@router.get("/sources", operation_id="list_raw_sources")
async def list_sources(
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    """All distinct sources with their row counts. Use this to triage a fresh dump."""
    stmt = (
        select(RawRecord.source, func.count())
        .group_by(RawRecord.source)
        .order_by(RawRecord.source)
    )
    result = await session.execute(stmt)
    return [{"source": s, "count": n} for s, n in result.all()]


@router.get("/count", operation_id="count_raw_records")
async def count_raw(
    source: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> dict:
    stmt = select(func.count()).select_from(RawRecord)
    if source is not None:
        stmt = stmt.where(RawRecord.source == source)
    result = await session.execute(stmt)
    return {"count": result.scalar() or 0}


@router.get("/{record_id}", operation_id="get_raw_record")
async def get_raw(
    record_id: int,
    session: AsyncSession = Depends(get_session),
) -> RawRecord:
    rec = await session.get(RawRecord, record_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="raw record not found")
    return rec
