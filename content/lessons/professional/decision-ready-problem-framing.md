# Professional practice: frame a decision before analysing

Professional data work begins with a decision, not a chart or model. A decision-ready problem frame identifies the stakeholder, decision, timing, options, success measure, constraints, available evidence, uncertainty, and who remains accountable. It prevents a technically correct analysis from answering the wrong question.

## Separate evidence from interpretation

Evidence is what the data or method directly supports under stated conditions. Interpretation connects that evidence to a possible decision. Recommendation adds a proposed action and its trade-offs. Keep these distinct: a small synthetic sample may show a pattern, while a recommendation needs scope, uncertainty, and review.

This classroom calculation reports a descriptive rate. It does not establish cause, predict individuals, or decide a policy.

```python
completed = 18
total = 120
rate = completed / total
print(rate)
```

The output is 0.15. A decision-ready note could say: "In this supplied sample, 18 of 120 records are completed (15%). Confirm the population, time period, definitions, and missing records before comparing options." It must not claim an intervention caused the rate without appropriate causal evidence.

## Build a decision brief

1. Name the decision-maker and the specific decision they can change.
2. State the decision time, affected population, available options, and what happens if no action is taken.
3. Define success measures and guardrails, including possible harms, costs, privacy, and review requirements.
4. Record the evidence source, grain, time range, assumptions, limitations, and unknowns.
5. Separate observed result, interpretation, alternatives, and recommended next step.
6. Specify what new evidence would change the recommendation and who will review it.

If a stakeholder asks "Which customers should we target?", clarify whether the decision is a marketing experiment, service prioritization, discount, or exclusion. Each has different legal, ethical, data, and harm considerations. Do not turn a correlation into a treatment rule without a suitable design and accountable approval.

## Your turn

For 9 completed records out of 60, calculate the descriptive rate before running code: 0.15. Then write a three-part note: one evidence sentence, one limitation sentence, and one question you need answered before recommending an action. Explain why the same rate can imply different decisions for different stakeholders or constraints.
