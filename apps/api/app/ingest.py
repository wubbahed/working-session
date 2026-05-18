"""Ingest JSON / NDJSON files (or a directory tree of them) into raw_record.

Each output row in raw_record has:
  - data:   the parsed object (object / one element of an array / one NDJSON line)
  - source: a clean "kind" tag derived from the filename
  - meta:   {filename, dir, file_kind, record_index} for tracing back to disk

Usage:
  python -m app.ingest path/to/file.json
  python -m app.ingest path/to/dir/                  # walks recursively
  python -m app.ingest path/to/dir/ --prefix dump_a  # source = "dump_a/<kind>"
  python -m app.ingest path/to/dir/ --replace        # delete matching sources first
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete
from sqlmodel import SQLModel

from app.db import RawRecord, SessionLocal, engine


SUPPORTED_EXTS = {".json", ".jsonl", ".ndjson"}

# Strip trailing date/index/version noise so multiple files of the same kind
# collapse to one source. Examples that all become "extract_result":
#   extract_result_2026-05-12.json
#   extract_result_2026-05-12 (2).json
#   extract_result-v3.json
_KIND_STRIP_RE = re.compile(r"[\s_\-]*(\d|\(|v\d).*$")


def file_kind(path: Path) -> str:
    stem = path.stem.strip()
    kind = _KIND_STRIP_RE.sub("", stem).strip("_- ")
    return kind or stem


def _iter_records(path: Path):
    text = path.read_text()
    if path.suffix.lower() in {".jsonl", ".ndjson"}:
        for i, line in enumerate(_nonblank_lines(text)):
            yield i, json.loads(line)
        return

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        for i, line in enumerate(_nonblank_lines(text)):
            yield i, json.loads(line)
        return

    if isinstance(payload, list):
        for i, item in enumerate(payload):
            yield i, item
    else:
        yield 0, payload


def _nonblank_lines(text: str):
    for line in text.splitlines():
        s = line.strip()
        if s:
            yield s


@dataclass
class IngestPlan:
    files: list[Path]
    root: Path

    def rel_dir(self, p: Path) -> str:
        rel = p.relative_to(self.root if self.root.is_dir() else self.root.parent)
        return rel.parent.as_posix() if rel.parent != Path(".") else ""


def _gather(target: Path) -> IngestPlan:
    if target.is_file():
        return IngestPlan(files=[target], root=target)
    if not target.is_dir():
        raise SystemExit(f"path not found: {target}")
    files = sorted(
        p for p in target.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    if not files:
        raise SystemExit(f"no .json/.jsonl/.ndjson files found under {target}")
    return IngestPlan(files=files, root=target)


def _source_for(file: Path, plan: IngestPlan, prefix: str | None) -> str:
    kind = file_kind(file)
    parts = [p for p in [prefix, kind] if p]
    return "/".join(parts)


async def ingest(target: Path, prefix: str | None = None, replace: bool = False) -> None:
    plan = _gather(target)

    # Schema is normally created by the API's lifespan, but the CLI can run
    # against a fresh dev.db before the API has ever started.
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    sources_to_replace: set[str] = set()
    if replace:
        sources_to_replace = {_source_for(f, plan, prefix) for f in plan.files}

    counts: Counter[str] = Counter()
    total = 0
    async with SessionLocal() as session:
        if sources_to_replace:
            await session.execute(
                delete(RawRecord).where(RawRecord.source.in_(sources_to_replace))
            )

        for file in plan.files:
            source = _source_for(file, plan, prefix)
            kind = file_kind(file)
            rel_dir = plan.rel_dir(file)
            file_count = 0
            for idx, record in _iter_records(file):
                session.add(
                    RawRecord(
                        source=source,
                        data=record,
                        meta={
                            "filename": file.name,
                            "dir": rel_dir,
                            "file_kind": kind,
                            "record_index": idx,
                        },
                    )
                )
                file_count += 1
            counts[source] += file_count
            total += file_count
            print(f"  {file}: {file_count} record(s) → source='{source}'")

        await session.commit()

    print(f"\nloaded {total} record(s) across {len(plan.files)} file(s)")
    for source, n in sorted(counts.items()):
        print(f"  {source}: {n}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest JSON / NDJSON files (or a directory tree) into raw_record."
    )
    parser.add_argument("path", type=Path, help="file or directory")
    parser.add_argument(
        "--prefix",
        default=None,
        help='optional source prefix, e.g. "dump_a" → source becomes "dump_a/<kind>"',
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="delete existing rows with matching sources before inserting",
    )
    args = parser.parse_args()
    asyncio.run(ingest(args.path, prefix=args.prefix, replace=args.replace))


if __name__ == "__main__":
    main()
