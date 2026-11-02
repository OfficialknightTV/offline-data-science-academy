# Pipeline reconciliation: make every row count explainable

A pipeline should account for each input record as it moves through stages. A simple reconciliation invariant is: input count equals accepted count plus rejected count. It catches some missing or double-counted records, but it does not prove values are correct, sources are complete, or a transformation is meaningful.

## Check a stage total

This classroom example uses counts already reported by an intake and validation stage. It prints `reconciled` when every input is accounted for and `stop-and-investigate` otherwise. A real pipeline needs an agreed severity rule and may quarantine only one partition or batch.

```python
input_count = 12
accepted_count = 9
rejected_count = 3
if input_count == accepted_count + rejected_count:
    print('reconciled')
else:
    print('stop-and-investigate')
```

The output is `reconciled`. Do not publish merely because counts match: duplicates, wrong units, an incorrect filter, or a faulty source can still produce balanced totals. Reconciliation is one guard within a documented contract and review process.

## Preserve a rejection ledger

For each run, record counts by rejection reason such as missing required value, invalid range, duplicate key, or unavailable source field. Keep only the permitted evidence needed to investigate. A reason count of zero can be useful; it tells a reviewer which checks ran and did not trigger.

Connect stages explicitly: intake count, validated accepted/rejected counts, transformed count, and published count. If a transformation intentionally aggregates rows, record the grouping rule and explain why output count differs. Do not apply a one-to-one reconciliation rule to a summarised table without defining the correct invariant.

## Workflow: respond to a mismatch

1. Stop the affected publication or mark the output as incomplete according to the run policy.
2. Record run ID, source and contract versions, counts at each stage, and the exact invariant that failed.
3. Check for interrupted reads, duplicate ingestion, unexpected filters, transformations that change grain, and rejected rows that were not recorded.
4. Correct the responsible stage through the documented change process.
5. Rerun from the defined source snapshot and compare both totals and reason counts with the prior run.

If transformed count differs from accepted count because you grouped daily orders into weekly summaries, the pipeline may be correct. The run record must state input grain, output grain, grouping key, and expected relationship. A total without grain is difficult to interpret.

## Your turn

Input count is 15, accepted count is 11, and rejected count is 3. Predict `stop-and-investigate`. Then change rejected count to 4 and predict `reconciled`. Write the smallest run record you need to investigate the first mismatch, and name one case where accepted and transformed row counts should intentionally differ.

## Inspect actual stage and release artifacts
Inspect the kit's release-worked raw, accepted, rejected and manifest files before running release_lab.py. Compare identity sets and disjointness as well as totals, units and source hash. Four raw IDs reconcile to three accepted and one rejected.

Six simulated monitor rows contain five observed outcomes and one missing outcome. Observed MAE is .4; nearest-rank P95 latency is 140 ms. Neither tiny-sample result establishes sustained reliability. A passed mechanical check yields evidence-ready-for-review, not human approval or deployment.

Independent: diagnose the source-m/model-km conflict. In the difficult case, counts balance while accepted L2 repeats and L3 disappears. Cite exact IDs and source-backed repairs. Write an incident record with trigger, affected scope, evidence, containment, previous version, decision owner and rollback verification. Every action here is simulated; the Academy changes no external service.
