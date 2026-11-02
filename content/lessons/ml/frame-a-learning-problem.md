# Frame the prediction before choosing a model

Machine learning is useful only when a prediction can improve a real decision. Start with the decision, target, and data boundary—not an algorithm name.

## Four parts of a learning problem

- **Decision:** what will change if the prediction is useful?
- **Target:** the value to predict, such as whether a customer will cancel.
- **Features:** information available before that target is known.
- **Evaluation split:** data held back to test the finished workflow.

Predicting a number, such as next week's revenue, is regression. Predicting a label, such as `will_cancel`, is classification. If there is no target and the goal is to find patterns, clustering may be appropriate.

## Leakage is a false shortcut

Leakage happens when a feature includes information that would not be available at prediction time. A cancellation confirmation date cannot be used to predict whether a customer will cancel. A leaked model can score well in a notebook and fail immediately in real use.

## Name the costly error before training

For a binary alert, a **false positive** flags something that is actually safe. A **false negative** misses something that is actually risky. Neither is automatically worse: write down who is affected, the likely harm, the cost of review, and the safeguard before choosing a threshold or treating a score as good enough.

For example, a safety alert that misses a dangerous item has a false negative. A team may decide that this deserves especially close review, while still measuring the workload created by false positives.

## Check yourself

For a late-delivery warning, name one target, two pre-delivery features, and one field you must not use because it is known only after delivery. Then state which error would matter most to the people who act on the warning and why.

## Follow a complete external experiment
![Training fits eight rows, validation selects on two and test reports on two without returning to selection.](/assets/learning/model-evidence-flow.svg)

The offline kit's model_lab.py reads twelve fictional chronological records, checks identity/units/splits, fits the eight training rows, compares a linear model with the training-mean baseline on validation, then reports held-out errors. Inspect experiment.json and actual predictions, rather than a supplied score.

The worked fit is hours = 1 + 2 × kilometres. Validation predictions [19,21] against [19,20] have MAE .5 hours, versus baseline 9.5. After the stated selection rule, test predictions [23,25] against [22,25] have MAE .5, versus baseline 13.5. This small constructed sample demonstrates the chain; it cannot establish reliable delivery forecasting.

Independent: change only the eight training targets by +1 in a copy, preserve validation/test, predict coefficients/errors, then execute and explain the change. Retain source, code, split, candidate choice and errors. For a difficult case, inspect a unit change: a value may pass a range check with the wrong meaning. State what needs source confirmation or human judgment.

Primary reference on leakage and fitted preprocessing: https://scikit-learn.org/stable/common_pitfalls.html
