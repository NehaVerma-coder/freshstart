"""Google Calendar integration for offer deadlines (Asia/Kolkata)."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.config import get_settings
from app.db import get_conn, write_audit

KOLKATA_TZ = ZoneInfo("Asia/Kolkata")


def _get_access_token() -> str | None:
    token_path = Path(get_settings().google_token_path).expanduser()
    if not token_path.exists():
        return None
    try:
        import json

        data = json.loads(token_path.read_text(encoding="utf-8"))
        return data.get("access_token") or data.get("token")
    except Exception:
        return None


def create_calendar_deadline(
    run_id: str,
    email_id: str,
    employer: str,
    deadline_text: str,
    due_datetime: datetime | None = None,
) -> dict[str, Any]:
    """Create a Google Calendar event for an offer acceptance deadline."""
    now = datetime.now(KOLKATA_TZ)
    event_start = due_datetime or (now + timedelta(days=7))
    if event_start.tzinfo is None:
        event_start = event_start.replace(tzinfo=KOLKATA_TZ)

    event_end = event_start + timedelta(hours=1)
    title = f"FreshStart: {employer} Offer Acceptance Deadline"
    description = f"Deadline extracted by FreshStart from email {email_id}: {deadline_text}"

    event_id = f"cal-{uuid.uuid4().hex[:8]}"
    token = _get_access_token()
    google_event_id: str | None = None
    simulated = True

    if token:
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "summary": title,
            "description": description,
            "start": {"dateTime": event_start.isoformat(), "timeZone": "Asia/Kolkata"},
            "end": {"dateTime": event_end.isoformat(), "timeZone": "Asia/Kolkata"},
        }
        try:
            resp = httpx.post(
                "https://www.googleapis.com/calendar/v3/calendars/primary/events",
                headers=headers,
                json=payload,
                timeout=5.0,
            )
            if resp.status_code == 200:
                google_event_id = resp.json().get("id")
                simulated = False
        except Exception:
            simulated = True

    # Persist in timeline_events
    with get_conn() as conn:
        write_audit(
            conn,
            run_id=run_id,
            node="calendar",
            kind="called",
            payload={
                "event_id": event_id,
                "email_id": email_id,
                "title": title,
                "due_at": event_start.isoformat(),
            },
        )

        conn.execute(
            "INSERT OR REPLACE INTO timeline_events ("
            "id, offer_id, email_id, title, due_at, calendar_event_id, completed) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                event_id,
                f"off-{employer.lower().replace(' ', '-')}",
                email_id,
                title,
                event_start.isoformat(),
                google_event_id or f"sim-{event_id}",
                0,
            ),
        )

        write_audit(
            conn,
            run_id=run_id,
            node="calendar",
            kind="received",
            payload={
                "event_id": event_id,
                "status": "created",
                "simulated": simulated,
            },
        )

    return {
        "event_id": event_id,
        "title": title,
        "due_at": event_start.isoformat(),
        "simulated": simulated,
    }
