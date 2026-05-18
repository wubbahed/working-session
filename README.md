# Working Session

Polyglot monorepo built for a half-day live coding session. FastAPI + SQLite + React, optimized for speed of iteration. See [CLAUDE.md](CLAUDE.md) for the rules.

## Prereqs

`brew install just uv pnpm overmind` — then create a `.env` with `ANTHROPIC_API_KEY=...` (and optionally `OPENAI_API_KEY`, `GOOGLE_API_KEY`) if you need live LLM calls.

## Quick start

```bash
just install              # one-time: Python + JS deps
just ingest sample_data/  # load JSON into raw_record
just start                # api :8000 + web :5173 (overmind)
```

Stop with Ctrl+C. Wipe SQLite with `just reset-db`. Run tests with `just test`.

## Where to look next

- [CLAUDE.md](CLAUDE.md), [apps/api/CLAUDE.md](apps/api/CLAUDE.md), [apps/web/CLAUDE.md](apps/web/CLAUDE.md) — workspace rules
