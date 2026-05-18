# Working Session

Polyglot monorepo built for a 90-minute live coding interview. The interview starts from an unknown JSON dump and builds features on top. Optimize for speed of iteration over hardening — but keep the production shape visible.

## Stack (locked — do not substitute)

- **Monorepo**: pnpm workspace + uv workspace.
- **Python**: uv (not Poetry, not pip).
- **API**: FastAPI + SQLModel + aiosqlite + sse-starlette. Flat layout (no repo/service layers).
- **Database**: SQLite (`apps/api/dev.db`). `create_all` on startup — no Alembic. JSON1 for unknown data.
- **Frontend**: Vite + React 19 + TypeScript + TanStack Query + TanStack Router (file-based) + MUI Joy.
- **TS client**: hand-written `apps/web/src/lib/api.ts` — one fetcher + two React Query helpers + shared types. No orval, no separate package.
- **Background work**: `asyncio.create_task` + in-memory `JobStore` + SSE.
- **LLM**: multi-provider client (Anthropic, OpenAI, Gemini) in [apps/api/app/llm.py](apps/api/app/llm.py).
- **Dev**: `just` (justfile) + `overmind` (Procfile).

Out of scope: Docker, Postgres, Alembic, Celery/arq/Redis, real auth.

## Feature loop

1. Add or edit a `SQLModel` in [apps/api/app/db.py](apps/api/app/db.py) — or add a new test type by writing one file under [apps/api/app/runners/](apps/api/app/runners/).
2. If schema changed: `just reset-db` (interview data is throwaway).
3. Add a route handler in [apps/api/app/routes/](apps/api/app/routes/).
4. If the response shape is new, add a TypeScript type to [apps/web/src/lib/api.ts](apps/web/src/lib/api.ts).
5. Use `useApi`/`useApiMutation` from `lib/api.ts` in a route under [apps/web/src/routes/](apps/web/src/routes/).

## When in doubt

- Unknown data → `just ingest <path>`. Triage with `/api/v1/raw/sources`.
- Adding a new "test type" = one new file under `app/runners/`, decorated with `@register("kind")`. POST to `/api/v1/runs` with `{"kind": "<name>", "input": ...}` to run it.
- Calling the API from the frontend = `useApi<T>(['key'], '/path')` for GETs, `useApiMutation<Body, Response>('/path')` for POSTs. Both live in [apps/web/src/lib/api.ts](apps/web/src/lib/api.ts).

## Per-workspace rules

- Backend → [apps/api/CLAUDE.md](apps/api/CLAUDE.md)
- Frontend → [apps/web/CLAUDE.md](apps/web/CLAUDE.md)

## Common just recipes

`just start` (api + web via overmind), `just stop` (tear down overmind), `just reset-db` (wipe SQLite), `just api`, `just web`, `just install`, `just ingest path/to/dump.json`, `just test`, `just fmt`.
