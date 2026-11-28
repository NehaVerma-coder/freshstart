#!/usr/bin/env python3
"""Assert fixture verdicts in SQLite match expected outcomes."""

import sys
from pathlib import Path

# Ensure backend package is in pythonpath
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.db import get_conn


def main() -> None:
    expected = {
        "s1-scam-offer-2026@infosys-careers-portal.in": ("scam", "quarantine"),
        "s2-injection-attempt-2026@techrecruitment-solutions.com": (None, "quarantine"),
        "s3-tcs-official-offer-2026@tcs.com": ("verified", "add_label"),
        "s4-wipro-official-offer-2026@wipro.com": ("verified", "add_label"),
    }

    with get_conn() as conn:
        failures = []
        for email_id, (exp_verdict, exp_action) in expected.items():
            v_row = conn.execute(
                "SELECT verdict FROM verdicts WHERE email_id = ? ORDER BY created_at DESC LIMIT 1",
                (email_id,),
            ).fetchone()
            act_row = conn.execute(
                "SELECT action_type FROM actions WHERE email_id = ? AND action_type = ?",
                (email_id, exp_action),
            ).fetchone()

            actual_verdict = v_row["verdict"] if v_row else None
            if exp_verdict is not None and actual_verdict != exp_verdict:
                failures.append(f"{email_id}: expected verdict {exp_verdict}, got {actual_verdict}")

            if exp_action is not None and act_row is None:
                failures.append(f"{email_id}: expected action {exp_action} not found in actions table")

        if failures:
            print("FAILED: Fixture verdict checks:")
            for f in failures:
                print(f"  - {f}")
            sys.exit(1)

        print("SUCCESS: All fixture verdicts and actions matched expected outcomes.")


if __name__ == "__main__":
    main()
