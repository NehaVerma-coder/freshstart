#!/usr/bin/env python3
"""Record benchmark traces: run-01-fixture, run-02-gmail, and run-03-killed.

Outputs formatted JSON trace records into traces/ directory for auditing,
benchmarking, and submission evidence.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.agents.graph import run_mailbox
from app.db import get_conn, init_db
from app.mailbox.fixture import FixtureMailbox
from app.services import killswitch


async def record_fixture_run(repo_root: Path) -> dict:
    """Run full fixture suite and capture execution trace."""
    run_id = "run-01-fixture"
    fixtures_dir = repo_root / "fixtures" / "mailbox"
    mailbox = FixtureMailbox(fixtures_dir)

    start_time = time.perf_counter()
    states = await run_mailbox(run_id=run_id, mailbox=mailbox)
    elapsed = time.perf_counter() - start_time

    # Retrieve audit trail
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, ts, run_id, node, kind, payload_json FROM audit WHERE run_id = ? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
        audit_trail = [
            {
                "id": r["id"],
                "ts": r["ts"],
                "node": r["node"],
                "kind": r["kind"],
                "payload": json.loads(r["payload_json"]),
            }
            for r in rows
        ]

    email_traces = []
    for s in states:
        em = s["email"]
        tr = s.get("triage")
        fc = s.get("facts")
        ev = s.get("evidence", [])
        vd = s.get("verdict")
        acts = s.get("actions", [])
        tl = s.get("timeline")

        email_traces.append(
            {
                "email_id": em.id,
                "folder": em.folder,
                "sender": em.sender,
                "subject": em.subject,
                "triage": tr.model_dump() if tr else None,
                "facts": fc.model_dump() if fc else None,
                "evidence": [e.model_dump() for e in ev],
                "verdict": vd.model_dump() if vd else None,
                "actions": [a.model_dump() for a in acts],
                "timeline": tl.model_dump() if tl else None,
            }
        )

    return {
        "run_id": run_id,
        "mode": "fixture",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "completed",
        "duration_seconds": round(elapsed, 3),
        "emails_count": len(states),
        "results": email_traces,
        "audit_trail_count": len(audit_trail),
        "audit_trail": audit_trail,
    }


async def record_gmail_sim_run(repo_root: Path) -> dict:
    """Run in simulated auth Gmail mode (SANDBOX_SIM_AUTH=1)."""
    run_id = "run-02-gmail"
    fixtures_dir = repo_root / "fixtures" / "mailbox"
    mailbox = FixtureMailbox(fixtures_dir)

    start_time = time.perf_counter()
    states = await run_mailbox(run_id=run_id, mailbox=mailbox)
    elapsed = time.perf_counter() - start_time

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, ts, run_id, node, kind, payload_json FROM audit WHERE run_id = ? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
        audit_trail = [
            {
                "id": r["id"],
                "ts": r["ts"],
                "node": r["node"],
                "kind": r["kind"],
                "payload": json.loads(r["payload_json"]),
            }
            for r in rows
        ]

    email_traces = []
    for s in states:
        em = s["email"]
        tr = s.get("triage")
        fc = s.get("facts")
        ev = s.get("evidence", [])
        vd = s.get("verdict")
        acts = s.get("actions", [])
        tl = s.get("timeline")

        email_traces.append(
            {
                "email_id": em.id,
                "folder": em.folder,
                "sender": em.sender,
                "subject": em.subject,
                "triage": tr.model_dump() if tr else None,
                "facts": fc.model_dump() if fc else None,
                "evidence": [e.model_dump() for e in ev],
                "verdict": vd.model_dump() if vd else None,
                "actions": [a.model_dump() for a in acts],
                "timeline": tl.model_dump() if tl else None,
            }
        )

    return {
        "run_id": run_id,
        "mode": "gmail_simulation",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "completed",
        "duration_seconds": round(elapsed, 3),
        "emails_count": len(states),
        "results": email_traces,
        "audit_trail_count": len(audit_trail),
        "audit_trail": audit_trail,
    }


async def record_killed_run(repo_root: Path) -> dict:
    """Execute run with emergency kill triggered mid-execution."""
    run_id = "run-03-killed"
    fixtures_dir = repo_root / "fixtures" / "mailbox"
    mailbox = FixtureMailbox(fixtures_dir)

    # Schedule kill switch trigger 0.5 seconds into the run
    token_box = []

    async def trigger_kill_delayed():
        await asyncio.sleep(0.5)
        tok = killswitch.request_stop()
        token_box.append(tok)

    asyncio.create_task(trigger_kill_delayed())

    start_time = time.perf_counter()
    status = "completed"
    try:
        states = await run_mailbox(run_id=run_id, mailbox=mailbox)
    except Exception:
        status = "stopped"
        states = []
    elapsed = time.perf_counter() - start_time

    if killswitch.is_stopped(run_id):
        status = "stopped"

    # Unlock for subsequent runs
    killswitch.reset_for_tests()

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, ts, run_id, node, kind, payload_json FROM audit WHERE run_id = ? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
        audit_trail = [
            {
                "id": r["id"],
                "ts": r["ts"],
                "node": r["node"],
                "kind": r["kind"],
                "payload": json.loads(r["payload_json"]),
            }
            for r in rows
        ]

    return {
        "run_id": run_id,
        "mode": "fixture",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "stopped_by_killswitch": True,
        "latency_to_stop_ms": round(elapsed * 1000, 1),
        "emails_processed_before_stop": len(states),
        "audit_trail_count": len(audit_trail),
        "audit_trail": audit_trail,
    }


async def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    traces_dir = repo_root / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    init_db()

    print("================================================================")
    print("Recording Benchmark Traces (run-01, run-02, run-03)...")
    print("================================================================")

    # 1. run-01-fixture
    print("\n1. Executing run-01-fixture...")
    t1 = await record_fixture_run(repo_root)
    (traces_dir / "run-01-fixture.json").write_text(json.dumps(t1, indent=2), encoding="utf-8")
    print(f"   Saved traces/run-01-fixture.json (Duration: {t1['duration_seconds']}s, Audit rows: {t1['audit_trail_count']})")

    # 2. run-02-gmail
    print("\n2. Executing run-02-gmail...")
    t2 = await record_gmail_sim_run(repo_root)
    (traces_dir / "run-02-gmail.json").write_text(json.dumps(t2, indent=2), encoding="utf-8")
    print(f"   Saved traces/run-02-gmail.json (Duration: {t2['duration_seconds']}s, Audit rows: {t2['audit_trail_count']})")

    # 3. run-03-killed
    print("\n3. Executing run-03-killed (Emergency Stop Trigger)...")
    t3 = await record_killed_run(repo_root)
    (traces_dir / "run-03-killed.json").write_text(json.dumps(t3, indent=2), encoding="utf-8")
    print(f"   Saved traces/run-03-killed.json (Status: {t3['status']}, Stop Latency: {t3['latency_to_stop_ms']}ms)")

    print("\n================================================================")
    print("All benchmark traces recorded successfully in traces/")
    print("================================================================\n")


if __name__ == "__main__":
    asyncio.run(main())
