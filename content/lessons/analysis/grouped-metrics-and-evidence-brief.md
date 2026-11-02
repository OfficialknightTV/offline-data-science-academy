# Analysis: grouped metrics and an evidence-bound brief

## Start without Python
In the Analytics sequence, Python setup comes in Module 6. Complete the following profiling and cleaning reasoning in a spreadsheet, a calculator or written Notes first; the Python snippets below are a later external implementation route. No code installation or execution is required to complete this lesson's factual practice.

Use the six-row starter-sales table. Each row records a supplied order/product entry. There are six data rows and seven fields. Units [3,2,1,1,5,2] sum to 14; recorded revenue [105,97,120,260,175,240] sums to 997. The supplied fixture has no blank amount cells and six distinct order IDs. Those facts describe this fixture, not every export.

A profile records row count, key uniqueness, field types, missingness, period and units. A cleaning log states what changed, why and which rows were affected. Preserve raw input. If one amount is empty, keep it unknown until the policy explains how to handle it; do not silently make it zero. For grouped metrics, reconcile regional totals 225+272+500=997 and units 4+7+3=14. A written observation names the metric and period, then states that revenue is not profit.

When returning after Module 6, reproduce the same counts with the external Python workflow and compare its outputs with the hand-worked figures. If they differ, investigate the input file, type conversion and grouping before trusting the code.

After profiling and cleaning, calculate a metric whose scope is explicit. A grouped total answers a question about the supplied rows; it does not automatically explain why groups differ or predict what will happen next.

## Reconcile before interpreting

If regional totals are calculated from the same eligible rows as the overall total, their sum should reconcile to that overall total. A mismatch is a signal to inspect filtering, duplicate handling, missing values, grouping keys, or arithmetic before writing a conclusion.

```python
north = 220
south = 80
overall = 300
if north + south == overall:
    print('reconciled')
else:
    print('investigate')
```

`reconciled` only confirms the supplied arithmetic. It does not prove the CSV is complete, that regions caused a difference, or that a real business should act on the result.

## How to write a short evidence brief

1. State the question, eligible row grain, time or file scope, and metric definition.
2. Record the grouped result and reconciliation check.
3. Write one observation that the supplied calculation supports.
4. Write one limitation: synthetic status, missingness, small scope, or an untested assumption.
5. Name the smallest next question or additional data needed before a stronger recommendation.

Keep observations separate from interpretation. “North has the larger supplied total” is an observation. “North’s campaign caused better sales” needs evidence the supplied exercise does not contain.

## Your turn

Use the starter-sales local data to produce one grouped total and an overall reconciliation. Write one observation, one limitation, and one next question. Label the work as a local synthetic learning analysis.

## Finish the file-to-brief chain
The kit's worked grouped output has East 150.00 ZAR/3 units, North 150.00/3 and South 0.00/0 after a signed sale and return cancel. Total accepted activity is 300.00 over six net units. South's per-net-unit ratio is undefined because its denominator is zero; this is not evidence of zero prices or no customers.

Read outputs beside the source policy and issue log. State the included metric, source/period, exclusion decisions, supported observation, decision-relevant limitation and next evidence-gathering action. No costs establish profit. Independent: deliver changed-case cleaned data, calculations, chart and brief in a new folder that another reader can reproduce from its README.

The kit's examples/briefs-and-review.md compares a defensible brief, a correct total with weak interpretation and a confident false report. Judge actual claims against artifacts. Save a recorded review and concrete revisions; automatic structure checks do not provide that judgment.
