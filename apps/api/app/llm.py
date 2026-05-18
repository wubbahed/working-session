"""Multi-provider LLM client with Pydantic-validated structured outputs.

Supports Anthropic (Claude), OpenAI (GPT), and Google (Gemini). Each call:
- prompts the model to emit JSON matching a Pydantic schema
- validates with Pydantic and retries on parse/validation failure
- records latency and tokens on the returned ParsedResponse

`call_text` is the no-schema variant for ad-hoc prompts.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

try:
    import anthropic
except ImportError:
    anthropic = None  # type: ignore[assignment]

try:
    import openai
except ImportError:
    openai = None  # type: ignore[assignment]

try:
    from google import genai
    from google.genai import types as genai_types
except ImportError:
    genai = None  # type: ignore[assignment]
    genai_types = None  # type: ignore[assignment]


_DEFAULT_MAX_TOKENS = 16000
_MAX_PARSE_ATTEMPTS = 3


@dataclass
class ParsedResponse:
    parsed: Any
    raw: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    parse_attempts: int


def _strip_fences(text: str) -> str:
    text = text.strip()
    if not text.startswith("```"):
        return text
    lines = text.split("\n")[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _json_instruction(schema: type[BaseModel]) -> str:
    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    return (
        "Respond with a single JSON object matching the schema below. "
        "Output ONLY the JSON — no prose, no markdown fences, no preamble.\n\n"
        f"Schema:\n{schema_json}"
    )


class LLMClient:
    def __init__(self, provider: str, model: str) -> None:
        self.provider = provider
        self.model = model
        self._client = self._build_client()

    @property
    def label(self) -> str:
        return f"{self.provider}:{self.model}"

    def _build_client(self) -> Any:
        if self.provider == "anthropic":
            if anthropic is None:
                raise RuntimeError("anthropic SDK not installed")
            return anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY") or None)
        if self.provider == "openai":
            if openai is None:
                raise RuntimeError("openai SDK not installed")
            return openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY") or None)
        if self.provider == "gemini":
            if genai is None:
                raise RuntimeError("google-genai SDK not installed")
            return genai.Client(api_key=os.environ.get("GOOGLE_API_KEY") or None)
        raise ValueError(f"Unknown provider: {self.provider!r}")

    async def call_text(self, prompt: str, temperature: float = 0.0) -> str:
        """Plain text completion. No schema, no retries. Returns raw model output."""
        raw, _, _ = await asyncio.to_thread(self._dispatch_text, prompt, temperature)
        return raw

    async def call(
        self,
        prompt: str,
        response_schema: type[BaseModel],
        temperature: float = 0.0,
    ) -> ParsedResponse:
        """Structured output. Retries up to _MAX_PARSE_ATTEMPTS on validation failure."""
        current_prompt = self._compose_prompt(prompt, response_schema)
        last_error: Exception | None = None
        for attempt in range(1, _MAX_PARSE_ATTEMPTS + 1):
            t0 = time.perf_counter()
            try:
                parsed, raw, tin, tout = await asyncio.to_thread(
                    self._dispatch_parsed, current_prompt, response_schema, temperature
                )
            except (ValidationError, json.JSONDecodeError, ValueError) as e:
                last_error = e
                current_prompt = (
                    self._compose_prompt(prompt, response_schema)
                    + f"\n\nYour previous response failed validation: {e}\n"
                    "Return ONLY valid JSON matching the schema."
                )
                continue

            return ParsedResponse(
                parsed=parsed,
                raw=raw,
                model=self.label,
                tokens_in=tin,
                tokens_out=tout,
                latency_ms=int((time.perf_counter() - t0) * 1000),
                parse_attempts=attempt,
            )

        raise RuntimeError(
            f"{self.label}: failed to produce valid output after "
            f"{_MAX_PARSE_ATTEMPTS} attempts: {last_error}"
        )

    def _compose_prompt(self, prompt: str, schema: type[BaseModel]) -> str:
        return f"{prompt}\n\n{_json_instruction(schema)}"

    def _dispatch_parsed(
        self, prompt: str, schema: type[BaseModel], temperature: float
    ) -> tuple[Any, str, int, int]:
        raw, tin, tout = self._dispatch_text(prompt, temperature)
        parsed = schema.model_validate_json(raw)
        return parsed, raw, tin, tout

    def _dispatch_text(self, prompt: str, temperature: float) -> tuple[str, int, int]:
        if self.provider == "anthropic":
            return self._call_anthropic_text(prompt, temperature)
        if self.provider == "openai":
            return self._call_openai_text(prompt, temperature)
        if self.provider == "gemini":
            return self._call_gemini_text(prompt, temperature)
        raise ValueError(f"Unknown provider: {self.provider!r}")

    def _call_anthropic_text(self, prompt: str, temperature: float) -> tuple[str, int, int]:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": _DEFAULT_MAX_TOKENS,
            "messages": [{"role": "user", "content": prompt}],
        }
        # Opus 4.7 (and other extended-thinking variants whose names contain "opus-4-7")
        # rejects the `temperature` param with a 400.
        if "opus-4-7" not in self.model:
            kwargs["temperature"] = temperature
        resp = self._client.messages.create(**kwargs)
        raw = _strip_fences(
            next((b.text for b in resp.content if getattr(b, "type", None) == "text"), "")
        )
        return raw, resp.usage.input_tokens, resp.usage.output_tokens

    def _call_openai_text(self, prompt: str, temperature: float) -> tuple[str, int, int]:
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
        )
        raw = _strip_fences(resp.choices[0].message.content or "")
        usage = resp.usage
        return raw, usage.prompt_tokens, usage.completion_tokens

    def _call_gemini_text(self, prompt: str, temperature: float) -> tuple[str, int, int]:
        config = genai_types.GenerateContentConfig(temperature=temperature)
        resp = self._client.models.generate_content(
            model=self.model, contents=prompt, config=config
        )
        raw = _strip_fences(resp.text or "")
        usage = resp.usage_metadata
        tin = getattr(usage, "prompt_token_count", 0) or 0
        tout = getattr(usage, "candidates_token_count", 0) or 0
        return raw, tin, tout
