# Compare experiments with a decision record

Model selection needs a fair comparison, not a list of impressive scores. Compare candidates on the same validation rows, target definition, feature cutoff, and metric calculation. A model tested on easier rows cannot be ranked fairly against one tested on harder rows. Keep the simplest baseline in the comparison so added complexity must justify itself.

## Specify the decision before comparing

For this classroom regression example, lower mean absolute error (MAE) is better. Both candidates predict the same three validation observations [10, 20, 30]. Candidate A predicts [12, 18, 33]; candidate B predicts [11, 19, 31]. The baseline predicts 20 for every row; assume that value was fitted from training data before these validation rows were inspected.

Compute every error against the same observation and average over the same count. Avoid rounding each error before averaging. Here the baseline MAE is 6.67, A is 2.33, and B is 1.0, rounded to two decimals.

```python
actual = [10, 20, 30]
predictions = [[20, 20, 20], [12, 18, 33], [11, 19, 31]]
for candidate in predictions:
    total = 0
    for index in range(len(actual)):
        error = actual[index] - candidate[index]
        if error < 0:
            error = -error
        total = total + error
    print(round(total / len(actual), 2))
```

This example assumes equal-length numeric lists in identical row order. A real workflow should reject missing predictions or mismatched row identifiers before calculating a score. Merely dividing by the count of successful predictions can hide the hardest cases.

## Workflow: preserve the evidence

1. Create a local note with a run ID, data version, split identifier, code version, feature contract version, and preparation settings.
2. Record the baseline and every candidate tried, including failed attempts. Do not erase an unsuccessful experiment.
3. Store the metric definition, evaluation population, result, and any exclusions with reasons.
4. Compare error patterns and operating constraints as well as the aggregate score. For example, record whether a candidate requires unavailable inputs or excessive runtime.
5. Write a selection decision and its limitations. Freeze the selected workflow before the final test.
6. Evaluate the frozen selection once on the final test under the planned protocol. If you repeatedly revise using those results, that set becomes development evidence and an honest new evaluation is needed.

For the toy numbers, write: "B has the lowest observed validation MAE on these three classroom rows. Select it for the next evaluation step, subject to input and runtime checks. This sample does not establish reliable superiority or readiness for use." There is no supplied final test result, so do not invent one.

## Debug unfair comparisons

If one candidate has fewer predictions, reconcile row IDs before comparing. If metrics use different units, correct the units rather than ranking the displayed numbers. If many settings were tried, recognize that the best validation result can be optimistic. Choose a suitable validation strategy within training/development data; for ordered data, retain time order. Never use final-test performance as the repeated tuning objective.

## Your turn

Run the example and verify the three results. Then change B's final prediction from 31 to 40 and recalculate: its MAE becomes 4.0, so A now has lower validation error. Save this as a separate hypothetical run rather than replacing the original record.

Explain why three rows cannot establish a general ranking. List two non-score constraints that could disqualify B even in the original run. Finally write which evidence is still missing before making a deployment decision.

## Follow a complete external experiment
![Training fits eight rows, validation selects on two and test reports on two without returning to selection.](/assets/learning/model-evidence-flow.svg)

The offline kit's model_lab.py reads twelve fictional chronological records, checks identity/units/splits, fits the eight training rows, compares a linear model with the training-mean baseline on validation, then reports held-out errors. Inspect experiment.json and actual predictions, rather than a supplied score.

The worked fit is hours = 1 + 2 × kilometres. Validation predictions [19,21] against [19,20] have MAE .5 hours, versus baseline 9.5. After the stated selection rule, test predictions [23,25] against [22,25] have MAE .5, versus baseline 13.5. This small constructed sample demonstrates the chain; it cannot establish reliable delivery forecasting.

Independent: change only the eight training targets by +1 in a copy, preserve validation/test, predict coefficients/errors, then execute and explain the change. Retain source, code, split, candidate choice and errors. For a difficult case, inspect a unit change: a value may pass a range check with the wrong meaning. State what needs source confirmation or human judgment.

Primary reference on leakage and fitted preprocessing: https://scikit-learn.org/stable/common_pitfalls.html
