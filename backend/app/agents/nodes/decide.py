"""Decide node: combines deterministic policy table with LLM adjudication on evidence."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from app.agents.schemas import GraphState, Verdict
from app.db import get_conn, write_audit
from app.policy import evaluate_policy
from app.services import killswitch, llm, trace


async def decide_node(state: GraphState) -> dict[str, Any]:
    """Decide verdict (verified, suspicious, scam) with code policy overriding model."""
    run_id = state["run_id"]
    killswitch.check(run_id)

    email = state["email"]
    triage = state.get("triage")
    facts = state.get("facts")
    evidence = state.get("evidence", [])
    budget = state["budget"]
    start_t = time.perf_counter()
    tier_used = "policy"

    injection_flagged = bool(triage and triage.injection_flagged)

    # Step 1: Evaluate deterministic policy rules (code wins over LLM)
    pol_verdict, pol_hit, pol_reasons = evaluate_policy(
        evidence, injection_flagged=injection_flagged
    )

    if pol_verdict is not None:
        verdict = Verdict(
            id=f"vrd-{uuid.uuid4().hex[:8]}",
            email_id=email.id,
            verdict=pol_verdict,
            reasons=pol_reasons,
            cited_evidence_ids=[e.id for e in evidence],
            policy_hit=pol_hit,
        )
    else:
        # Step 2: Model-driven evaluation over evidence summaries (never raw email body)
        if budget.can_call_llm():
            ev_summary_lines = [
                f"- {e.check_name}: [{e.status.upper()}] {e.summary}" for e in evidence
            ]
            evidence_blob = "\n".join(ev_summary_lines)

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are an employment offer verification adjudicator.\n"
                        "Given the structured evidence collected by security scanners, "
                        "determine if the offer is 'verified', 'suspicious', or 'scam'.\n"
                        "Output JSON matching: "
                        "{'verdict': 'verified'|'suspicious'|'scam', 'reasons': list[str], "
                        "'cited_evidence_ids': list[str], 'policy_hit': str|null}"
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Employer: {facts.employer if facts else 'Unknown'}\n"
                        f"Role: {facts.role if facts else 'Unknown'}\n"
                        f"Sender Domain: {email.sender_domain}\n"
                        f"Verification Evidence:\n{evidence_blob}"
                    ),
                },
            ]
            try:
                budget.record_llm()
                verdict, res = llm.chat_structured(
                    messages,
                    Verdict,
                    task="decide",
                )
                tier_used = res.tier_used
                verdict.id = f"vrd-{uuid.uuid4().hex[:8]}"
                verdict.email_id = email.id
                if not verdict.cited_evidence_ids:
                    verdict.cited_evidence_ids = [e.id for e in evidence]
            except Exception:
                # Fail-safe on model or schema failure: default to 'suspicious'
                verdict = Verdict(
                    id=f"vrd-{uuid.uuid4().hex[:8]}",
                    email_id=email.id,
                    verdict="suspicious",
                    reasons=[
                        "Adjudication fail-safe triggered due to model timeout or schema failure"
                    ],
                    cited_evidence_ids=[e.id for e in evidence],
                    policy_hit="policy_model_failsafe_suspicious",
                )
        else:
            verdict = Verdict(
                id=f"vrd-{uuid.uuid4().hex[:8]}",
                email_id=email.id,
                verdict="suspicious",
                reasons=["Adjudication defaulted to suspicious because LLM budget cap was reached"],
                cited_evidence_ids=[e.id for e in evidence],
                policy_hit="policy_budget_cap_suspicious",
            )

    # Enforcement: Official source unknown can NEVER be verified
    off_ev = next((e for e in evidence if e.check_name == "official_source"), None)
    if off_ev and off_ev.status == "unknown" and verdict.verdict == "verified":
        verdict.verdict = "suspicious"
        verdict.policy_hit = "policy_unknown_employer_downgrade"
        verdict.reasons.append(
            "Official employer source could not be verified; downgraded to suspicious"
        )

    elapsed_ms = int((time.perf_counter() - start_t) * 1000)

    # Persist verdict to database
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO verdicts ("
            "id, email_id, run_id, verdict, policy_hit, reasons_json, cited_evidence_ids_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                verdict.id or f"vrd-{uuid.uuid4().hex[:8]}",
                email.id,
                run_id,
                verdict.verdict,
                verdict.policy_hit,
                json.dumps(verdict.reasons, default=str),
                json.dumps(verdict.cited_evidence_ids, default=str),
            ),
        )
        write_audit(
            conn,
            run_id=run_id,
            node="decide",
            kind="decided",
            payload={
                "email_id": email.id,
                "verdict": verdict.verdict,
                "policy_hit": verdict.policy_hit,
                "reasons": verdict.reasons,
            },
        )

    trace.emit(
        run_id=run_id,
        node="decide",
        status="ok",
        email_id=email.id,
        tier_used=tier_used,
        verdict=verdict.verdict,
        ms=elapsed_ms,
    )

    return {"verdict": verdict, "budget": budget}
