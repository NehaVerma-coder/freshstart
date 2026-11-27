"""Tests for append-only SQLite audit table and PII-masked audit writes."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db import get_conn, write_audit


def test_audit_append_only_blocks_update_and_delete(isolated_env: Path) -> None:
    with get_conn(isolated_env) as conn:
        row_id = write_audit(
            conn,
            run_id="run-1",
            node="ingest",
            kind="saw",
            payload={"email": "hr@infosys.com", "upi": "scam@ybl"},
        )
        assert row_id > 0

        row = conn.execute("SELECT payload_json FROM audit WHERE id = ?", (row_id,)).fetchone()
        assert row is not None
        assert "scam@ybl" not in row["payload_json"]
        assert "[REDACTED_UPI]" in row["payload_json"]

        with pytest.raises(sqlite3.IntegrityError, match="audit is append-only"):
            conn.execute("UPDATE audit SET node = 'tampered' WHERE id = ?", (row_id,))

        with pytest.raises(sqlite3.IntegrityError, match="audit is append-only"):
            conn.execute("DELETE FROM audit WHERE id = ?", (row_id,))


def test_audit_rejects_unknown_kind(isolated_env: Path) -> None:
    with get_conn(isolated_env) as conn, pytest.raises(ValueError, match="invalid audit kind"):
        write_audit(conn, run_id="run-1", node="ingest", kind="unknown", payload={})
