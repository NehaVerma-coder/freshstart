# FreshStart — Agent Specification (`AGENT.md`)

> Skeleton created in Slice 0 (Scaffold). Metrics, tool details, and measured costs will be populated as slices S1–S3 and Hardening complete.

## What it does

FreshStart is an unattended offer-inbox agent for Indian freshers ("No fake offer gets in, no real one gets missed"). It ingests new emails from a fixture mailbox or a dedicated Gmail test inbox, triages offer-related mail, extracts structured offer facts, runs parallel code-enforced verification checks (authentication headers, RDAP domain age, lookalike domain distance, money/PII asks, and Keenable official-employer lookup), applies deterministic safety policies before deciding `verified`, `suspicious`, or `scam`, and performs only allowlisted actions while streaming a live trace and recording an append-only audit trail.

## Models

| Tier | Model ID | Role | Timeout | Notes |
| --- | --- | --- | --- | --- |
| Tier 1 (fast) | `openai/gpt-oss-20b` (Groq) | Triage & injection second-pass scan | 3 s | Primary fast classifier |
| Tier 1 (reasoning) | `openai/gpt-oss-120b` (Groq) | Fact extraction, final verdict, timeline | 3 s | Structured Pydantic output |
| Tier 2 (fallback) | `gemini-3.5-flash-lite` (Google) | Automatic fallback on timeout / 429 / error | 3 s | Bulk fallback tier |
| Tier 3 (local) | `nvidia/Qwen3-14B-NVFP4` (vLLM `:8001`) | Offline & Privacy Mode (`PRIVACY_MODE=1`) | 3 s | Local OpenAI-compatible endpoint |

## Tools

| Tool / Integration | Scope / Access | Permitted Operations |
| --- | --- | --- |
| Gmail API (planned S2/L1/L3) | `gmail.modify`, `gmail.compose` | Read mail, add/remove FreshStart/Inbox/Spam labels, create follow-up drafts (never send or delete) |
| Google Calendar API (planned L2) | `calendar.events` | Create deadline reminder events for verified offers |
| Keenable SDK (planned S1) | Read-only search + fetch | Official employer career site & recruitment fraud advisory lookup |
| RDAP (planned S1) | Read-only HTTP | Domain registration age lookup |
| Telegram Bot API (optional S3) | Bot token + owner chat ID | Self-notifications and `/stop` kill trigger |

## Stack

- **Backend:** Python 3.12, FastAPI, LangGraph `1.2.x`, SQLite (WAL mode), Pydantic v2
- **Frontend:** Next.js 16 (App Router), React, TypeScript, Tailwind CSS
- **Infra & QA:** Docker Compose, Makefile, uv, Ruff, pytest (`pytest-cov`), Vitest, Playwright + `@axe-core/playwright`, GitHub Actions CI

## Permissions

Only code executes side effects via `backend/app/actions/allowlist.py`. The LLM never receives tool bindings.

- **Allowlisted actions:** `add_label`, `quarantine`, `rescue`, `create_draft`, `create_calendar_event`, `notify_self`.
- **Blocked in code (`ActionNotAllowed`):** `send_email`, `delete_email`, `fetch_email_links`, `fill_form`, or any unlisted action.

## Costs

- `MODE=replay` / `LLM_MOCK=1`: $0.00 (offline cassettes/mocks).
- Live fixture & daily usage costs: *TBD after S1–S2 benchmarking and hardening pass.*

## Limits

- `SANDBOX_SIM_AUTH=1` marks `X-FreshStart-Sim-Auth` headers as `simulated` evidence for inserted Gmail test fixtures.
- Keenable coverage varies for very small or newly incorporated employers (`unknown` -> verdict capped at `suspicious`).
- English-first triage; non-English bodies safely truncate/fall back without crashing.
- Informational verification aid only; not legal or financial advice.
