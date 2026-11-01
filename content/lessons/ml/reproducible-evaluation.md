# Reproducible evaluation records

A credible evaluation is a record another person can rerun and challenge. It includes the dataset version, row grain, split rule, feature cutoff, baseline, metric definitions, results, and known limitations. A single score without this context is not a reproducible experiment.

## Make the evaluation inspectable

1. Freeze the question and evaluation population.
2. Record the baseline before comparing a model or rule.
3. Save the split or seed and state whether repeated entities or time are present.
4. Calculate metrics from a confusion matrix or documented formula.
5. Keep model selection evidence separate from the final test result.
6. Write what would change your conclusion and what a human reviewer must decide.

Use a small table with one row per evaluation run: version, split, baseline, metric, result, and limitation. This makes a later change visible rather than silently replacing an earlier claim.

## Boundaries

Reproducible does not mean correct, representative, fair, or deployable. A synthetic dataset and a transparent rule can teach evaluation while remaining unsuitable for a real automated decision. State those limits in the result itself.

## Workflow

1. Freeze the question and evaluation population.
2. Record the dataset version, split rule, and baseline.
3. Calculate the named metric from documented rows.
4. Save the result and limitation beside the code or query.
5. Ask another person to reproduce the result before sharing it.

## Check yourself

List the minimum fields a reviewer needs to reproduce an evaluation. Which field would reveal that a test set was used repeatedly for tuning?

## Your turn

Create a compact evaluation record for the supplied held-out rule. Include its baseline, split rule, metric, result, and one human-review boundary.

## Worked example: keep preparation inside the training boundary

A repeatable workflow must also record how missing values are handled. Suppose a numeric feature has training values 2, missing, and 6. Its training mean is 4. A held-out row contains 100. Including that row when calculating the replacement would produce 36 instead of 4: evaluation data would influence preparation before the model is evaluated.

Use the training rows to calculate the replacement once, then reuse that same value for every later row. Do not recalculate it from the validation or test population. This small example uses only the Academy's basic Python operations; it illustrates preparation, not model training.

```python
training = [2, None, 6]
held_out = [None, 100]
total = 0
observed = 0
for value in training:
    if value != None:
        total = total + value
        observed = observed + 1
if observed == 0:
    print('Stop: training has no observed values')
else:
    replacement = total / observed
    print(replacement)
    for value in held_out:
        if value == None:
            print(replacement)
        else:
            print(value)
```

Expected output is 4.0, 4.0, and 100 on separate lines. The first number is the saved preparation parameter; the next two are transformed held-out values. A real pipeline must also preserve feature names, types, units, and ordering. A column measured in cents cannot silently replace a column measured in currency units.

## Practice workflow: record and challenge a pipeline

1. Run the example in local Python practice and compare all three output lines.
2. Change only the held-out value 100 to 1000. The replacement must stay 4.0. If it changes, preparation is crossing the split boundary.
3. Replace every training value with `None`. Confirm that the workflow stops with its explicit message instead of dividing by zero or inventing a replacement.
4. Save a note containing the feature name, unit, permitted missing values, training-only replacement, split rule, and expected output. For this toy feature, name it `practice_measurement` and explicitly state that its units are arbitrary.
5. In a real project, save preparation parameters beside the model and apply them consistently when making new predictions. A later change needs a new experiment record and another evaluation.

Mean replacement is an example policy, not a universal recommendation. Missingness can carry information, outliers can distort a mean, and some features should be rejected when absent. Decide the policy using the question and training evidence. Do not use the final test result to repeatedly choose between policies.

## Independent check

Without copying the example, use training values 3, missing, and 9, and held-out values missing and 90. State the replacement and transformed values before running your code. Then explain why a completely missing training feature needs an explicit decision. Compare your result with a replacement of 6 and held-out values 6 and 90; investigate any difference before moving on.

## Follow a complete external experiment
![Training fits eight rows, validation selects on two and test reports on two without returning to selection.](/assets/learning/model-evidence-flow.svg)

The offline kit's model_lab.py reads twelve fictional chronological records, checks identity/units/splits, fits the eight training rows, compares a linear model with the training-mean baseline on validation, then reports held-out errors. Inspect experiment.json and actual predictions, rather than a supplied score.

The worked fit is hours = 1 + 2 × kilometres. Validation predictions [19,21] against [19,20] have MAE .5 hours, versus baseline 9.5. After the stated selection rule, test predictions [23,25] against [22,25] have MAE .5, versus baseline 13.5. This small constructed sample demonstrates the chain; it cannot establish reliable delivery forecasting.

Independent: change only the eight training targets by +1 in a copy, preserve validation/test, predict coefficients/errors, then execute and explain the change. Retain source, code, split, candidate choice and errors. For a difficult case, inspect a unit change: a value may pass a range check with the wrong meaning. State what needs source confirmation or human judgment.

Primary reference on leakage and fitted preprocessing: https://scikit-learn.org/stable/common_pitfalls.html
