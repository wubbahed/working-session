"""Single-shot LLM call runner.

input shape:
    {"provider": "anthropic", "model": "claude-haiku-4-5", "prompt": "..."}
output shape:
    {"text": str, "model": "provider:model"}
"""
from __future__ import annotations

from app.llm import LLMClient
from app.runners import register


@register("llm_call")
async def llm_call(input: dict, on_progress) -> dict:
    provider = input["provider"]
    model = input["model"]
    prompt = input["prompt"]
    client = LLMClient(provider, model)
    text = await client.call_text(prompt)
    return {"text": text, "model": f"{provider}:{model}"}
