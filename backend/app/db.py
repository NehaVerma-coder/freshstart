"""SQLite WAL persistence and append-only audit log."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.config import get_settings, mask

AUDIT_KINDS = ("saw", "decided", "called", "received", "blocked", "stopped")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    mailbox TEXT NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    finished_at TEXT,
    llm_calls INTEGER NOT NULL DEFAULT 0,
    actions_count INTEGER NOT NULL DEFAULT 0,
    error TEXT
);

CREATE TABLE IF NOT EXISTS emails (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    message_hash TEXT NOT NULL,
    subject TEXT NOT NULL,
    sender TEXT NOT NULL,
    sender_domain TEXT NOT NULL,
    folder TEXT NOT NULL DEFAULT 'INBOX',
    received_at TEXT NOT NULL,
    is_offer INTEGER,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_emails_run ON emails(run_id);
CREATE INDEX IF NOT EXISTS idx_emails_hash ON emails(message_hash);

CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    email_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    summary TEXT NOT NULL,
    detail_json TEXT NOT NULL,
    simulated INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_evidence_email ON evidence(email_id);

CREATE TABLE IF NOT EXISTS verdicts (
    id TEXT PRIMARY KEY,
    email_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    verdict TEXT NOT NULL CHECK (verdict IN ('verified','suspicious','scam')),
    policy_hit TEXT,
    reasons_json TEXT NOT NULL,
    cited_evidence_ids_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_verdicts_email ON verdicts(email_id);

CREATE TABLE IF NOT EXISTS actions (
    id TEXT PRIMARY KEY,
    email_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    target TEXT NOT NULL,
    status TEXT NOT NULL,
    detail_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_actions_run ON actions(run_id);

CREATE TABLE IF NOT EXISTS offers (
    id TEXT PRIMARY KEY,
    email_id TEXT NOT NULL,
    employer TEXT NOT NULL,
    role TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'offer',
    last_mail_at TEXT NOT NULL,
    last_followup_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS timeline_events (
    id TEXT PRIMARY KEY,
    offer_id TEXT NOT NULL,
    email_id TEXT NOT NULL,
    title TEXT NOT NULL,
    due_at TEXT NOT NULL,
    calendar_event_id TEXT,
    completed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    run_id TEXT NOT NULL,
    node TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('saw','decided','called','received','blocked','stopped')),
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_run ON audit(run_id);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
    BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
    BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
"""


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with WAL mode and foreign keys."""
    path = Path(db_path) if db_path is not None else get_settings().sqlite_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


@contextmanager
def get_conn(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a committed/closed SQLite connection."""
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> None:
    """Initialize all FreshStart tables and append-only audit triggers."""
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def write_audit(
    conn: sqlite3.Connection,
    run_id: str,
    node: str,
    kind: str,
    payload: dict[str, Any] | str,
) -> int:
    """Append an audit row with PII masked from the serialized JSON payload."""
    if kind not in AUDIT_KINDS:
        raise ValueError(f"invalid audit kind: {kind}")
    raw = json.dumps(payload, default=str) if isinstance(payload, dict) else str(payload)
    safe_json = mask(raw)
    cur = conn.execute(
        "INSERT INTO audit (run_id, node, kind, payload_json) VALUES (?, ?, ?, ?)",
        (run_id, node, kind, safe_json),
    )
    conn.commit()
    return int(cur.lastrowid or 0)
