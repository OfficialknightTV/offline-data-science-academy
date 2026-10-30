# Neural units: calculate a transparent starting point

A neural network combines numerical inputs through learned weights and nonlinear functions. It can represent useful patterns, but it does not replace a clear problem definition, valid split, baseline, or human accountability. Begin with a small transparent unit so every calculation can be checked before using a library or a larger model.

## Calculate a weighted score

A simple unit multiplies each input by a weight, adds a bias, and applies an output rule. In this classroom example, the rule is a hard threshold: output 1 when the score is at least zero and otherwise output 0. A hard threshold is useful for arithmetic but is not differentiable, so it is not the activation normally used to train neural networks with gradient descent. This is a teaching rule, not a trained classifier or a suitable decision rule for people.

```python
inputs = [2, 3]
weights = [0.5, -1]
bias = 2
score = 0
for index in range(len(inputs)):
    score = score + inputs[index] * weights[index]
score = score + bias
print(score)
if score >= 0:
    print(1)
else:
    print(0)
```

The output is 0.0 and 1. Each input must have the same meaning, unit, and order used when the weights were created. Swapping columns can produce a valid-looking number with a different meaning. A bias is also a learned parameter in a real model; it should come from documented training, not arbitrary trial and error on final test rows.

## Compare with a baseline first

Before training a network, define a simpler comparison such as a majority-class prediction, last value, or a transparent rule. Evaluate both on the same held-out population using an appropriate metric. A larger model can overfit a small or unrepresentative dataset while producing a better-looking development score.

Record input version, feature contract version, split, architecture, initialization or seed when relevant, training settings, baseline, metric, result, runtime, hardware constraints, and limitations. A hardware limit is a real constraint: a learner can use small examples and careful experiments without pretending every model must run locally.

## Workflow: prepare a small neural experiment

1. State the prediction moment, target, benefit, and harmful error before choosing an architecture.
2. Validate feature order, units, missing-value policy, and availability using the feature contract.
3. Create a train/validation/test split that respects repeated entities or time.
4. Measure a transparent baseline on the same population.
5. Start with a small architecture and fixed, documented settings.
6. Compare error patterns, runtime, and resource use; retain the complete experiment record.
7. Freeze a selection before final evaluation and keep a human review path for consequential use.

If a network score changes each run, investigate data order, random initialization, dependencies, and evaluation leakage. Repeating a random run until it looks good is not evidence of an honest result.

## Your turn

Use inputs [4, 1], weights [0.5, -1], and bias 0. Calculate the score and threshold output before running code: 1.0 and 1. Then use inputs [1, 4] with the same weights and bias. Explain why the changed score does not mean the second input is inherently worse; the feature positions have different documented meanings.

Write a note naming one baseline you would compare with a neural unit and one resource limit you would record. State why this classroom calculation cannot demonstrate model training, fairness, or deployment readiness.
