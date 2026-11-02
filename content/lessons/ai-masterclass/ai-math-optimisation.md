# Read the mathematics as a computation

## Vectors and dimensions
A scalar is one number. A vector is an ordered collection of numbers; its positions have meaning. A matrix is a rectangular collection that can transform vectors or hold rows of observations. If X has n rows and d features, and w has d weights, Xw produces n predictions before a bias is added. Shape mismatches are often a more useful debugging clue than the final error message.

For x = [2, 3] and w = [4, -1], the dot product x·w is 2×4 + 3×(-1) = 5. With bias b = 1, the linear score is 6. A large weight is meaningful only relative to the feature's units and scale. Changing metres to centimetres changes numerical coefficients without changing the underlying physical relationship if the transformation is handled correctly.

Worked matrix: A = [[1, 2], [0, -1]] and v = [3, 4]. The first output is 1×3 + 2×4 = 11; the second is 0×3 - 1×4 = -4. Thus Av = [11, -4]. Matrix multiplication combines each row with the input vector; it is not elementwise multiplication of matching positions.

## Derivatives describe sensitivity
For f(w) = w², the derivative f'(w) = 2w describes the local rate of change. A finite difference [f(w+h)-f(w)]/h approximates that rate for small h. A gradient is the collection of partial derivatives when there are several parameters. It indicates the direction of local steepest increase under the usual Euclidean geometry; gradient descent steps in the opposite direction.

For a simple prediction y_hat = wx and squared error L = (wx-y)², the chain rule gives dL/dw = 2(wx-y)x. The outside square contributes 2(wx-y); the inside expression contributes x. This small chain is the same principle used repeatedly in neural-network backpropagation.

## Worked gradient step
Let x = 2, y = 6 and initial w = 1. Prediction is 2, error is -4 and loss is 16. Gradient is 2×(-4)×2 = -16. With learning rate η = 0.1, update w_new = w - η×gradient = 1 - 0.1×(-16) = 2.6. New prediction is 5.2 and new squared loss is 0.64. This step improves this one example; it says nothing yet about unseen examples.

Small annotated calculation:

```
x = 2
y = 6
w = 1
prediction = w * x
error = prediction - y
loss = error * error
gradient = 2 * (prediction - y) * x
updated = w - 0.1 * gradient
print(loss)
print(gradient)
print(updated)
```

Expected lines are `16`, `-16` and `2.6`. If the update adds the gradient instead, w becomes -0.6 and the loss grows to 51.84. A sign mistake can look like 'the model will not learn'. Inspect a single step before changing architecture or training longer.

## Learning rate and optimisation
A learning rate controls step size. Too large a step can overshoot; too small a step can make progress slow. In this example, η = 1 moves w to 17 and makes the next error enormous. Real losses are not generally simple bowls with one parameter. Mini-batch stochastic gradient descent estimates a gradient from a subset of examples, introducing noise. Optimisers such as Adam also maintain state; they do not remove the need for suitable data, evaluation and tuning.

Distinguish parameters learned from data (weights, biases) from hyperparameters chosen by the practitioner (learning rate, model size, regularisation). Tune hyperparameters using training/validation procedures. Do not repeatedly choose them by inspecting a supposedly untouched test set.

## Norms, distance and scaling
The Euclidean length of [3, 4] is sqrt(3²+4²) = 5. Distance and dot-product comparisons depend on scale. If one feature ranges from 0 to 1 and another from 0 to 100, the second can dominate a distance-based method unless the representation is appropriate. Standardisation must be fitted using training data only; using the whole dataset can leak information from evaluation rows.

Regularisation adds a penalty, such as λΣw², to discourage some kinds of complexity. Its effect is a modelling choice, not a universal guarantee against overfitting. A lower training loss can coexist with worse validation performance. Record both and inspect the task-specific metric.

## Common mistakes
Mixing matrix and elementwise multiplication, ignoring dimensions, reversing the gradient sign, treating one successful step as generalisation, and scaling on test data. Equations should help you locate these errors rather than serve as decoration.

## Your turn
Compute [1, -2]·[3, 4], then add bias 2. Answer: -5 before bias and -3 after. For the gradient example, calculate the update with η = 0.05: w becomes 1.8 and squared loss becomes 5.76. Explain why the smaller step improves less on this particular example and why that does not establish a universally best learning rate. Save your steps and a shape diagram in Notes.

## References
3Blue1Brown's mathematical explanations and fast.ai's technical curriculum provide further study. The dot products, matrix, derivative and worked gradient calculations here are original MBANI examples. External tensor libraries are introduced in their own setup guides.

## Source register and next practice

- Grant Sanderson / 3Blue1Brown: https://www.3blue1brown.com/lessons/backpropagation/
- Jeremy Howard / fast.ai: https://course.fast.ai/

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.
