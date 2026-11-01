# Loss, validation, and overfitting: measure learning honestly

Training adjusts parameters to reduce a loss on training examples. A loss is a defined measure of mismatch, not a guarantee that a model is useful. When loss falls on training data but performance worsens on held-out validation data, the model may be overfitting: adapting too closely to its development examples instead of learning a pattern that transfers.

## Calculate a simple error measure

For a small numeric classroom example, mean absolute error averages the distance between each prediction and actual value. Lower is better only for the specified target, population, and error cost. It does not capture all harms or constraints.

```python
actual = [4, 8, 10]
prediction = [5, 6, 12]
total = 0
for index in range(len(actual)):
    error = actual[index] - prediction[index]
    if error < 0:
        error = -error
    total = total + error
print(round(total / len(actual), 2))
```

The output is 1.67. Keep actual and prediction rows aligned and use the same population for every candidate. A loss value is not a probability and it does not say whether errors are concentrated on a group, time period, or important rare case.

## Use validation without leaking the final test

Use training data to fit parameters and validation data to select bounded choices such as architecture size, training duration, or a regularization setting. Once you choose a workflow, freeze it and evaluate once on the final test under the documented plan. If you keep changing the workflow because of final-test results, that test has become development data.

Signs of possible overfitting include a widening gap between training and validation loss, unstable validation results, or a complex model that barely improves a transparent baseline. These are prompts to investigate, not automatic diagnoses. Check data leakage, split design, label quality, duplicates, and feature availability before adding layers or running longer.

## Workflow: record a training decision

1. Record input and label versions, split rule, baseline, architecture, initialization or seed, and resource limits.
2. Plot or save training and validation measurements by epoch or run, keeping units and population explicit.
3. Define in advance what result would stop training or reject a candidate.
4. Investigate a concerning gap with the data and error slices, not only another metric.
5. Select a frozen workflow using development evidence and document its limitation.
6. Run the final evaluation once, preserve the result, and keep human review boundaries for consequential use.

Stopping earlier can reduce overfitting, but it does not fix unsuitable data, biased labels, an invalid objective, or unsafe use. A smaller model may be easier to inspect and cheaper to run; it still needs honest evaluation.

## Your turn

For actual [3, 7, 11] and prediction [2, 9, 10], calculate mean absolute error before running code. Expect 1.33. Then imagine training loss falls from 2.0 to 0.3 while validation loss rises from 1.1 to 2.4. Write two checks you would make before changing architecture, and state why you would not keep selecting settings on final-test results.

## Trace and check a complete small gradient workflow
The kit's neural_attention_lab.py defines a two-hidden-unit tanh network with seven parameters. Follow input → activation → weighted output → error → derivative, then compare analytic derivatives with central finite differences before optimisation. The supplied maximum discrepancy is about 1.23e-11. At learning rate .1 over 200 updates, mean half-squared training loss falls from about .23284 to .0009338; separately reported held-out loss is about .0004598.

These executed numbers illustrate tiny synthetic mechanics, not a useful general model. Independent: change one training target, predict which derivatives depend on its error and repeat the numerical check. Try a larger learning rate and retain failed runs; executing successfully or reducing training loss alone does not establish generalisation.

The shared 2×2 kernel [[1,0],[0,-1]] over [[1,2,0],[0,1,3],[2,1,0]] produces [[0,-1],[-1,1]]. This is unflipped cross-correlation, commonly used in CNN layers. ReLU keeps only the final 1. Change the bottom-right input from 0 to 4 and calculate the affected patch before running. This is not a trained image classifier.

For later framework study: https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html
