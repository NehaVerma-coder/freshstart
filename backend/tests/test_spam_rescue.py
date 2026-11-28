"""Tests for Spam rescue: verified offers moved to Inbox and labeled Rescued (R9)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.agents.graph import process_email
from app.agents.schemas import Email
from app.db import get_conn


@pytest.mark.asyncio
async def test_genuine_offer_in_spam_rescued(isolated_env: Path) -> None:
    em = Email(
        id="tcs-offer-spam-1",
        message_hash="hash-spam-tcs",
        subject="TCS Campus Offer of Employment - Assistant System Engineer",
        sender="careers@tcs.com",
        sender_domain="tcs.com",
        date="Fri, 27 Nov 2026 09:30:00 +0530",
        body=(
            "Congratulations! TCS Campus offer. Report to NextStep portal by 5 Dec 2026. "
            "TCS never asks for any fee."
        ),
        headers={"Authentication-Results": "spf=pass; dkim=pass"},
        folder="SPAM",
    )

    run_id = "run-rescue-test"
    res = await process_email(run_id, em)

    verdict = res.get("verdict")
    assert verdict is not None
    assert verdict.verdict == "verified"

    actions = res.get("actions", [])
    action_types = [a.action_type for a in actions]
    assert "add_label" in action_types
    assert "rescue" in action_types

    # Verify action recorded in SQLite database
    with get_conn(isolated_env) as conn:
        rescue_row = conn.execute(
            "SELECT * FROM actions WHERE email_id = ? AND action_type = 'rescue'",
            (em.id,),
        ).fetchone()
        assert rescue_row is not None
        assert rescue_row["status"] == "applied"
