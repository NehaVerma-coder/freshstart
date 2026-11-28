---
name: harden
description: Scope-frozen hardening audit for reliability, safety, security, testing, engineering, and accessibility.
---

# Hardening Pass

1. Scope is frozen: fix HIGH findings only, one commit per fix.
2. Audit Reliability, Safety, Security, Testing (>= 75% backend, >= 50% frontend), Engineering, and Accessibility (axe 0 serious/critical, Lighthouse >= 95).
3. Re-run `make test`, `make trap`, and CI checks after fixes.
