# MLOps: release contracts and monitoring signals

MLOps is the practice of making a model workflow reproducible, observable, and accountable after development. A release contract records what version is being used, which data and feature definitions it expects, what evaluation evidence supports it, which limits apply, and who can pause or roll back the workflow. It is not a promise that the model will remain accurate or safe.

## Check a small release record

This classroom example checks whether three required release fields are present as supplied flags: a model version, feature-contract version, and held-out evaluation record. It does not validate files, deployments, credentials, network services, or a real model.

```python
model_version_recorded = 1
feature_contract_recorded = 1
evaluation_recorded = 0
if model_version_recorded == 1 and feature_contract_recorded == 1 and evaluation_recorded == 1:
    print('release-record-complete')
else:
    print('release-record-incomplete')
```

The output is `release-record-incomplete`. A missing evaluation record is a release blocker for this classroom workflow. A complete record still needs an appropriate decision-maker to decide whether use is justified and what safeguards apply.

## Treat monitoring as a signal

Monitoring compares current observations with documented expectations. Useful signals can include missing-feature rate, input range violations, prediction volume, queue delay, outcome feedback when appropriate, or difference between recent and reference distributions. A changed signal is a reason to investigate; it does not by itself identify data drift, model failure, harm, or the correct fix.

Record the monitored metric definition, reference period, current period, expected range, data completeness, alert threshold, owner, and response rule. Do not quietly change an alert threshold after it fires without a versioned decision record. If monitoring needs protected or sensitive data, establish whether collection and use are permitted before instrumenting it.

## Workflow: pause, investigate, and roll back

1. Record the model, feature-contract, pipeline, and evaluation versions before release.
2. Define who receives each alert and who can pause, correct, or roll back the workflow.
3. Preserve an approved prior version and the steps needed to restore it.
4. When a signal crosses its boundary, contain the effect according to the documented policy and record what happened.
5. Investigate source changes, feature failures, population changes, queue effects, and reported harms before changing the model.
6. Test and evaluate a changed version independently; do not claim the alert alone proved the diagnosis.

Rolling back can reduce exposure to a recent failure, but it may restore an older limitation. Record why the rollback happened, which version returned, who approved it, and what evidence is needed before a new release.

## Your turn

Set all three release-record flags to 1 and predict `release-record-complete`. Then set feature-contract-recorded to 0 and predict `release-record-incomplete`. Write a monitoring record for missing-feature rate that includes the metric, reference period, alert boundary, owner, and one human response. Explain why a rising missing-feature signal cannot prove the source of the problem on its own.

## Inspect actual stage and release artifacts
Inspect the kit's release-worked raw, accepted, rejected and manifest files before running release_lab.py. Compare identity sets and disjointness as well as totals, units and source hash. Four raw IDs reconcile to three accepted and one rejected.

Six simulated monitor rows contain five observed outcomes and one missing outcome. Observed MAE is .4; nearest-rank P95 latency is 140 ms. Neither tiny-sample result establishes sustained reliability. A passed mechanical check yields evidence-ready-for-review, not human approval or deployment.

Independent: diagnose the source-m/model-km conflict. In the difficult case, counts balance while accepted L2 repeats and L3 disappears. Cite exact IDs and source-backed repairs. Write an incident record with trigger, affected scope, evidence, containment, previous version, decision owner and rollback verification. Every action here is simulated; the Academy changes no external service.
