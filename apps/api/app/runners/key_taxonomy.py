"""Build a taxonomy from the top-level keys of raw_record.data["result"].

input shape:
    {
        "source": "extract_result",
        "provider": "anthropic",
        "model": "claude-haiku-4-5",
    }

output shape:
    {
        "source": str,
        "record_count": int,
        "unique_keys": list[str],          # sorted
        "taxonomy": {                      # parsed from LLM
            "categories": [
                {"name": str, "description": str, "keys": list[str]}
            ]
        },
        "model": "provider:model",
        "latency_ms": int,
    }
"""
from __future__ import annotations

from pydantic import BaseModel
from sqlmodel import select

from app.db import RawRecord, SessionLocal
from app.llm import LLMClient
from app.runners import register


class Category(BaseModel):
    name: str
    description: str
    keys: list[str]


class Taxonomy(BaseModel):
    categories: list[Category]


@register("key_taxonomy")
async def key_taxonomy(input: dict, on_progress) -> dict:
    source = input["source"]
    provider = input["provider"]
    model = input["model"]

    async with SessionLocal() as session:
        result = await session.execute(
            select(RawRecord).where(RawRecord.source == source)
        )
        records = result.scalars().all()

    await on_progress(
        {"type": "progress", "stage": "fetched", "record_count": len(records)}
    )

    unique_keys: set[str] = set()
    for r in records:
        result_obj = r.data.get("result")
        if isinstance(result_obj, dict):
            unique_keys.update(result_obj.keys())
    keys_sorted = sorted(unique_keys)

    await on_progress(
        {"type": "progress", "stage": "keys_extracted", "key_count": len(keys_sorted)}
    )

    prompt = (
        "Group the following JSON object keys into a small set of semantic "
        "categories. Each key should appear in exactly one category. Return "
        "concise category names and one-sentence descriptions.\n\n"
        f"Keys:\n{chr(10).join('- ' + k for k in keys_sorted)}"
    )

    client = LLMClient(provider, model)
    parsed = await client.call(prompt, Taxonomy)

    return {
        "source": source,
        "record_count": len(records),
        "unique_keys": keys_sorted,
        "taxonomy": parsed.parsed.model_dump(),
        "model": f"{provider}:{model}",
        "latency_ms": parsed.latency_ms,
    }
