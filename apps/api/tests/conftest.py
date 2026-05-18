"""Shared pytest fixtures for the API test suite.

- `engine` / `session_maker` give async SQLite (in-memory) wired to SQLModel.
- `session` gives a single AsyncSession bound to a fresh schema per test.
- `client` gives an httpx.AsyncClient with the FastAPI app's get_session dependency
  overridden to use the test session.
"""
from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with eng.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    try:
        yield eng
    finally:
        await eng.dispose()


@pytest_asyncio.fixture
async def session_maker(engine):
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def session(session_maker) -> AsyncSession:
    async with session_maker() as s:
        yield s


@pytest_asyncio.fixture
async def client(session_maker):
    """FastAPI TestClient analogue that shares the test session_maker."""
    from app.db import get_session
    from app.main import app

    async def override_get_session():
        async with session_maker() as s:
            yield s

    app.dependency_overrides[get_session] = override_get_session
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()
