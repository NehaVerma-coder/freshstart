"""Ingest node: wraps untrusted email in <email_data> and checks idempotency."""

from __future__ import annotations

import time
from typing import Any

from app.agents.schemas import GraphState
from app.db import get_conn, write_audit
from app.services import killswitch, trace


def ingest_node(state: GraphState) -> dict[str, Any]:
    """Ingest email, check killswitch, record audit row, and emit trace."""
    run_id = state["run_id"]
    killswitch.check(run_id)

    email = state["email"]
    start_t = time.perf_counter()

    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM emails WHERE id = ? AND run_id = ?",
            (email.id, run_id),
        ).fetchone()
        is_duplicate = row is not None

        if not is_duplicate:
            write_audit(
                conn,
                run_id=run_id,
                node="ingest",
                kind="saw",
                payload={"email_id": email.id, "subject": email.subject, "sender": email.sender},
            )

    elapsed_ms = int((time.perf_counter() - start_t) * 1000)
    trace.emit(
        run_id=run_id,
        node="ingest",
        status="ok" if not is_duplicate else "duplicate",
        email_id=email.id,
        ms=elapsed_ms,
    )

    return {
        "email": email,
        "error": "duplicate_email" if is_duplicate else None,
    }
