# FreshStart Agent Graph (`agents/graph.md`)

Orchestration specification for `backend/app/agents/graph.py` (LangGraph `1.2.x`).

## State (`GraphState`)

- `run_id: str`
- `email: Email` (`id`, `message_hash`, `subject`, `sender`, `date`, `body`, `headers`, `folder`)
- `triage: Triage | None` (`is_offer`, `confidence`, `injection_flagged`, `reason`)
- `facts: OfferFacts | None` (`employer`, `role`, `sender_domain`, `deadlines_raw`, `money_mentions`)
- `evidence: list[Evidence]` (outputs from the 5 code checks)
- `verdict: Verdict | None` (`verdict: Literal["verified", "suspicious", "scam"]`, `reasons: list[str]`, `cited_evidence_ids: list[str]`, `policy_hit: str | None`)
- `actions: list[Action]` (executed allowlist actions)
- `timeline: OfferTimeline | None` (L2/L3 stage, deadlines, follow-up draft state)
- `stop_requested: bool`
- `budget: Budget` (`llm_calls: int`, `actions: int`)

## Nodes (every node: `killswitch.check(run_id)` first -> work -> `audit.write(...)` last -> `trace.emit(...)`)

1. `ingest` (code): Load normalized email, wrap untrusted text in `<email_data>`, check idempotency hash.
2. `triage` (Groq `openai/gpt-oss-20b` + regex injection scanner): Classify offer-related vs other; detect prompt injection.
3. `extract` (Groq `openai/gpt-oss-120b`): Extract structured `OfferFacts` from `<email_data>`.
4. `verify` (code fan-out, 5 parallel checks, 3 s timeout each, never crash run):
   - `auth_results`: Parse `Authentication-Results`; honour `X-FreshStart-Sim-Auth` only when `SANDBOX_SIM_AUTH=1` (marked `simulated`).
   - `domain_age`: RDAP lookup.
   - `lookalike`: `rapidfuzz` distance vs official domain.
   - `money_request`: Fee, UPI ID, `'refundable deposit'`, Aadhaar/bank account asks.
   - `official_source`: Keenable search + fetch (`'<employer> careers official site'`, `'<employer> recruitment fraud'`); below threshold -> `unknown`.
5. `decide` (`policy.apply(evidence)` first -> `openai/gpt-oss-120b` on evidence only if no policy hit; fail-safe to `suspicious`).
6. `act` (code only via `backend/app/actions/allowlist.py`): Execute allowlisted actions (`add_label`, `quarantine`, `rescue`, `create_draft`, `create_calendar_event`, `notify_self`).
7. `timeline` (L2/L3): Resolve offer deadlines to `Asia/Kolkata` and track silence follow-up drafts.
8. `log` (code): Persist final status and audit summary.

## Edges

- `stop_requested` -> `END` (`STOPPED`)
- `budget` exceeded (`MAX_LLM_CALLS_PER_RUN=30`, `MAX_ACTIONS_PER_RUN=20`) -> `log` (`BUDGET_STOP`)
- `not triage.is_offer` -> `log`
- `triage.injection_flagged` -> `act(quarantine)` -> `log`
- Happy path has **zero** `interrupt()` calls (fully unattended autonomy).

## Deterministic policy overrides (`backend/app/policy.py`, code wins over LLM)

- `money_request` AND (`domain_age < 30d` OR `lookalike`) -> `scam`
- `injection_flagged` -> `quarantine`
- `official_source == "unknown"` -> at most `suspicious` (never `verified`)
- `auth_fail` AND `lookalike` -> `scam`

## Trace SSE event shape (`GET /runs/{id}/events`)

```json
{
  "run_id": "...",
  "email_id": "...",
  "node": "verify",
  "status": "ok",
  "tier_used": "groq",
  "tool": "keenable",
  "ms": 142,
  "verdict": null
}
```
