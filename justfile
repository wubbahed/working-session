default:
    @just --list

# Spin up the whole stack: API + Web via overmind (foreground)
start: dev

# Tear it all down
stop:
    -overmind quit 2>/dev/null || true

# Run FastAPI on :8000
api:
    cd apps/api && uv run uvicorn app.main:app --reload --port 8000

# Run Vite on :5173
web:
    cd apps/web && pnpm dev

# Run api + web together (requires `brew install overmind`)
dev:
    overmind start

# Install everything
install:
    uv sync
    pnpm install

# Wipe the SQLite DB. Next API start will recreate tables.
reset-db:
    rm -f apps/api/dev.db apps/api/dev.db-journal apps/api/dev.db-wal apps/api/dev.db-shm

# Ingest a JSON file or directory into raw_record (recurses, handles NDJSON)
# Examples:
#   just ingest sample_data/
#   just ingest sample_data/ --prefix dump_a
#   just ingest sample_data/ --replace
ingest path *args:
    cd apps/api && uv run python -m app.ingest "{{absolute_path(path)}}" {{args}}

# Run pytest on the API
test:
    cd apps/api && uv run pytest

# Format
fmt:
    cd apps/api && uv run ruff format .
    cd apps/web && pnpm prettier --write src
