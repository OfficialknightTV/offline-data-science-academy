# Build an experiment before choosing a complex model

## Define the learning problem
Supervised learning uses input features with target values. Regression predicts a quantity; classification predicts a category or score for categories. Unsupervised learning looks for structure without a supplied target, for example clusters or lower-dimensional representations. A cluster is not automatically a real customer segment or a causal explanation.

Write the unit of observation, target, prediction time, available features, intended decision and error consequences. Exclude information that would not be available at prediction time. A future refund status can make an offline sales-risk model look excellent while being unavailable when a new order arrives. Leakage is a problem in task framing as well as preprocessing.

## Workflow: baseline, split, fit, compare
1. Inspect the data, missingness, duplicates and label definition.
2. Choose a split that matches the intended future use: stratified random rows when appropriate, grouped split for related entities, chronological split for forecasting.
3. Establish a simple baseline such as majority class or training-set mean.
4. Fit preprocessing on training data only and combine it with the model in a pipeline.
5. Tune using a validation set or suitable cross-validation.
6. Evaluate once on the held-out test set, inspect errors and record limitations.

A good score on a toy dataset demonstrates mechanics, not readiness for a real deployment. Keep a reproducible experiment record: data version, code, software versions, split, random seed, hyperparameters, metric definition and actual results.

## Worked regression calculation
Observed targets [2, 4, 6]; predictions [3, 4, 5]. Errors are [1, 0, -1]. Mean absolute error is (1+0+1)/3 = 2/3. Mean squared error is (1+0+1)/3 = 2/3. Root mean squared error is sqrt(2/3), about .8165. These two errors happen to match numerically here because the nonzero absolute errors are one. They generally differ. MAE has the target's units; MSE has squared units.

A baseline predicting the training mean is a useful comparator only if that mean was learned from training data. Do not choose a baseline using the test targets and call it an independent evaluation.

## Annotated external classification pipeline
This code belongs in the separate environment described in the setup guide, with scikit-learn installed there. The Academy does not execute these imports or training calls.

```
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

X_train = [[0], [1], [2], [7], [8], [9]]
y_train = [0, 0, 0, 1, 1, 1]
X_test = [[1], [8]]

model = make_pipeline(
    StandardScaler(),                  # fitted only on X_train
    LogisticRegression(random_state=0)
)
model.fit(X_train, y_train)
print(model.predict(X_test).tolist())
```

Expected prediction for this deliberately separated toy example is `[0, 1]` with standard supported defaults. Record the actual package version and output. If yours differs, inspect input shape, label order and configuration instead of silently replacing the result. These test values are intentionally simple and overlap the training range; they are a code-verification example, not an estimate of real-world accuracy or a substitute for a proper evaluation dataset.

## Worked clustering step
Take one-dimensional points [1, 2, 8, 9] and initial centres 1 and 9. Assign each point to the nearer centre: [1,2] and [8,9]. Update centres to their means: 1.5 and 8.5. Assignments remain unchanged on the next step. The total squared distance within clusters is four times .25, or 1. K-means seeks a low within-cluster squared distance but depends on scaling, chosen k and initialisation. It favours some cluster shapes and may impose structure where none is meaningful.

For dimensionality reduction, PCA finds orthogonal directions of high variance after an appropriate centring/scaling decision. A high-variance direction is not automatically the feature most relevant to the business outcome. Inspect reconstruction, stability and downstream utility; do not assign causal meanings to components without evidence.

## Explain and inspect errors
For classification, examine a confusion matrix, precision/recall and relevant groups. For regression, inspect residuals across ranges and time. Compare the model with a simpler baseline and consider whether the added complexity justifies maintenance. Feature importance describes a model's use of features under a method; it does not automatically establish causation.

Continue with the shared ML workflow lessons in this module for feature contracts, repeatable pipelines, model comparison and introductory text representation. They establish a genuine foundation for neural networks and transformers without adding a separate engineering course.

## Common mistakes
Training and testing on the same rows, scaling the full dataset, tuning on test outcomes, ignoring a majority-class baseline, treating clusters as objective human categories, and reporting a metric without split or denominator.

## Your turn
Calculate MAE/MSE for targets [1,3] and predictions [2,5]: MAE = 1.5 and MSE = 2.5. Design a split for repeated orders from the same customers and explain leakage risk. Perform the four-point clustering step by hand, then propose one case where its segments would be misleading. Save a complete experiment plan and labelled expected outputs in Notes. External execution is optional; substantial practical work stays outside the Academy.

## References
Official scikit-learn getting-started, pipeline, clustering and model-evaluation documentation; StatQuest; and fast.ai are listed in the research register. The arithmetic, toy arrays and experiment questions are original MBANI examples.

## Source register and next practice

- scikit-learn project: https://scikit-learn.org/stable/getting_started.html
- Josh Starmer / StatQuest: https://statquest.org/video_index.html
- Jeremy Howard / fast.ai: https://course.fast.ai/

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Follow a complete external experiment
![Training fits eight rows, validation selects on two and test reports on two without returning to selection.](/assets/learning/model-evidence-flow.svg)

The offline kit's model_lab.py reads twelve fictional chronological records, checks identity/units/splits, fits the eight training rows, compares a linear model with the training-mean baseline on validation, then reports held-out errors. Inspect experiment.json and actual predictions, rather than a supplied score.

The worked fit is hours = 1 + 2 × kilometres. Validation predictions [19,21] against [19,20] have MAE .5 hours, versus baseline 9.5. After the stated selection rule, test predictions [23,25] against [22,25] have MAE .5, versus baseline 13.5. This small constructed sample demonstrates the chain; it cannot establish reliable delivery forecasting.

Independent: change only the eight training targets by +1 in a copy, preserve validation/test, predict coefficients/errors, then execute and explain the change. Retain source, code, split, candidate choice and errors. For a difficult case, inspect a unit change: a value may pass a range check with the wrong meaning. State what needs source confirmation or human judgment.

Primary reference on leakage and fitted preprocessing: https://scikit-learn.org/stable/common_pitfalls.html
