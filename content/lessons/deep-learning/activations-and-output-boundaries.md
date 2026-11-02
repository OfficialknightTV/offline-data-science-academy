# Activations and outputs: do not confuse a score with a decision

Neural-network training usually uses differentiable activations so a learning procedure can adjust weights from a loss signal. ReLU is one simple activation: it returns zero for a negative score and otherwise returns the score. It is a mathematical transformation, not a probability, explanation, or instruction to take action.

## Calculate ReLU on supplied scores

The scores below are already calculated weighted sums. This exercise uses them only to practice the activation. It does not train weights or establish how a real system should classify records.

```python
scores = [-3, 0, 2]
for score in scores:
    if score < 0:
        print(0)
    else:
        print(score)
```

The output is 0, 0, and 2. ReLU preserves positive magnitude but discards negative magnitude. That may help a trainable architecture represent patterns, yet it can also lose information. Architecture and activation choices need comparison on a documented development process, not intuition from one row.

## Separate values from claims

A raw score can be negative, positive, large, or small. It is not automatically a probability between zero and one. Even a calibrated probability would describe a defined population under particular assumptions; it would not decide fairness, safety, eligibility, or whether a person should be reviewed. A decision threshold adds another policy choice with costs and accountable oversight.

Record the score transformation, output interpretation, threshold policy if any, calibration evidence, population, and human-review boundary. If an output is used to prioritize work, inspect who is delayed, missed, or over-routed and keep a correction path.

## Workflow: evaluate an output boundary

1. Document the feature contract and the weighted-score calculation.
2. State the activation and its purpose in the architecture.
3. Define whether output is a score, probability estimate, ranking, or a review signal.
4. Select thresholds using development evidence and stated error costs, not final-test retries.
5. Evaluate the frozen workflow against a baseline on the intended held-out population.
6. Review errors, calibration limits, runtime, resource use, and human consequences before any broader use.

If a score rises from 0.2 to 0.8 after a code change, do not conclude the person or item changed. Check the model version, feature units, population, and output definition first.

## Your turn

Apply ReLU to [-1, 4, -2, 6] and predict 0, 4, 0, 6. Then explain why the output 6 is not a 600% probability. Write one question a reviewer should ask before a score is converted into a queue priority.

## Trace and check a complete small gradient workflow
The kit's neural_attention_lab.py defines a two-hidden-unit tanh network with seven parameters. Follow input → activation → weighted output → error → derivative, then compare analytic derivatives with central finite differences before optimisation. The supplied maximum discrepancy is about 1.23e-11. At learning rate .1 over 200 updates, mean half-squared training loss falls from about .23284 to .0009338; separately reported held-out loss is about .0004598.

These executed numbers illustrate tiny synthetic mechanics, not a useful general model. Independent: change one training target, predict which derivatives depend on its error and repeat the numerical check. Try a larger learning rate and retain failed runs; executing successfully or reducing training loss alone does not establish generalisation.

The shared 2×2 kernel [[1,0],[0,-1]] over [[1,2,0],[0,1,3],[2,1,0]] produces [[0,-1],[-1,1]]. This is unflipped cross-correlation, commonly used in CNN layers. ReLU keeps only the final 1. Change the bottom-right input from 0 to 4 and calculate the affected patch before running. This is not a trained image classifier.

For later framework study: https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html
