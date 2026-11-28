# Traceability Matrix

Derived from `PLAYBOOK.md`. Status values: `todo` · `in progress` · `done` · `cut`.

## MUST Requirements

| Req ID | Requirement | Feature / Slice | Tests | Demo moment | Status |
| --- | --- | --- | --- | --- | --- |
| R1 | Unattended end-to-end offer classification (`verified` / `suspicious` / `scam`) with zero approvals | S2 + MUST wrap (`graph.py`, `decide`, `act`) | `backend/tests/test_graph_e2e.py` | 0:15–0:40 | done |
| R2 | Ingest emails from fixture `.eml` (incl. `Spam/`) and Gmail test inbox | S1 + S2 (`mailbox/fixture.py`, `mailbox/gmail.py`) | `backend/tests/test_mailbox.py` | 0:00–0:15 | done |
| R3 | Triage offer vs non-offer (`gpt-oss-20b`) and extract structured `OfferFacts` (`gpt-oss-120b`) | S1 (`nodes/triage.py`, `nodes/extract.py`) | `backend/tests/test_triage.py`, `backend/tests/test_extract.py` | 0:15–0:40 | done |
| R4 | Parallel code verification checks (auth headers, RDAP domain age, lookalike distance, money/PII ask) | S1 (`nodes/verify.py`, `services/rdap.py`) | `backend/tests/test_checks.py` | 0:40–1:20 | done |
| R5 | Deterministic policy table overrides LLM verdict | S2 (`policy.py`) | `backend/tests/test_policy.py` | 0:40–1:20 | done |
| R6 | Strict action allowlist (`ActionNotAllowed` blocks send/delete/fetch/form-fill) | S2 (`actions/allowlist.py`) | `backend/tests/test_allowlist.py` | 1:20–1:50 | done |
| R7 | Prompt-injection guard (`<email_data>` wrapping, scanner, zero LLM tools, Trap Pack) | S2 (`nodes/triage.py`, `scripts/trap.py`) | `backend/tests/test_injection.py` | 1:20–1:50 | done |
| R8 | Live SSE trace panel (`TracePanel`) and evidence cards (`EvidenceCard`) with WCAG 2.2 AA compliance | S0 (`TracePanel.tsx` ✓) + S3 (`GET /runs/{id}/events`) | `frontend/src/components/TracePanel.test.tsx`, `frontend/e2e/smoke.spec.ts` | 0:15–2:55 | in progress (S0 done) |
| R12 | Append-only SQLite WAL audit trail (`audit` triggers + `GET /audit` + UI view) | S0 (`db.py` schema + triggers ✓) + S2/S3 (audit writer & UI) | `backend/tests/test_audit.py::test_audit_append_only` | 2:30–2:55 | in progress (S0 schema done) |
| R13 | Instant kill switch (`POST /kill`, `KillButton`, lock `423`, CLI `make rearm`) | S0 (`killswitch.py` stub ✓) + S3 (full cancel + UI) | `backend/tests/test_killswitch_stub.py` | 2:30–2:55 | in progress (S0 stub done) |
| R14 | Reproducible Docker Compose + offline `MODE=replay` quickstart (`stranger-test`) | S0 (`compose.yaml`, `Makefile`, `ci.yml` ✓) + MUST wrap | `backend/tests/test_health.py`, CI `stranger-test` | 2:55–3:00 | in progress (S0 compose done) |
| R15 | Official employer verification via Keenable search + fetch (`unknown` on low confidence) | S1 (`services/keenable.py`) | `backend/tests/test_checks.py` (cassette + `@live`) | 0:40–1:20 | done |

## LAYER Requirements (in priority order after MUST)

| Req ID | Requirement | Feature / Slice | Tests | Demo moment | Status |
| --- | --- | --- | --- | --- | --- |
| R9 | Rescue genuine verified offers buried in Spam -> Inbox + `FreshStart/Rescued` | L1 (`actions/gmail_actions.py`) | `backend/tests/test_spam_rescue.py` | 1:50–2:30 | todo |
| R10 | Extract offer deadlines (`Asia/Kolkata`) into Google Calendar + Offers timeline view | L2 (`actions/calendar.py`, `offers/page.tsx`) | `backend/tests/test_deadlines.py` | 1:50–2:30 | todo |
| R11 | Silence detection (`>= 30d`) creates one follow-up Gmail draft (`create_draft` only) | L3 (`actions/gmail_actions.py`) | `backend/tests/test_followup_draft.py` | 1:50–2:30 | todo |
