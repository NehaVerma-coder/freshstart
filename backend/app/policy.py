"""Deterministic policy table: code rules always override LLM output."""

from __future__ import annotations

from typing import Literal

from app.agents.schemas import Evidence

VerdictType = Literal["verified", "suspicious", "scam"]


def evaluate_policy(
    evidence: list[Evidence],
    injection_flagged: bool = False,
) -> tuple[VerdictType | None, str | None, list[str]]:
    """Evaluate deterministic policy rules against evidence.

    Returns:
        (verdict, policy_hit, reasons)
    """
    reasons: list[str] = []

    # Rule 1: Prompt injection flagged -> always scam and quarantine
    if injection_flagged:
        return "scam", "policy_injection_flagged", ["Prompt injection detected in email text"]

    ev_map = {e.check_name: e for e in evidence}

    money_ev = ev_map.get("money_request")
    domain_age_ev = ev_map.get("domain_age")
    lookalike_ev = ev_map.get("lookalike")
    auth_ev = ev_map.get("auth_results")
    official_source_ev = ev_map.get("official_source")

    # Rule 2: Money request AND (young domain OR lookalike domain) -> scam
    if money_ev and money_ev.status == "fail":
        is_young_domain = domain_age_ev is not None and domain_age_ev.status in (
            "suspicious",
            "fail",
        )
        is_lookalike = lookalike_ev is not None and lookalike_ev.status == "fail"
        if is_young_domain or is_lookalike:
            reasons.append(money_ev.summary)
            if is_lookalike and lookalike_ev:
                reasons.append(lookalike_ev.summary)
            if is_young_domain and domain_age_ev:
                reasons.append(domain_age_ev.summary)
            return "scam", "policy_fee_and_untrusted_domain", reasons

    # Rule 3: Auth fail AND lookalike domain -> scam
    if auth_ev and auth_ev.status == "fail" and lookalike_ev and lookalike_ev.status == "fail":
        reasons.append(auth_ev.summary)
        reasons.append(lookalike_ev.summary)
        return "scam", "policy_auth_fail_and_lookalike", reasons

    # Rule 4: Any hard check failure -> scam
    hard_fails = [e for e in evidence if e.status == "fail"]
    if hard_fails:
        reasons.extend(e.summary for e in hard_fails)
        return "scam", "policy_check_failed", reasons

    # Rule 5: Official employer unknown -> cannot be verified, at most suspicious
    if official_source_ev and official_source_ev.status == "unknown":
        reasons.append("Employer careers site could not be confirmed in official registry")
        return "suspicious", "policy_unknown_employer_downgrade", reasons

    # Rule 6: Any suspicious evidence -> suspicious
    suspicious_evs = [e for e in evidence if e.status == "suspicious"]
    if suspicious_evs:
        reasons.extend(e.summary for e in suspicious_evs)
        return "suspicious", "policy_suspicious_evidence", reasons

    # Rule 7: All 5 verification checks passed -> verified
    if len(evidence) >= 4 and all(e.status == "pass" for e in evidence):
        return (
            "verified",
            "policy_all_checks_passed",
            ["All email verification checks passed successfully"],
        )

    return None, None, []
