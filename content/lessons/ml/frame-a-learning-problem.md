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
