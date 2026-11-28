"""Tests for FastAPI endpoints: /runs, /kill, /kill/rearm, /audit, /emails/{id}/evidence."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.db import get_conn, write_audit
from app.services import killswitch


def test_start_run_and_get_run(client: TestClient) -> None:
    # POST /runs
    resp = client.post("/runs", json={"mailbox": "fixture", "privacy_mode": False})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    run_id = body["data"]["run_id"]
    assert body["data"]["status"] == "running"

    # GET /runs/{run_id}
    get_resp = client.get(f"/runs/{run_id}")
    assert get_resp.status_code == 200
    run_data = get_resp.json()
    assert run_data["success"] is True
    assert run_data["data"]["run"]["id"] == run_id


def test_kill_and_rearm_lifecycle(client: TestClient) -> None:
    # POST /kill
    kill_resp = client.post("/kill")
    assert kill_resp.status_code == 200
    kill_data = kill_resp.json()
    assert kill_data["success"] is True
    token = kill_data["data"]["token"]
    assert kill_data["data"]["locked"] is True

    # New run should be rejected with 423
    locked_run_resp = client.post("/runs", json={"mailbox": "fixture"})
    assert locked_run_resp.status_code == 423
    assert "lock active" in locked_run_resp.json()["error"]

    # Rearm with wrong token
    bad_rearm_resp = client.post("/kill/rearm", json={"token": "wrong-token"})
    assert bad_rearm_resp.status_code == 422

    # Rearm with correct token
    good_rearm_resp = client.post("/kill/rearm", json={"token": token})
    assert good_rearm_resp.status_code == 200
    assert good_rearm_resp.json()["data"]["locked"] is False

    # Now run succeeds again
    ok_run_resp = client.post("/runs", json={"mailbox": "fixture"})
    assert ok_run_resp.status_code == 200


def test_audit_pagination(client: TestClient, isolated_env: Path) -> None:
    killswitch.reset_for_tests()
    with get_conn(isolated_env) as conn:
        for i in range(5):
            write_audit(
                conn,
                run_id="run-audit-pagination",
                node="test_node",
                kind="decided",
                payload={"index": i},
            )

    resp = client.get("/audit?run_id=run-audit-pagination&limit=3")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data["rows"]) == 3
    assert data["next_cursor"] is not None

    # Next page
    resp2 = client.get(f"/audit?run_id=run-audit-pagination&limit=3&cursor={data['next_cursor']}")
    assert resp2.status_code == 200
    data2 = resp2.json()["data"]
    assert len(data2["rows"]) == 2
    assert data2["next_cursor"] is None
