"""Tests for the extract node: structured OfferFacts via router, rule-based fallback (R3)."""

from __future__ import annotations

import pytest

from app.agents.nodes import extract as extract_mod
from app.agents.nodes.extract import extract_node
from app.agents.schemas import Budget, Email, GraphState, OfferFacts
from app.services.llm import LLMResult

BODY = (
    "Dear Candidate,\nWe are pleased to offer you the role of Systems Engineer.\n"
    "Please accept by 5 December 2026. A refundable security deposit of INR 2,500 applies."
)


def _state(budget: Budget) -> GraphState:
    email = Email(
        id="ext-1",
        message_hash="hash-ext",
        subject="Infosys Offer Letter",
        sender="HR <hr@infosys-careers-portal.in>",
        sender_domain="infosys-careers-portal.in",
        date="Fri, 27 Nov 2026 10:00:00",
        body=BODY,
    )
    return {"run_id": "run-test", "email": email, "budget": budget}


def test_extract_uses_router_and_wraps_body_as_untrusted_data(
    isolated_env, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = isolated_env
    seen: dict = {}
    llm_facts = OfferFacts(
        employer="Infosys",
        role="Systems Engineer",
        sender_domain="infosys-careers-portal.in",
        deadlines_raw=["by 5 December 2026"],
        money_mentions=["INR 2,500"],
    )

    def fake_chat_structured(messages, schema, *, task):
        seen.update(messages=messages, schema=schema, task=task)
        return llm_facts, LLMResult(text="{}", tier_used="groq", model="m", ms=1)

    monkeypatch.setattr(extract_mod.llm, "chat_structured", fake_chat_structured)
    budget = Budget()
    out = extract_node(_state(budget))

    assert out["facts"] == llm_facts
    assert seen["task"] == "extract" and seen["schema"] is OfferFacts
    assert "<email_data>" in seen["messages"][-1]["content"]
    assert budget.llm_calls == 1


def test_extract_falls_back_to_rules_when_budget_exhausted(isolated_env) -> None:
    """Edge case: no LLM budget left -> deterministic extractor, no model call."""
    _ = isolated_env
    budget = Budget(llm_calls=30)
    facts = extract_node(_state(budget))["facts"]

    assert facts.employer == "Infosys"
    assert facts.role == "Systems Engineer"
    assert facts.sender_domain == "infosys-careers-portal.in"
    assert "INR 2,500" in facts.money_mentions
    assert any("5 December 2026" in d for d in facts.deadlines_raw)
    assert budget.llm_calls == 30
