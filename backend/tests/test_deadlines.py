"""Tests for deadline extraction into Google Calendar in Asia/Kolkata timezone (R10)."""

from __future__ import annotations

from pathlib import Path

from app.actions.calendar import create_calendar_deadline
from app.db import get_conn


def test_create_calendar_deadline(isolated_env: Path) -> None:
    run_id = "run-cal-test"
    email_id = "wipro-offer-1"
    employer = "Wipro"
    deadline_text = "by 30 October 2026"

    res = create_calendar_deadline(
        run_id=run_id,
        email_id=email_id,
        employer=employer,
        deadline_text=deadline_text,
    )

    assert "Wipro" in res["title"]
    assert res["due_at"] is not None

    with get_conn(isolated_env) as conn:
        ev_row = conn.execute(
            "SELECT * FROM timeline_events WHERE email_id = ?", (email_id,)
        ).fetchone()
        assert ev_row is not None
        assert "Wipro" in ev_row["title"]
        assert ev_row["due_at"] is not None

        audit_row = conn.execute(
            "SELECT * FROM audit WHERE run_id = ? AND node = 'calendar' AND kind = 'received'",
            (run_id,),
        ).fetchone()
        assert audit_row is not None
