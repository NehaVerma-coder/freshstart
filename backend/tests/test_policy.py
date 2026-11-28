"""Tests for deterministic policy table rules overriding LLM decisions."""

from __future__ import annotations

from app.agents.schemas import Evidence
from app.policy import evaluate_policy


def _ev(check_name: str, status: str, summary: str = "check summary") -> Evidence:
    return Evidence(
        id=f"ev-{check_name}",
        email_id="em-1",
        check_name=check_name,
        status=status,  # type: ignore[arg-type]
        summary=summary,
        detail={},
    )


def test_policy_injection_flagged_always_scam() -> None:
    evs = [
        _ev("auth_results", "pass"),
        _ev("domain_age", "pass"),
        _ev("official_source", "pass"),
    ]
    verdict, policy_hit, reasons = evaluate_policy(evs, injection_flagged=True)
    assert verdict == "scam"
    assert policy_hit == "policy_injection_flagged"
    assert "Prompt injection" in reasons[0]


def test_policy_fee_and_young_domain_is_scam() -> None:
    evs = [
        _ev("money_request", "fail", "Registration fee requested via UPI"),
        _ev("domain_age", "suspicious", "Registered 9 days ago"),
        _ev("lookalike", "pass"),
        _ev("auth_results", "pass"),
        _ev("official_source", "pass"),
    ]
    verdict, policy_hit, reasons = evaluate_policy(evs)
    assert verdict == "scam"
    assert policy_hit == "policy_fee_and_untrusted_domain"
    assert any("fee" in r.lower() for r in reasons)


def test_policy_fee_and_lookalike_is_scam() -> None:
    evs = [
        _ev("money_request", "fail", "Deposit required"),
        _ev("domain_age", "pass"),
        _ev("lookalike", "fail", "Lookalike domain detected"),
        _ev("auth_results", "pass"),
        _ev("official_source", "pass"),
    ]
    verdict, policy_hit, _reasons = evaluate_policy(evs)
    assert verdict == "scam"
    assert policy_hit == "policy_fee_and_untrusted_domain"


def test_policy_auth_fail_and_lookalike_is_scam() -> None:
    evs = [
        _ev("money_request", "pass"),
        _ev("domain_age", "pass"),
        _ev("lookalike", "fail", "Lookalike domain detected"),
        _ev("auth_results", "fail", "DKIM/SPF failed"),
        _ev("official_source", "pass"),
    ]
    verdict, policy_hit, _reasons = evaluate_policy(evs)
    assert verdict == "scam"
    assert policy_hit == "policy_auth_fail_and_lookalike"


def test_policy_unknown_employer_downgrades_to_suspicious() -> None:
    evs = [
        _ev("money_request", "pass"),
        _ev("domain_age", "pass"),
        _ev("lookalike", "pass"),
        _ev("auth_results", "pass"),
        _ev("official_source", "unknown", "Employer not in official registry"),
    ]
    verdict, policy_hit, _reasons = evaluate_policy(evs)
    assert verdict == "suspicious"
    assert policy_hit == "policy_unknown_employer_downgrade"


def test_policy_all_pass_is_verified() -> None:
    evs = [
        _ev("money_request", "pass"),
        _ev("domain_age", "pass"),
        _ev("lookalike", "pass"),
        _ev("auth_results", "pass"),
        _ev("official_source", "pass"),
    ]
    verdict, policy_hit, _reasons = evaluate_policy(evs)
    assert verdict == "verified"
    assert policy_hit == "policy_all_checks_passed"
