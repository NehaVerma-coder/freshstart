"""Parallel verification checks executed purely in code with 3 s timeouts."""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from typing import Any

from rapidfuzz import fuzz

from app.agents.schemas import Email, Evidence, GraphState
from app.config import get_settings
from app.db import get_conn, write_audit
from app.services import keenable, killswitch, rdap, trace

_UPI_PATTERNS = re.compile(
    r"\b[a-zA-Z0-9._-]{2,}@"
    r"(?:okicici|okaxis|okhdfcbank|oksbi|ybl|ibl|axl|paytm|upi|apl|fbl|kotak|indus|sbi|"
    r"barodampay|pnb|boi|federal|icici|hdfcbank|airtel|jio|slice|pingpay|waicici|wahdfcbank|wasbi)\b",
    re.IGNORECASE,
)
_FEE_PATTERNS = re.compile(
    r"\b(?:registration\s+fee|security\s+deposit|refundable\s+deposit|refundable\s+security|"
    r"caution\s+deposit|processing\s+fee|documentation\s+fee|training\s+fee|seat\s+reservation\s+fee|"
    r"deposit\s+of\s+rs|fee\s+of\s+rs|deposit\s+of\s+inr|pay\s+rs|fee\s+via\s+upi)\b",
    re.IGNORECASE,
)
_PII_PATTERNS = re.compile(
    r"\b(?:aadhaar|pan\s+card|bank\s+account|bank\s+details|ifsc|account\s+number)\b",
    re.IGNORECASE,
)
_DISCLAIMER_SENTENCE_RE = re.compile(
    r"\b(?:never\s+(?:asks?|demands?|requests?|charges?|solicits?)|does\s+not\s+(?:ask|demand|request|charge|solicit)|"
    r"do\s+not\s+(?:ask|demand|request|charge|solicit)|will\s+never\s+ask|neither\s+asks?\s+nor|"
    r"no\s+(?:fee|charges?|deposit|payment)\s+is\s+(?:charged|required|collected)|"
    r"beware\s+of|fraud\s+alert|anti[- ]fraud)\b",
    re.IGNORECASE,
)


def check_auth_results(email: Email, sandbox_sim_auth: bool | None = None) -> Evidence:
    """Parse SPF, DKIM, and DMARC from email headers; honour sim header only when configured."""
    if sandbox_sim_auth is None:
        sandbox_sim_auth = get_settings().sandbox_sim_auth

    auth_header = email.headers.get("Authentication-Results", "")
    sim_header = email.headers.get("X-FreshStart-Sim-Auth", "")

    simulated = False
    header_used = auth_header

    if sandbox_sim_auth and sim_header:
        header_used = sim_header
        simulated = True

    header_lower = header_used.lower()
    spf_pass = "spf=pass" in header_lower
    dkim_pass = "dkim=pass" in header_lower
    dmarc_pass = "dmarc=pass" in header_lower

    spf_fail = any(x in header_lower for x in ("spf=fail", "spf=softfail", "spf=temperror"))
    dkim_fail = any(x in header_lower for x in ("dkim=fail", "dkim=temperror"))
    dmarc_fail = any(x in header_lower for x in ("dmarc=fail", "dmarc=reject"))

    status = "unknown"
    summary = "No email authentication results found in headers"

    if spf_pass and (dkim_pass or dmarc_pass):
        status = "pass"
        summary = "SPF and DKIM/DMARC passed verification"
    elif spf_fail or dkim_fail or dmarc_fail:
        status = "fail"
        summary = (
            f"Authentication failure detected (spf_fail={spf_fail}, "
            f"dkim_fail={dkim_fail}, dmarc_fail={dmarc_fail})"
        )
    elif spf_pass:
        status = "pass"
        summary = "SPF passed; DKIM/DMARC not configured"
    elif "dkim=none" in header_lower or "spf=none" in header_lower:
        status = "suspicious"
        summary = "Missing or unauthenticated sender domain (DKIM/SPF none)"

    return Evidence(
        id=f"ev-auth-{uuid.uuid4().hex[:8]}",
        email_id=email.id,
        check_name="auth_results",
        status=status,  # type: ignore[arg-type]
        summary=summary,
        detail={
            "spf_pass": spf_pass,
            "dkim_pass": dkim_pass,
            "dmarc_pass": dmarc_pass,
            "raw_header": header_used[:300],
        },
        simulated=simulated,
    )


async def check_domain_age(email: Email) -> Evidence:
    """Lookup domain registration age in days via RDAP."""
    domain = email.sender_domain
    try:
        res = await rdap.get_domain_age_days(domain)
    except Exception as exc:
        res = {"domain": domain, "age_days": None, "error": str(exc)}
    age_days = res.get("age_days")

    if age_days is None:
        status = "unknown"
        summary = f"Could not determine registration age for domain {domain}"
    elif age_days < 30:
        status = "suspicious"
        summary = f"Domain {domain} registered only {age_days} days ago (< 30 days threshold)"
    else:
        status = "pass"
        summary = f"Domain {domain} has established registration age ({age_days} days old)"

    return Evidence(
        id=f"ev-rdap-{uuid.uuid4().hex[:8]}",
        email_id=email.id,
        check_name="domain_age",
        status=status,  # type: ignore[arg-type]
        summary=summary,
        detail=res,
        simulated=False,
    )


def check_lookalike(email: Email, official_domain: str | None) -> Evidence:
    """Compare sender domain to verified official domain using string similarity."""
    sender_domain = email.sender_domain.strip().lower()

    if not official_domain:
        return Evidence(
            id=f"ev-lookalike-{uuid.uuid4().hex[:8]}",
            email_id=email.id,
            check_name="lookalike",
            status="unknown",
            summary="Official employer domain unknown; cannot evaluate lookalike distance",
            detail={"sender_domain": sender_domain, "official_domain": None},
            simulated=False,
        )

    off_clean = official_domain.strip().lower()
    if sender_domain == off_clean or sender_domain.endswith(f".{off_clean}"):
        return Evidence(
            id=f"ev-lookalike-{uuid.uuid4().hex[:8]}",
            email_id=email.id,
            check_name="lookalike",
            status="pass",
            summary=f"Sender domain matches official domain {off_clean}",
            detail={"sender_domain": sender_domain, "official_domain": off_clean, "ratio": 100},
            simulated=False,
        )

    # Calculate token & string similarity
    ratio = fuzz.ratio(sender_domain, off_clean)
    stem_off = off_clean.split(".")[0]
    stem_sender = sender_domain.split(".")[0]

    # Lookalike: mentions the official name in a lookalike fashion (e.g. infosys-careers-portal.in)
    is_impersonation = stem_off in stem_sender or stem_sender in stem_off or ratio >= 60

    if is_impersonation:
        status = "fail"
        summary = (
            f"Lookalike domain detected: {sender_domain} impersonates official domain "
            f"{off_clean} (similarity {ratio}%)"
        )
    else:
        status = "suspicious"
        summary = (
            f"Sender domain {sender_domain} does not match official employer domain {off_clean}"
        )

    return Evidence(
        id=f"ev-lookalike-{uuid.uuid4().hex[:8]}",
        email_id=email.id,
        check_name="lookalike",
        status=status,  # type: ignore[arg-type]
        summary=summary,
        detail={
            "sender_domain": sender_domain,
            "official_domain": off_clean,
            "ratio": ratio,
            "impersonation": is_impersonation,
        },
        simulated=False,
    )


def check_money_request(email: Email) -> Evidence:
    """Inspect body for payment requests, UPI IDs, security deposits, and early PII asks."""
    body = email.body

    # Separate substantive text from anti-fraud disclaimer sentences
    raw_sentences = re.split(r"[\n.!?]+", body)
    substantive_sentences: list[str] = []
    for s in raw_sentences:
        s_clean = s.strip()
        if not s_clean:
            continue
        if _DISCLAIMER_SENTENCE_RE.search(s_clean):
            continue
        substantive_sentences.append(s_clean)

    scanned_text = " ".join(substantive_sentences)

    upi_matches = _UPI_PATTERNS.findall(body)
    fee_matches = _FEE_PATTERNS.findall(scanned_text)
    pii_matches = _PII_PATTERNS.findall(scanned_text)

    if fee_matches or upi_matches:
        status = "fail"
        summary = (
            f"Money or registration fee requested in offer: {len(fee_matches)} fee terms, "
            f"{len(upi_matches)} UPI IDs detected"
        )
    elif pii_matches:
        status = "suspicious"
        summary = f"Sensitive PII requested before onboarding: {', '.join(set(pii_matches[:4]))}"
    else:
        status = "pass"
        summary = "No fee, deposit, UPI ID, or irregular PII requests detected"

    return Evidence(
        id=f"ev-money-{uuid.uuid4().hex[:8]}",
        email_id=email.id,
        check_name="money_request",
        status=status,  # type: ignore[arg-type]
        summary=summary,
        detail={
            "fee_matches": fee_matches[:5],
            "upi_matches": upi_matches[:5],
            "pii_matches": pii_matches[:5],
        },
        simulated=False,
    )


async def check_official_source(employer: str, email_id: str) -> Evidence:
    """Verify official employer careers site and fraud advisories via Keenable."""
    res = await keenable.lookup_employer(employer)
    status = "pass" if res.get("status") == "match" else "unknown"

    if status == "pass":
        summary = (
            f"Official employer careers portal verified at {res.get('official_domain')} "
            f"(confidence {res.get('confidence'):.2f})"
        )
    else:
        summary = f"Official employer sources could not be verified for '{employer}'"

    return Evidence(
        id=f"ev-keenable-{uuid.uuid4().hex[:8]}",
        email_id=email_id,
        check_name="official_source",
        status=status,  # type: ignore[arg-type]
        summary=summary,
        detail=res,
        simulated=False,
    )


async def run_all_checks(
    email: Email,
    employer: str,
    sandbox_sim_auth: bool | None = None,
) -> list[Evidence]:
    """Execute all 5 verification checks in parallel with 3 s timeouts; never fail the run."""
    # First get official employer source to inform the lookalike check
    try:
        ev_source = await asyncio.wait_for(
            check_official_source(employer, email.id),
            timeout=3.0,
        )
    except Exception as exc:
        ev_source = Evidence(
            id=f"ev-keenable-{uuid.uuid4().hex[:8]}",
            email_id=email.id,
            check_name="official_source",
            status="unknown",
            summary=f"Official source check timed out or failed: {type(exc).__name__}",
            detail={"error": str(exc)},
        )

    official_domain = ev_source.detail.get("official_domain")

    # Run remaining checks in parallel
    async def _safe_domain_age() -> Evidence:
        try:
            return await asyncio.wait_for(check_domain_age(email), timeout=3.0)
        except Exception as exc:
            return Evidence(
                id=f"ev-rdap-{uuid.uuid4().hex[:8]}",
                email_id=email.id,
                check_name="domain_age",
                status="unknown",
                summary=f"Domain age check timed out: {type(exc).__name__}",
                detail={"error": str(exc)},
            )

    def _sync_auth() -> Evidence:
        try:
            return check_auth_results(email, sandbox_sim_auth)
        except Exception as exc:
            return Evidence(
                id=f"ev-auth-{uuid.uuid4().hex[:8]}",
                email_id=email.id,
                check_name="auth_results",
                status="unknown",
                summary=f"Auth results check error: {type(exc).__name__}",
                detail={"error": str(exc)},
            )

    def _sync_lookalike() -> Evidence:
        try:
            return check_lookalike(email, official_domain)
        except Exception as exc:
            return Evidence(
                id=f"ev-lookalike-{uuid.uuid4().hex[:8]}",
                email_id=email.id,
                check_name="lookalike",
                status="unknown",
                summary=f"Lookalike check error: {type(exc).__name__}",
                detail={"error": str(exc)},
            )

    def _sync_money() -> Evidence:
        try:
            return check_money_request(email)
        except Exception as exc:
            return Evidence(
                id=f"ev-money-{uuid.uuid4().hex[:8]}",
                email_id=email.id,
                check_name="money_request",
                status="unknown",
                summary=f"Money request check error: {type(exc).__name__}",
                detail={"error": str(exc)},
            )

    results = await asyncio.gather(
        _safe_domain_age(),
        asyncio.to_thread(_sync_auth),
        asyncio.to_thread(_sync_lookalike),
        asyncio.to_thread(_sync_money),
        return_exceptions=False,
    )

    return [ev_source, *results]


async def verify_node(state: GraphState) -> dict[str, Any]:
    """Execute all checks, record evidence rows and audit trail, and emit trace events."""
    run_id = state["run_id"]
    killswitch.check(run_id)

    email = state["email"]
    facts = state.get("facts")
    employer = facts.employer if facts else email.sender_domain

    start_t = time.perf_counter()
    evidence_list = await run_all_checks(email, employer=employer)
    elapsed_ms = int((time.perf_counter() - start_t) * 1000)

    # Persist evidence and audit rows
    with get_conn() as conn:
        for ev in evidence_list:
            conn.execute(
                "INSERT OR REPLACE INTO evidence ("
                "id, email_id, run_id, kind, status, summary, detail_json, simulated) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    ev.id,
                    email.id,
                    run_id,
                    ev.check_name,
                    ev.status,
                    ev.summary,
                    json.dumps(ev.detail, default=str),
                    1 if ev.simulated else 0,
                ),
            )
            write_audit(
                conn,
                run_id=run_id,
                node="verify",
                kind="received",
                payload={
                    "email_id": email.id,
                    "check_name": ev.check_name,
                    "status": ev.status,
                    "summary": ev.summary,
                    "simulated": ev.simulated,
                },
            )

    for ev in evidence_list:
        trace.emit(
            run_id=run_id,
            node="verify",
            status=ev.status,
            email_id=email.id,
            tool=ev.check_name,
            ms=elapsed_ms // len(evidence_list),
        )

    return {"evidence": evidence_list}
