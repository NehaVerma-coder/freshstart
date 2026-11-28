---
name: newslice
description: Build one vertical slice from AGENTS.md and docs/traceability.md.
---

# New Slice Procedure

1. Read `AGENTS.md`, `openapi.yaml`, `agents/graph.md`, and `docs/traceability.md` first.
2. State a concise plan before editing any code.
3. Implement only the files in scope for the slice; route all LLM calls through `backend/app/services/llm.py` and all side effects through `backend/app/actions/allowlist.py`.
4. Add unit tests (including edge cases) and verify `ruff`, `pytest --cov`, `eslint`, `tsc`, and `vitest`/`playwright` as applicable.
5. Paste raw command output, tick completed IDs in `docs/traceability.md`, and propose a commit message naming the requirement IDs.
