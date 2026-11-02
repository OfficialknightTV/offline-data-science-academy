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

## Follow a gradient through positive ReLU
Let z=wx+b, a=max(0,z), L=0.5(a−y)^2. For x=2,w=1,b=0,y=3, z=2,a=2,L=0.5. Local derivatives are dL/da=−1 and da/dz=1 because z>0. Thus dL/dw=−1×1×2=−2 and dL/db=−1. Backpropagation applies the chain rule across a computation graph.

Updating both parameters at rate 0.1 gives w=1.2,b=0.1, output=2.5 and loss=0.125. Updating only w gives output=2.4 and loss=0.18. State which parameters changed; otherwise different calculations look inconsistent.

When z<0, the ReLU derivative is zero, so this example gives zero gradient through the unit. At zero the derivative is undefined; implementations choose a convention, commonly zero. A stopped gradient differs from a perfect prediction.

## A two-layer chain
Let h=2w1 with w1=1, output a=w2*h with w2=3 and target 5. Output=6 and half squared loss=0.5. Derivatives are dL/dw2=(6−5)*h=2 and dL/dw1=(6−5)*w2*2=6. Updating only the second layer ignores a path through which the loss depends on the first parameter. Backpropagation reuses intermediate values rather than guessing independent weight changes.

## Plan an external training loop
Record dataset version and split; fit preprocessing on training only; define model and loss; clear accumulated gradients; compute a forward pass; backpropagate; update parameters; and inspect validation. Keep test data out of tuning. A small calculation can check one gradient but cannot establish that a large network trained or deployed successfully.

Independent case: x=3,w=1,b=0,y=6, half squared loss. Gradients are −9 for w and −3 for b. Update both at rate 0.05: w=1.45,b=0.15, output=4.5, loss=1.125. Explain why a larger learning rate may overshoot. Save working and corrections in Notes.

## Reference
The AI Masterclass neural/CNN module extends this to convolution and frameworks. Further chain-rule teaching: https://www.deeplearningbook.org/contents/mlp.html . No framework is installed by this lesson.

## Trace and check a complete small gradient workflow
The kit's neural_attention_lab.py defines a two-hidden-unit tanh network with seven parameters. Follow input → activation → weighted output → error → derivative, then compare analytic derivatives with central finite differences before optimisation. The supplied maximum discrepancy is about 1.23e-11. At learning rate .1 over 200 updates, mean half-squared training loss falls from about .23284 to .0009338; separately reported held-out loss is about .0004598.

These executed numbers illustrate tiny synthetic mechanics, not a useful general model. Independent: change one training target, predict which derivatives depend on its error and repeat the numerical check. Try a larger learning rate and retain failed runs; executing successfully or reducing training loss alone does not establish generalisation.

The shared 2×2 kernel [[1,0],[0,-1]] over [[1,2,0],[0,1,3],[2,1,0]] produces [[0,-1],[-1,1]]. This is unflipped cross-correlation, commonly used in CNN layers. ReLU keeps only the final 1. Change the bottom-right input from 0 to 4 and calculate the affected patch before running. This is not a trained image classifier.

For later framework study: https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html
