"""Runner registry — register, get, list."""
from __future__ import annotations

import pytest

from app import runners


async def test_register_and_get():
    @runners.register("_test_kind_a")
    async def runner_a(input, on_progress):
        return {"echo": input}

    assert runners.get("_test_kind_a") is runner_a
    assert "_test_kind_a" in runners.list_kinds()


def test_get_unknown_raises():
    with pytest.raises(KeyError):
        runners.get("_definitely_not_registered_kind_")
