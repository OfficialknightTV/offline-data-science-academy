# Professional practice: check evidence before recommending

A recommendation should rest on evidence that is ready for the stated question. Evidence readiness does not mean certainty. It means the intended population, time period, grain, source boundary, quality checks, and limitations are visible enough for a decision owner to judge whether the evidence is usable.

## Reconcile a classroom evidence record

This example checks a supplied record count: total records equal completed records plus missing records plus duplicate records. When the relationship holds, it prints `evidence-ready`; otherwise it prints `investigate-data`. A ready result does not establish correct labels, permission, fairness, or a real-world recommendation.

```python
total = 20
completed = 16
missing = 2
duplicates = 2
if total == completed + missing + duplicates:
    print('evidence-ready')
else:
    print('investigate-data')
```

The output is `evidence-ready`. Before using the records, still check what `completed` means, whether duplicates should be excluded, how missing values affect the question, and whether the sample represents the intended decision population.

## Write a decision brief

Use a short, inspectable structure:

1. **Context and decision:** who decides, what can change, and by when.
2. **Question and assumptions:** the measurable question, population, grain, time period, and constraints.
3. **Evidence plan:** sources, permission basis, quality checks, method, and comparison baseline.
4. **Findings:** observed results only, with units and uncertainty.
5. **Recommendation:** options, trade-offs, decision owner, and a bounded next step.
6. **Risks and next measurement:** potential harms, limitations, review route, and evidence that would change the recommendation.

The Academy Resources templates use this same structure for portfolio work. A brief should make uncertainty easier to find, not hide it behind polished wording or a single metric.

## Workflow: move from analysis to decision support

1. Reconcile counts and inspect data quality boundaries.
2. Verify that the metric matches the stakeholder decision and does not hide a relevant cost or harm.
3. Separate observation from interpretation, then list viable alternatives including doing nothing.
4. State which person or group owns the decision and what human review is required.
5. Propose a small reversible next step when uncertainty is material.
6. Record what outcome, population effect, or new evidence would trigger revision.

If a result is based on a narrow historical period, recommend measuring a broader or new period before scaling a decision. Do not present a case-study template or classroom analysis as client approval, professional certification, or authorization to act.

## Your turn

For total 12, completed 8, missing 2, and duplicates 2, predict `evidence-ready`. Then change duplicates to 1 and predict `investigate-data`. Draft one decision-brief limitation and one next measurement for a result based on a short synthetic time period. Explain why a balanced record count is necessary but insufficient for a decision-ready recommendation.

## Review a complete brief and its artifacts
Save your independent kit brief before reading examples/briefs-and-review.md. Example A traces six accepted records to 515.00 ZAR and explains exclusions and missing costs. Example B repeats the right total but makes an unsupported next-month planning recommendation. Example C has the expected headings but invents profit and demand growth.

Inspect each claim against source, policy, calculations, chart and issue log. For every criterion, cite an exact row/file/statement, explain the finding and propose a revision. Filenames, keywords, attractive writing or a successful command do not establish analytical quality. Example annotations are agent-authored; an actual human review must identify its real reviewer and limits.

Independent: place your package in a fresh folder and reproduce it using only its README. Save initial failures and revisions. For a portfolio/interview, state your actual role, synthetic data, executed steps, evidence and limits. Keep agent assistance distinct from independent professional experience and a classroom fixture distinct from a client result.
