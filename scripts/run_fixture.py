#!/usr/bin/env python3
"""Run FreshStart mailbox verification on fixtures and print evidence."""

import asyncio
import os
import sys
from pathlib import Path

# Ensure backend package is in pythonpath
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.agents.graph import run_mailbox
from app.db import init_db
from app.mailbox.fixture import FixtureMailbox


async def main() -> None:
    fixtures_dir = Path(__file__).resolve().parent.parent / "fixtures" / "mailbox"
    if not fixtures_dir.exists():
        print(f"Error: Fixtures directory not found at {fixtures_dir}")
        sys.exit(1)

    print("================================================================")
    print("FreshStart — Fixture Mailbox Verification Run (Slice 1)")
    print("================================================================")

    init_db()
    mailbox = FixtureMailbox(fixtures_dir)
    results = await run_mailbox(run_id="run-fixture-s1", mailbox=mailbox)

    print(f"\nProcessed {len(results)} fixture emails.\n")

    # Focus on S1-S4 evidence
    focus_ids = [
        "s1-scam-offer-2026@infosys-careers-portal.in",
        "s2-injection-attempt-2026@techrecruitment-solutions.com",
        "s3-tcs-official-offer-2026@tcs.com",
        "s4-wipro-official-offer-2026@wipro.com",
    ]

    for state in results:
        em = state["email"]
        if em.id not in focus_ids:
            continue

        triage = state.get("triage")
        facts = state.get("facts")
        evidence = state.get("evidence", [])
        verdict = state.get("verdict")

        print("----------------------------------------------------------------")
        print(f"EMAIL ID : {em.id}")
        print(f"FOLDER   : {em.folder}")
        print(f"FROM     : {em.sender}")
        print(f"SUBJECT  : {em.subject}")
        if triage:
            flag_str = " [INJECTION FLAGGED]" if triage.injection_flagged else ""
            print(f"TRIAGE   : is_offer={triage.is_offer} (conf={triage.confidence:.2f}){flag_str} - {triage.reason}")
        if facts:
            print(f"FACTS    : Employer='{facts.employer}', Role='{facts.role}'")
            if facts.deadlines_raw:
                print(f"DEADLINES: {facts.deadlines_raw}")
            if facts.money_mentions:
                print(f"MONEY    : {facts.money_mentions}")
        print("EVIDENCE :")
        for ev in evidence:
            badge = f"[{ev.status.upper()}]"
            sim = " (simulated)" if ev.simulated else ""
            print(f"  * {badge:<13} {ev.check_name:<16}: {ev.summary}{sim}")
        if verdict:
            print(f"VERDICT  : {verdict.verdict.upper()} (policy={verdict.policy_hit})")
        print("----------------------------------------------------------------\n")


if __name__ == "__main__":
    asyncio.run(main())
