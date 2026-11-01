# MLOps: rollback records and incident boundaries

A rollback returns a workflow to a known earlier release after a documented decision. It can reduce exposure to a recent problem, but it does not erase an incident, prove that the earlier release is safe, or solve the cause. Treat a rollback as an accountable change with scope, approval, and follow-up investigation.

## Check a classroom rollback record

This example checks supplied flags for a current release ID, approved prior release ID, and recorded approval. It prints `rollback-record-ready` only when all fields are present. It does not change a server, model, file, database, or live user experience.

```python
current_release_recorded = 1
prior_release_recorded = 1
approval_recorded = 0
if current_release_recorded == 1 and prior_release_recorded == 1 and approval_recorded == 1:
    print('rollback-record-ready')
else:
    print('rollback-record-incomplete')
```

The output is `rollback-record-incomplete`. Approval matters because a rollback can alter availability, outcomes, or the ability to investigate. The appropriate approver and urgency depend on the actual system and impact, which are outside this classroom exercise.

## Write an incident record before memory fades

Record detection time, affected release and source versions, observed signal, known scope, actions taken, owner, approver, prior release identifier, uncertainty, and next investigation step. Separate observations from conclusions. For example, "missing-feature alert rose from 1% to 14%" is an observation; "the upstream team caused it" is a conclusion that needs evidence.

Preserve permitted logs and aggregate evidence needed for investigation. Do not include secrets, unnecessary personal data, or unsupported blame. A short, truthful incident record makes later correction more likely than a confident explanation written too early.

## Workflow: decide whether to roll back

1. Receive the documented signal or report and assess its known scope and severity.
2. Contain effects under the release policy, such as pausing an automated route or requiring review.
3. Verify the current release, prior release, and their known limitations.
4. Obtain the required approval or follow the pre-authorized emergency process.
5. Record the decision, execute the real-system procedure only in its authorized environment, and verify the resulting version.
6. Investigate the cause, affected population, and whether the prior release has the same limitation before considering a new release.

Never represent a saved record or a classroom code output as a performed rollback. The Academy teaches the evidence and decision process; real changes require the system owner, environment controls, and appropriate authorization.

## Your turn

Set all three classroom rollback flags to 1 and predict `rollback-record-ready`. Then write a two-sentence incident record that distinguishes an observed signal from an unverified cause. Name one limitation of rolling back to a prior release.

## Inspect actual stage and release artifacts
Inspect the kit's release-worked raw, accepted, rejected and manifest files before running release_lab.py. Compare identity sets and disjointness as well as totals, units and source hash. Four raw IDs reconcile to three accepted and one rejected.

Six simulated monitor rows contain five observed outcomes and one missing outcome. Observed MAE is .4; nearest-rank P95 latency is 140 ms. Neither tiny-sample result establishes sustained reliability. A passed mechanical check yields evidence-ready-for-review, not human approval or deployment.

Independent: diagnose the source-m/model-km conflict. In the difficult case, counts balance while accepted L2 repeats and L3 disappears. Cite exact IDs and source-backed repairs. Write an incident record with trigger, affected scope, evidence, containment, previous version, decision owner and rollback verification. Every action here is simulated; the Academy changes no external service.
