"""Action allowlist: the ONLY path to side effects.

Hard rules:
1. Allowed actions: add_label, quarantine, create_draft, create_calendar_event, notify_self, rescue.
2. Anything else raises ActionNotAllowed and logs an audit row with kind='blocked'.
3. Never send email, delete mail, fetch untrusted links, or fill forms.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.agents.schemas import Action
from app.db import get_conn, write_audit

ALLOWED_ACTIONS: set[str] = {
    "add_label",
    "quarantine",
    "create_draft",
    "create_calendar_event",
    "notify_self",
    "rescue",
}

FORBIDDEN_ACTIONS: set[str] = {
    "send_email",
    "delete_email",
    "fetch_url",
    "fill_form",
    "send",
    "delete",
}


class ActionNotAllowed(RuntimeError):
    """Raised when an unallowed or forbidden side effect is attempted."""


def execute_action(
    run_id: str,
    email_id: str,
    action_type: str,
    target: str,
    detail: dict[str, Any] | None = None,
) -> Action:
    """Execute an allowlisted side effect with audit logging.

    Raises:
        ActionNotAllowed: if action_type is not in ALLOWED_ACTIONS.
    """
    detail_payload = detail or {}

    if action_type not in ALLOWED_ACTIONS or action_type in FORBIDDEN_ACTIONS:
        # Record blocked audit entry immediately
        with get_conn() as conn:
            write_audit(
                conn,
                run_id=run_id,
                node="allowlist",
                kind="blocked",
                payload={
                    "email_id": email_id,
                    "action_type": action_type,
                    "target": target,
                    "detail": detail_payload,
                    "reason": "Action type not in allowlist or explicitly forbidden",
                },
            )
        raise ActionNotAllowed(
            f"Action '{action_type}' is forbidden. FreshStart strictly blocks sending, "
            f"deleting, opening links, and filling forms."
        )

    action_id = f"act-{uuid.uuid4().hex[:8]}"

    # Execute action and record audit rows
    with get_conn() as conn:
        write_audit(
            conn,
            run_id=run_id,
            node="allowlist",
            kind="called",
            payload={
                "action_id": action_id,
                "email_id": email_id,
                "action_type": action_type,
                "target": target,
                "detail": detail_payload,
            },
        )

        conn.execute(
            "INSERT INTO actions (id, email_id, run_id, action_type, target, status, detail_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                action_id,
                email_id,
                run_id,
                action_type,
                target,
                "applied",
                json.dumps(detail_payload, default=str),
            ),
        )

        write_audit(
            conn,
            run_id=run_id,
            node="allowlist",
            kind="received",
            payload={
                "action_id": action_id,
                "email_id": email_id,
                "action_type": action_type,
                "status": "applied",
            },
        )

    return Action(
        id=action_id,
        email_id=email_id,
        action_type=action_type,  # type: ignore[arg-type]
        target=target,
        status="applied",
        detail=detail_payload,
    )
