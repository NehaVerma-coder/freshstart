"""Tests for silence detection (>= 30 days generates one follow-up draft, R11)."""

from __future__ import annotations

from pathlib import Path

from app.actions.followup import check_and_create_followup_draft
from app.db import get_conn


def test_followup_draft_created_for_stale_offer(isolated_env: Path) -> None:
    offer_id = "off-infosys"
    with get_conn(isolated_env) as conn:
        conn.execute(
            "INSERT INTO offers (id, email_id, employer, role, stage, last_mail_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                offer_id,
                "msg-infosys-stale",
                "Infosys",
                "Systems Engineer",
                "offer",
                "Thu, 15 Oct 2026 10:00:00 +0530",
            ),
        )

    # 15 Oct 2026 is > 30 days before late Nov 2026
    res = check_and_create_followup_draft(
        run_id="run-followup-test",
        offer_id=offer_id,
        employer="Infosys",
        role="Systems Engineer",
        recipient="hr@infosys.com",
        last_mail_date_str="Thu, 15 Oct 2026 10:00:00 +0530",
    )

    assert res is not None
    assert res["offer_id"] == offer_id
    assert res["days_silent"] >= 30

    # Verify second invocation does not create duplicate follow-up
    res_second = check_and_create_followup_draft(
        run_id="run-followup-test-2",
        offer_id=offer_id,
        employer="Infosys",
        role="Systems Engineer",
        recipient="hr@infosys.com",
        last_mail_date_str="Thu, 15 Oct 2026 10:00:00 +0530",
    )
    assert res_second is None


def test_followup_draft_ignored_for_recent_offer(isolated_env: Path) -> None:
    _ = isolated_env
    # Recent date: within 30 days
    res = check_and_create_followup_draft(
        run_id="run-followup-recent",
        offer_id="off-recent",
        employer="TCS",
        role="Assistant System Engineer",
        recipient="hr@tcs.com",
        last_mail_date_str="Fri, 27 Nov 2026 10:00:00 +0530",
    )
    assert res is None
