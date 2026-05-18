# apps/api — backend rules

FastAPI + SQLModel + aiosqlite + sse-starlette. Single uvicorn process against a SQLite file (`dev.db`). No Postgres, no Alembic, no Docker.

## Flat layout

```
app/
  main.py            FastAPI app, lifespan (create_all), CORS, /health
  db.py              SQLModel tables (raw_record, run) + engine + get_session
  llm.py             slim multi-provider client (Anthropic, OpenAI, Gemini)
  jobs.py            in-memory JobStore for SSE progress
  ingest.py          CLI: `just ingest <path>` → python -m app.ingest
  routes/
    raw.py           /api/v1/raw endpoints
    runs.py          /api/v1/runs endpoints + /stream SSE
  runners/
    __init__.py      @register decorator + registry dict
    llm_call.py      one-off LLM prompt → text
    llm_batch.py     prompt template over inputs or record_ids
```

No `models/`, `repositories/`, `services/`, `schemas/`. Pydantic request/response bodies live next to their routes.

## Adding an endpoint

1. Edit or add a SQLModel in [app/db.py](app/db.py).
2. If schema changed: `just reset-db` (or `rm apps/api/dev.db`). Tables recreate on next API start.
3. Add the route handler in [app/routes/](app/routes/) — query inline, no repo/service layer.
4. Register the router in [app/main.py](app/main.py).
5. If the response shape is new, add a TS type to [apps/web/src/lib/api.ts](../web/src/lib/api.ts).

## Adding a new test type

1. Create a file in [app/runners/](app/runners/), e.g. `summarize.py`.
2. Define `async def summarize(input: dict, on_progress) -> dict:` decorated with `@register("summarize")`.
3. Import it from [app/runners/__init__.py](app/runners/__init__.py) so the decorator runs at startup.
4. POST to `/api/v1/runs` with `{"kind": "summarize", "input": ...}`.

No schema migration, no new tables. The result lands in the existing `run` table with `kind="summarize"`.

## Run lifecycle

`POST /runs {kind, input}` returns `{run_id}` immediately. `_execute` runs as a background task, updating the `run` row (`pending` → `running` → `done`/`error`) and publishing progress to the `JobStore`. The frontend subscribes via `GET /runs/{id}/stream` for live updates and re-fetches `GET /runs/{id}` for the persisted final state.

## Async session

Always `await session.execute(select(Model))`, then `result.scalars().all()`. Sessions come from the `get_session` dependency in [app/db.py](app/db.py).

## Tables (JSON-first)

- `raw_record` — landing table for ingested JSON. Columns: `source` (indexed kind tag), `data` (JSON), `meta` (JSON: `{filename, dir, file_kind, record_index}`).
- `run` — generic test primitive. Columns: `id` (UUID), `kind` (indexed), `input` (JSON), `output` (JSON, nullable), `meta` (JSON, runner-supplied — `{latency_ms, ...}`), `status`, `error`, `created_at`, `updated_at`.

Ingest: `just ingest <path>` — file or directory, recursive, handles single-object / JSON array / NDJSON automatically. Filename's leading non-numeric prefix becomes the `source`. Use `--prefix <dataset>` to namespace, `--replace` to wipe matching sources first. The CLI also runs `create_all` on startup, so it works on a fresh `dev.db` without first booting the API.

## LLM client

`from app.llm import LLMClient`. Multi-provider (Anthropic, OpenAI, Gemini). Methods:

- `await client.call_text(prompt, temperature=0.0)` → `str` (no schema)
- `await client.call(prompt, response_schema, temperature=0.0)` → `ParsedResponse` with `.parsed`, `.raw`, `.tokens_in`, `.tokens_out`, `.latency_ms`, `.parse_attempts`

No caching, no cost tracking. Blocking SDK calls run via `asyncio.to_thread`. Validation failures retry up to 3 times with the error appended to the prompt.

## Settings

API keys read via `os.environ.get("ANTHROPIC_API_KEY")` etc. `.env` is loaded once at import time by `python-dotenv` in [app/main.py](app/main.py). No `pydantic-settings`.

## Tests

`just test` → `pytest`. Async fixtures in [tests/conftest.py](tests/conftest.py): in-memory SQLite (`engine`, `session_maker`, `session`) and an `httpx.AsyncClient` (`client`) with `get_session` overridden. LLM tests monkeypatch the SDK clients at the boundary — no real API calls.

Background-task tests (`test_routes_runs.py`) use a `runs_uses_test_db` fixture that monkeypatches `app.routes.runs.SessionLocal` so `_execute`'s sessions share the test's in-memory DB.
