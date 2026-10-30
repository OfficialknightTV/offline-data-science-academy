# Analysis: grouped metrics and an evidence-bound brief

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
