---
name: agentgraph
description: Build or update the LangGraph 1.2.x workflow in backend/app/agents/graph.py.
---

# Agent Graph

1. Read `agents/graph.md` and `AGENTS.md`. Verify LangGraph 1.2.x signatures via Context7.
2. Every node checks `killswitch.check(run_id)` first, writes an audit row last, and emits a trace event.
3. Validate every LLM output with Pydantic; retry once -> fallback tier -> fail-safe `suspicious`. Never add `interrupt()`.
