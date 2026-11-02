# Review rubric

Record the exact submission and whether this is self-review. Rate each criterion as strong, needs revision or not evidenced, with a source/output reference and a reason. A matching total or successful SQL statement alone is insufficient.

- Relationship: correct grain, currency, time boundaries and cardinality; no arbitrary conflicting-row choice.
- Preservation and validation: frozen sources, calendar/integer preflight, exact-copy audit and unresolved history policy.
- Reconciliation: every raw line has one disposition; supported lines/orders and monthly/currency amounts are kept distinct; running balances agree.
- Interpretation: partial measures and unknowns are explicit; no unsupported invoice/profit/cause claim.
- Repair and reproduction: a different person can rerun the saved query, see the failed attempt, inspect the fix and reproduce the complete changed-data outputs.

Strong: complete reproducible evidence with justified exceptions. Needs revision: plausible totals but missing reason/authority/reconciliation. Not evidenced: arbitrary price choice, dropped unknowns, copied totals, missing query or a five-row export presented as complete.
