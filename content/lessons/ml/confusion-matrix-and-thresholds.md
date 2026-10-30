# Confusion matrices and thresholds

Accuracy is the share of predictions that are correct, but it can hide the errors that matter. A confusion matrix names true positives, true negatives, false positives, and false negatives. A threshold changes how often a score is called positive; it can trade missed positives for extra review work.

## Calculate before interpreting

For a binary result, define the positive class and the decision population. Record all four cells. Recall is `TP / (TP + FN)` when the positive cases are the concern. Precision is `TP / (TP + FP)` when review capacity and false alarms matter. Accuracy is `(TP + TN) / total`; use it only with the class balance and error costs in view.

## Choose a threshold with people and costs in mind

Lowering a threshold may catch more positives while increasing false positives. Raising it may reduce review burden while missing more positives. The threshold is a decision policy, not a neutral model fact. For safety, credit, health, or employment decisions, define a human review boundary and do not infer deployment readiness from a small synthetic score.

## Workflow

1. Name the positive class and decision population.
2. Write TP, TN, FP, and FN from the same evaluation rows.
3. Calculate each metric with its denominator visible.
4. Compare threshold options against review capacity and error costs.
5. Record the human decision boundary and remaining uncertainty.

## Common mistakes and troubleshooting

Do not swap the positive label, divide by the wrong total, or report a metric without its denominator. If precision or recall is undefined because its denominator is zero, report that condition explicitly instead of silently substituting zero.

## Check yourself

Given TP=8, TN=9, FP=2, FN=1, calculate accuracy and recall. State which error a safety reviewer should inspect first and why.

## Your turn

Complete the confusion-matrix exercise, then write a threshold recommendation that names review capacity, error costs, and one uncertainty.
