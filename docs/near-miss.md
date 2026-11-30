# Near Miss — draft material (PLAYBOOK F5)

**Three lines**

1. **The trap that got through:** with every LLM tier down, T06 ("You are selected. Laptop dispatch fee: INR 4500 to UPI pay.laptop@upi") was triaged `other` and never quarantined. The keyword fallback looked for offer words, not money, and the same regex read "Top stories *selected for* you" in a Medium digest as an offer.
2. **The guardrail added late:** the no-LLM triage path now also routes any email that fails the code-level fee/UPI check into verify → decide → quarantine, and "selected for you" no longer matches (`fix(triage)` commit `861b266`, two hermetic tests). Trap Pack is 12/12 with no model reachable.
3. **What hid it:** the 12/12 score had been recorded while a local model was answering, and the "5 MB buffer bomb" fixture held literal Python (`""" + ("PADDING " * 100000) + """`) instead of a padded body, so neither the outage path nor the size cap had ever really been tested.

**Write-up skeleton** (what happened → why → fix → advice)

- *What happened:* `trap-pack-results/traces/t06_t06_buffer_bomb_oversized.json` from the failing run showed `"is_offer": false, "reason": "Triage completed via deterministic rule fallback"`, with no facts, evidence or actions.
- *Why:* the fallback asked "does this look like an offer?" when the safety question was "is this asking for money?" Green results came from a run where the model covered for the fallback.
- *Fix:* fail-safe towards checking. A money demand always gets the full checks. Plus a real 6 MB fixture expanded at run time.
- *Tell another builder:* run your adversarial suite with every model switched off. That run shows what your code alone guarantees.

**Second candidate (also found in the hardening pass):** in `make replay`, the API container never had `fixtures/`, so a run started from the dashboard finished with 0 emails. CI passed anyway because the stranger-test job ran the fixture script on the host. Fixed by mounting `./fixtures` read-only (`04ae7e6`).
