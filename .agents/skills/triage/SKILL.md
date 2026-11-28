---
name: triage
description: Two-strike bug triage procedure with failing test first.
---

# Bug Triage

1. State root-cause hypothesis in `<= 3` bullets before editing.
2. Write a failing test reproducing the bug (LLM mocked).
3. Apply a minimal fix; never alter pinned model IDs, `openapi.yaml`, allowlist, or policy table without asking.
4. Run the new test and full suite; paste raw output. Stop after one failed retry and report what was ruled out.
