"""Smoke tests for the FastAPI app shell."""
from __future__ import annotations


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


async def test_openapi_includes_expected_operation_ids(client):
    r = await client.get("/openapi.json")
    assert r.status_code == 200
    spec = r.json()
    op_ids: set[str] = set()
    for path in spec["paths"].values():
        for method in path.values():
            if "operationId" in method:
                op_ids.add(method["operationId"])
    expected = {
        "list_raw_records",
        "list_raw_sources",
        "count_raw_records",
        "get_raw_record",
        "list_runners",
        "start_run",
        "list_runs",
        "get_run",
    }
    assert expected.issubset(op_ids), f"missing: {expected - op_ids}"
