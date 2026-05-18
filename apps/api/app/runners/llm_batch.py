"""Run a prompt template over a list of inputs, emit per-item progress.

input shapes (either is valid):
    {provider, model, prompt_template, inputs: list[Any]}
    {provider, model, prompt_template, record_ids: list[int]}

`prompt_template` must contain the literal substring `{input}`, which is
replaced per-item with the (json-encoded if non-string) record. We use
`.replace` rather than `str.format` so templates can contain literal braces
(JSON examples, code samples) without crashing.

output shape:
    {"results": [{"input": <item>, "text": <model output>}, ...]}
"""
from __future__ import annotations

import json
from typing import Any

from sqlmodel import select

from app.db import RawRecord, SessionLocal
from app.llm import LLMClient
from app.runners import register


async def _resolve_inputs(input: dict) -> list[Any]:
    if "inputs" in input:
        return list(input["inputs"])
    if "record_ids" in input:
        ids = list(input["record_ids"])
        async with SessionLocal() as session:
            result = await session.execute(select(RawRecord).where(RawRecord.id.in_(ids)))
            rows = result.scalars().all()
        by_id = {r.id: r for r in rows}
        return [by_id[i].data for i in ids if i in by_id]
    raise ValueError("llm_batch input must include either 'inputs' or 'record_ids'")


@register("llm_batch")
async def llm_batch(input: dict, on_progress) -> dict:
    provider = input["provider"]
    model = input["model"]
    template = input["prompt_template"]
    if "{input}" not in template:
        raise ValueError("prompt_template must contain the literal substring '{input}'")
    items = await _resolve_inputs(input)

    client = LLMClient(provider, model)
    results: list[dict] = []
    total = len(items)

    for idx, item in enumerate(items):
        formatted_input = item if isinstance(item, str) else json.dumps(item)
        prompt = template.replace("{input}", formatted_input)
        text = await client.call_text(prompt)
        result = {"input": item, "text": text}
        results.append(result)
        await on_progress(
            {"type": "progress", "index": idx, "total": total, "result": result}
        )

    return {"results": results}
