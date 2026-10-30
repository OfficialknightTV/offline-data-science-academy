# Choose a baseline for the problem

A baseline is the simplest credible method against which every later model is compared. It prevents “complex” from being mistaken for “useful.”

## Match task and baseline

- Regression predicts a number: start with a mean-value baseline or simple linear model.
- Classification predicts a category: start with a majority-class or simple rule baseline.
- Clustering groups similar observations: start by checking whether the chosen features and scale make sense.

The right model depends on error cost, available data, interpretability, and how the prediction will be used. A model with a slightly higher score can be worse if nobody can audit or safely act on it.

## A disciplined workflow

1. Write the decision and target.
2. Establish a baseline.
3. Train only on training data.
4. Compare on held-out data.
5. Review errors by meaningful groups.

## Check yourself

If the target is `paid_late` with values yes or no, identify the task type and a baseline that does not require a package or model runtime.
