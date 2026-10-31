# Reference calculations — inspect after your attempt

Fictional-data answers under POLICY v1.0.0. Independent comparison is recorded separately. A reference key is not a learner or tool-competence award. Money below is ZAR converted from exact integer cents.

| Variant | Raw | Include | Duplicate | Quarantine | Exclude | March net | April net | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| worked | 25 | 18 | 3 | 4 | 0 | 442.09 | 306.25 | -30.73% |
| guided | 218 | 140 | 64 | 12 | 2 | 4665.28 | 4042.61 | -13.35% |
| independent | 214 | 158 | 38 | 16 | 2 | 4980.73 | 4525.02 | -9.15% |
| difficult | 276 | 179 | 76 | 19 | 2 | 4913.79 | 4014.84 | -18.29% |

decision_log.csv accounts for every raw row; cleaned_sales.csv contains accepted events only. resolved_product_lookup.csv includes coherent unique keys, never an arbitrary first match. expected_metrics.json separates counts, orders, units, money and per-reason dispositions.

The draft-dashboard claim in flawed_attempts/ is deliberately unsupported, not an asserted doubling ratio. Its row-count/unsigned-sum method differs from the declared net KPI. Repair duplicates, nonunique lookups, signs and unresolved inputs before interpreting.

Partial-run repair: preserve the five-row partial output as incomplete, then rerun all difficult raw records from scratch. Use the closed local snapshot, policy and source hashes; internet and an invented replacement price are unnecessary.
