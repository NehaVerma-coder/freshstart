"""LangGraph 1.2.x workflow for FreshStart offer-inbox verification."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.nodes.act import act_node
from app.agents.nodes.decide import decide_node
from app.agents.nodes.extract import extract_node
from app.agents.nodes.ingest import ingest_node
from app.agents.nodes.triage import triage_node
from app.agents.nodes.verify import verify_node
from app.agents.schemas import Budget, Email, GraphState
from app.db import get_conn
from app.mailbox.base import MailboxProvider
from app.mailbox.fixture import FixtureMailbox
from app.services import killswitch, trace


async def log_node(state: GraphState) -> dict[str, Any]:
    """Log node: records completion of processing for one email."""
    run_id = state["run_id"]
    killswitch.check(run_id)

    email = state["email"]
    trace.emit(
        run_id=run_id,
        node="log",
        status="done",
        email_id=email.id,
    )

    return {}


def route_after_triage(state: GraphState) -> str:
    """Conditional router following the triage node."""
    triage = state.get("triage")
    if not triage:
        return "log"
    if triage.injection_flagged:
        return "act"
    if not triage.is_offer:
        return "log"
    return "extract"


def build_graph():
    """Construct and compile the LangGraph 1.2.x state graph."""
    builder = StateGraph(GraphState)

    builder.add_node("ingest", ingest_node)
    builder.add_node("triage", triage_node)
    builder.add_node("extract", extract_node)
    builder.add_node("verify", verify_node)
    builder.add_node("decide", decide_node)
    builder.add_node("act", act_node)
    builder.add_node("log", log_node)

    builder.add_edge(START, "ingest")
    builder.add_edge("ingest", "triage")
    builder.add_conditional_edges(
        "triage",
        route_after_triage,
        {
            "extract": "extract",
            "act": "act",
            "log": "log",
        },
    )
    builder.add_edge("extract", "verify")
    builder.add_edge("verify", "decide")
    builder.add_edge("decide", "act")
    builder.add_edge("act", "log")
    builder.add_edge("log", END)

    return builder.compile()


_graph_instance = None


def get_graph():
    """Return the cached compiled LangGraph instance."""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = build_graph()
    return _graph_instance


async def process_email(run_id: str, email: Email, budget: Budget | None = None) -> GraphState:
    """Execute the full graph on a single email."""
    graph = get_graph()
    init_state: GraphState = {
        "run_id": run_id,
        "email": email,
        "evidence": [],
        "actions": [],
        "budget": budget or Budget(),
        "stop_requested": False,
    }
    result = await graph.ainvoke(init_state)
    return result


async def run_mailbox(
    run_id: str,
    mailbox: MailboxProvider | None = None,
    mailbox_dir: str = "./fixtures/mailbox",
) -> list[GraphState]:
    """Process emails in a mailbox sequentially, one graph invocation per email."""
    trace.open_run(run_id)
    provider = mailbox or FixtureMailbox(mailbox_dir)
    emails = provider.list_messages()

    budget = Budget()
    results: list[GraphState] = []

    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO runs (id, mailbox, mode, status) VALUES (?, ?, ?, ?)",
                (run_id, "fixture", "live", "running"),
            )

        for em in emails:
            if killswitch.is_stopped(run_id):
                trace.emit(run_id=run_id, node="killswitch", status="stopped", email_id=em.id)
                break
            res = await process_email(run_id, em, budget=budget)
            results.append(res)

        with get_conn() as conn:
            conn.execute(
                "UPDATE runs SET status = ?, finished_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'), "
                "llm_calls = ?, actions_count = ? WHERE id = ?",
                ("finished", budget.llm_calls, budget.actions, run_id),
            )
    except Exception as exc:
        trace.emit(run_id=run_id, node="graph", status="error", error=str(exc))
        with get_conn() as conn:
            conn.execute(
                "UPDATE runs SET status = 'error', error = ? WHERE id = ?",
                (str(exc)[:200], run_id),
            )
        raise
    finally:
        trace.close(run_id)

    return results
