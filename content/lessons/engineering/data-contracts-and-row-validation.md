# Data contracts: validate records before they travel

A data pipeline moves records from one defined stage to another. A data contract states what a stage expects: field names, types, units, keys, permitted values, missing-value rules, time meaning, source version, and what should happen when a record violates those expectations. It is an agreement to inspect, not a claim that data is correct merely because a file loaded.

## Validate a small row rule

This classroom example checks supplied order amounts. Valid values are positive whole-number amounts in cents. The values are already integers or None; the safe runner does not validate arbitrary file types. Invalid values are counted rather than silently removed.

```python
amounts = [250, None, 0, -40, 900]
valid = 0
invalid = 0
for amount in amounts:
    if amount == None:
        invalid = invalid + 1
    elif amount <= 0:
        invalid = invalid + 1
    else:
        valid = valid + 1
print(valid)
print(invalid)
```

The output is 2 and 3. This result does not tell you whether 250 cents belongs to the correct order, whether currency conversion is accurate, or whether the source was authorized. A pipeline should preserve enough permitted metadata to investigate rejected records without exposing unnecessary personal data.

## Keep lineage visible

For every pipeline run, record the input source ID and version, contract version, run time, row counts in and out, rejection reasons, transformation version, output location, and responsible reviewer or owner. Use stable identifiers for records where permitted. A count that suddenly changes can signal a source change, a filter mistake, duplicate data, or a legitimate event; investigate before publishing an output.

Do not overwrite a prior validated output without a new run record. If an upstream source changes, decide whether downstream results must be recomputed and communicate the scope of the change.

## Workflow: handle a contract failure

1. Stop or quarantine the affected output according to the documented severity rule.
2. Record the contract version, failed rule, row count, source version, and safe sample or aggregate evidence.
3. Check whether the issue is a source error, a transformation error, an expected out-of-scope row, or a changed business definition.
4. Correct the source or contract through the accountable process; do not hide errors by widening a rule without a decision record.
5. Rerun the pipeline, compare row and rejection counts, and retain both run records.

If a source reports amounts in currency units after a contract expected cents, multiplying values may seem easy but can corrupt downstream comparisons. Confirm the source definition and version first, then create a documented new transformation or contract version.

## Your turn

Validate amounts [1, 500, None, 0, -1]. Predict 2 valid and 3 invalid records before running code. Then write a short run record with a source version, contract version, input count, output count, and one rejection reason. Explain why a green validation count cannot prove source permissions or business meaning.

## Inspect actual stage and release artifacts
Inspect the kit's release-worked raw, accepted, rejected and manifest files before running release_lab.py. Compare identity sets and disjointness as well as totals, units and source hash. Four raw IDs reconcile to three accepted and one rejected.

Six simulated monitor rows contain five observed outcomes and one missing outcome. Observed MAE is .4; nearest-rank P95 latency is 140 ms. Neither tiny-sample result establishes sustained reliability. A passed mechanical check yields evidence-ready-for-review, not human approval or deployment.

Independent: diagnose the source-m/model-km conflict. In the difficult case, counts balance while accepted L2 repeats and L3 disappears. Cite exact IDs and source-backed repairs. Write an incident record with trigger, affected scope, evidence, containment, previous version, decision owner and rollback verification. Every action here is simulated; the Academy changes no external service.
