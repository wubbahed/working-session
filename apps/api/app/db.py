"""Database: engine, session, tables.

Two tables, both SQLModel + SQLite JSON columns. `create_all` is invoked from
the FastAPI lifespan in `app/main.py` — no Alembic, no migrations.
"""
from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any, AsyncIterator
from uuid import UUID, uuid4

from sqlalchemy import JSON, Column, DateTime
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import Field, SQLModel


DATABASE_URL = os.environ.get(
    "DATABASE_URL", "sqlite+aiosqlite:///./dev.db"
)

engine = create_async_engine(DATABASE_URL, future=True)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as s:
        yield s


def _now() -> datetime:
    return datetime.now(UTC)


class RawRecord(SQLModel, table=True):
    __tablename__ = "raw_record"

    id: int | None = Field(default=None, primary_key=True)
    source: str = Field(index=True)
    data: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    meta: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(
        default_factory=_now, sa_column=Column(DateTime, nullable=False)
    )


class Run(SQLModel, table=True):
    __tablename__ = "run"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    kind: str = Field(index=True)
    input: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    output: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    meta: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    status: str = Field(default="pending", index=True)
    error: str | None = Field(default=None)
    created_at: datetime = Field(
        default_factory=_now, sa_column=Column(DateTime, nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=_now, sa_column=Column(DateTime, nullable=False)
    )
