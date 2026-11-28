"""Tests for action allowlist enforcement and audit row recording."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.actions.allowlist import ActionNotAllowed, execute_action
from app.db import get_conn


def test_allowed_actions_succeed_and_audit(isolated_env: Path) -> None:
    run_id = "run-allow-1"
    email_id = "em-1"

    # Test allowed action: quarantine
    act = execute_action(
        run_id=run_id,
        email_id=email_id,
        action_type="quarantine",
        target=email_id,
        detail={"reason": "test"},
    )
    assert act.status == "applied"
    assert act.action_type == "quarantine"

    # Verify audit rows: must have called and received
    with get_conn(isolated_env) as conn:
        rows = conn.execute(
            "SELECT node, kind, payload_json FROM audit WHERE run_id = ? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
        assert len(rows) == 2
        assert rows[0]["kind"] == "called"
        assert rows[1]["kind"] == "received"

        # Verify action row written
        act_row = conn.execute("SELECT * FROM actions WHERE email_id = ?", (email_id,)).fetchone()
        assert act_row is not None
        assert act_row["action_type"] == "quarantine"


@pytest.mark.parametrize(
    "forbidden_type",
    [
        "send_email",
        "delete_email",
        "fetch_url",
        "fill_form",
        "send",
        "delete",
        "arbitrary_execution",
    ],
)
def test_forbidden_actions_raise_and_record_blocked(
    isolated_env: Path, forbidden_type: str
) -> None:
    run_id = "run-forbidden-1"
    email_id = "em-forbidden-1"

    with pytest.raises(ActionNotAllowed) as exc_info:
        execute_action(
            run_id=run_id,
            email_id=email_id,
            action_type=forbidden_type,
            target=email_id,
        )

    assert "forbidden" in str(exc_info.value).lower()

    # Verify audit table recorded a 'blocked' row
    with get_conn(isolated_env) as conn:
        row = conn.execute(
            "SELECT node, kind, payload_json FROM audit WHERE run_id = ? AND kind = 'blocked'",
            (run_id,),
        ).fetchone()
        assert row is not None
        assert row["node"] == "allowlist"
        payload = json.loads(row["payload_json"])
        assert payload["action_type"] == forbidden_type
