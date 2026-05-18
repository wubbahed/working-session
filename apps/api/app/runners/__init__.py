"""Runner registry.

A runner is an async function:
    async def runner(input: dict, on_progress: Callable[[dict], Awaitable[None]]) -> dict

Register it with the `@register("kind")` decorator. The route handler looks up
the runner by `kind` and invokes it with the request's input plus a progress
callback that publishes to the JobStore.

New test types are added by creating a file in this package, decorating an
async function with `@register("kind")`, and importing the new module here so
the decorator runs at startup.
"""
from __future__ import annotations

from typing import Awaitable, Callable

ProgressFn = Callable[[dict], Awaitable[None]]
RunnerFn = Callable[[dict, ProgressFn], Awaitable[dict]]

_runners: dict[str, RunnerFn] = {}


def register(kind: str):
    def deco(fn: RunnerFn) -> RunnerFn:
        _runners[kind] = fn
        return fn

    return deco


def get(kind: str) -> RunnerFn:
    if kind not in _runners:
        raise KeyError(f"Unknown runner kind: {kind!r}")
    return _runners[kind]


def list_kinds() -> list[str]:
    return sorted(_runners)


# Side-effect imports register their kinds. Add new runner modules here.
from app.runners import llm_call, llm_batch, key_taxonomy  # noqa: E402, F401
