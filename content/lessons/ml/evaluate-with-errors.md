# Evaluate a model by its errors

A score is a summary, not a safety case. Evaluate on data that was not used to fit the model, then inspect which kinds of mistakes it makes.

## Keep the split honest

Use training data to fit a method and held-out data to estimate how it behaves on new cases. Do not tune repeatedly on the held-out set, and do not let future information leak into a past prediction.

## Read the confusion matrix

- **True positive:** the positive case was correctly flagged.
- **True negative:** the negative case was correctly left unflagged.
- **False positive:** a negative case was flagged; this may cost review time.
- **False negative:** a positive case was missed; this may carry greater harm.

Accuracy is `(true_positive + true_negative) / all_cases`. It can hide serious problems when one class is rare, so report the error types and the decision cost alongside it.

## Offline practice workflow

1. Write down the prediction time and target.
2. Freeze a small held-out set before comparing approaches.
3. Calculate accuracy from the four confusion-matrix cells.
4. Inspect false positives and false negatives by meaningful groups.
5. State what the evidence cannot prove; a classroom score is not deployment approval.

For a transparent rule, keep the rule and threshold fixed before looking at the held-out cases. For each held-out row, make one prediction, compare it with the known outcome, and count correct predictions. This is evaluation, not training: do not adjust the rule because a particular held-out row was wrong.

## Check yourself

For 8 true positives, 9 true negatives, 2 false positives, and 1 false negative, calculate the accuracy and name one reason accuracy alone might be unsafe.
