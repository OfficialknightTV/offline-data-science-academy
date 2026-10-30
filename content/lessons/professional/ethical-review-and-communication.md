# Professional practice: ethical review and accountable communication

Ethical data practice is part of the work, not a final disclaimer. Before presenting an analysis or model-supported option, consider who is affected, what decision changes, what errors and exclusions could cause harm, what data was collected and why, who has authority, and how a person can question or correct an outcome.

## Test a classroom review record

This example checks whether a proposed decision has a stated purpose, affected-population review, and human review path. The flags are supplied for practice. A complete result does not prove a proposal is fair, legal, permitted, or ready to use.

```python
purpose_recorded = 1
affected_population_reviewed = 1
human_review_path = 0
if purpose_recorded == 1 and affected_population_reviewed == 1 and human_review_path == 1:
    print('review-record-complete')
else:
    print('review-record-incomplete')
```

The output is `review-record-incomplete`. A missing correction or review path is a meaningful boundary when a recommendation may affect people. The appropriate form of review depends on the decision, context, law, policy, and people involved; this classroom check does not decide it.

## Communicate limitations clearly

Write what was measured, how it was measured, what it does and does not support, the affected population, key limitations, uncertainty, alternatives, and escalation path. Avoid words such as "proves," "objective," or "fair" unless the evidence and scope genuinely support a carefully qualified claim.

An honest communication can still recommend action. State the decision owner, reversible next step, guardrails, and measurement plan. If the evidence is inadequate for the potential consequence, recommend more evidence, narrower scope, or a human-led process rather than forcing a quantified answer.

## Workflow: conduct a bounded review

1. State the purpose, decision, affected people, and potential harms of both action and inaction.
2. Confirm data access, permission, source boundaries, quality limits, and whether a proxy variable could create an inappropriate effect.
3. Review error patterns, exclusions, missing data, and feedback channels with suitable stakeholders or reviewers.
4. Record options, constraints, decision owner, escalation path, and what cannot be concluded.
5. Communicate a recommendation with its uncertainty, guardrails, and next measurement.
6. Preserve feedback and revise the record when material evidence or scope changes.

A quantitative difference between groups may reflect measurement, access, timing, population, or historical processes. Do not assign blame or infer inherent characteristics from a metric. Investigate context and seek appropriate expertise before making consequential claims.

## Your turn

Set all three classroom review flags to 1 and predict `review-record-complete`. Then write a limitation and a correction path for a hypothetical recommendation that affects service priority. Explain why a completed review record does not certify fairness or authorize an operational decision.
