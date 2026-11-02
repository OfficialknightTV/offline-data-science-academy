# Repeatable pipelines: fit once, apply consistently

A pipeline is an ordered set of steps that turns an input into a result. For a model, those steps might validate feature definitions, fill missing values, scale numbers, and make predictions. Order matters: changing units after applying a threshold changes the decision. Reproducibility requires the same input version, preparation parameters, code, and environment, not merely rerunning the last notebook cell.

## Separate fitting from application

Fitting learns a parameter from training data. Application uses that saved parameter on another row without changing it. For example, centering subtracts a training mean. If training values are 2, 4, and 6, the center is 4. A later value of 10 becomes 6. Recomputing the center from later rows changes the meaning of the transformed feature and lets evaluation data influence preparation.

The following classroom pipeline assumes numeric inputs. Run it in Academy Python practice. It demonstrates preparation and a fixed rule, not a trained statistical model.

```python
def fit_center(training):
    return sum(training) / len(training)

def predict(value, center):
    centered = value - center
    if centered >= 3:
        return 1
    return 0

training = [2, 4, 6]
center = fit_center(training)
print(center)
for value in [4, 10]:
    print(predict(value, center))
```

Expected output is 4.0, 0, and 1 on separate lines. The threshold of 3 is fixed for this exercise. It was not selected using these evaluation rows. In a real experiment, select tunable settings using training/validation evidence, then evaluate the frozen workflow on the final test set.

## Workflow: make a run reproducible

1. Record the input version, feature contract, and train/validation/test split.
2. Fit preparation only on training rows. Stop if training is empty; this example otherwise divides by zero.
3. Record the fitted center beside the rule and its threshold. A center without its units and feature definition is incomplete.
4. Apply the saved preparation in the same order to every evaluation row.
5. Record predictions, metric definitions, and results under a new run identifier.
6. Restart your interpreter and rerun from the beginning. Compare both the fitted value and predictions, not just the final score.

In local notes, create a record named `centering-run-1`: training [2, 4, 6], center 4, arbitrary classroom units, centered threshold 3, evaluation inputs [4, 10], predictions [0, 1]. The raw-value decision boundary is 7. Keep this record when you change an experiment; do not overwrite it with the best result.

## Debug a changed result

If the center changes when only evaluation inputs change, fitting is using the wrong rows. If a prediction changes after restarting, check for notebook variables left over from an earlier run. If all values shift together, check feature order and units before adjusting thresholds. Random seeds can help repeat randomized algorithms, but they cannot correct different data, dependencies, or preparation code.

## Your turn

Change evaluation inputs to [7, 6]. Predict the outputs before running: center 4.0, then predictions 1 and 0. Run twice and confirm the training center stays fixed. Next use training [3, 6, 9], evaluation [8, 10], and centered threshold 3. Calculate the new center and predictions independently; expect 6.0, 0, 1.

Explain in a note why identical reruns do not prove useful predictions. A repeatable mistake is still a mistake; performance needs a baseline, held-out evidence, and scrutiny of the intended use.

## Follow a complete external experiment
![Training fits eight rows, validation selects on two and test reports on two without returning to selection.](/assets/learning/model-evidence-flow.svg)

The offline kit's model_lab.py reads twelve fictional chronological records, checks identity/units/splits, fits the eight training rows, compares a linear model with the training-mean baseline on validation, then reports held-out errors. Inspect experiment.json and actual predictions, rather than a supplied score.

The worked fit is hours = 1 + 2 × kilometres. Validation predictions [19,21] against [19,20] have MAE .5 hours, versus baseline 9.5. After the stated selection rule, test predictions [23,25] against [22,25] have MAE .5, versus baseline 13.5. This small constructed sample demonstrates the chain; it cannot establish reliable delivery forecasting.

Independent: change only the eight training targets by +1 in a copy, preserve validation/test, predict coefficients/errors, then execute and explain the change. Retain source, code, split, candidate choice and errors. For a difficult case, inspect a unit change: a value may pass a range check with the wrong meaning. State what needs source confirmation or human judgment.

Primary reference on leakage and fitted preprocessing: https://scikit-learn.org/stable/common_pitfalls.html
