# Rates, totals, and averages

Data work often begins with a simple question: how much, how often, or how typical? The calculation is not the whole answer. You must name what was counted and what you divided by.

## Use the right quantity

Total revenue adds money across orders. Average order value divides total revenue by the number of orders. A conversion rate divides successful actions by eligible opportunities. A percentage without its denominator is not an interpretable metric.

```text
mean = total of values / number of values
conversion rate = purchases / visits
```

If six orders produced 900 in revenue, the mean revenue per order is 150. That does not mean every order was 150, and it does not predict the next order.

## A local workflow

1. Write the decision question first: for example, “Which region produced the most revenue?”
2. Name the numerator and denominator before calculating a rate.
3. Check units: money, orders, people, or days should never be silently mixed.
4. State one limitation, such as a small sample or a short time range.

## Common mistakes

- Averaging averages without checking whether groups have equal sizes.
- Reporting 20% without saying 20% of what.
- Treating a mean as the most common individual value.

## Check yourself

Three shifts sold 18, 24, and 31 items. The total is 73 and the mean is 73 / 3. Say both values and explain why neither is a conversion rate.

## Optional technical extension: vectors and a linear model

The Analytics foundation task uses the totals and rates above. These technical extensions preview Data Science and AI mathematics; revisit them in those modules. They add no Python prerequisite to the Analytics entry task.
A vector is an ordered list. For features [units, opening_hours], weights [2,3] and inputs [4,5], the dot product is 4×2+5×3=23. Swapping feature order changes meaning even when the lists have the same length. If each row of X is an observation, X has shape n×p; weights have length p; Xw gives one score per row. With rows [1,2] and [3,4] and weights [2,−1], the scores are 0 and 2. A bias adds a constant to each score.

A one-feature prediction is y_hat=wx+b. The weight's unit is output units per input unit; the bias uses output units. Scaling metres to centimetres changes the numerical weight needed for the same prediction. Learn any scaling parameters from training data only.

## Optional technical extension: derivatives and one optimisation step
For half squared loss L=0.5(wx−y)^2, the chain rule gives dL/dw=(wx−y)x. With x=2,w=1,y=3, prediction=2 and gradient=−2. At learning rate 0.1, w_new=1−0.1(−2)=1.2. Loss changes from 0.5 to 0.18. This single calculation proves neither convergence nor generalisation. With ordinary squared loss, both loss and gradient are twice as large.

A large step can overshoot: learning rate 1 gives w_new=3 and loss=4.5. A smaller training loss concerns the training objective; a held-out check asks a different question. There is no universal learning rate for all input scales.

## Optional technical extension: calculation and review
For x=3,w=1,y=6 and ordinary squared loss, compute prediction, gradient and one update at rate 0.05. Answers after attempting: prediction=3; gradient=2(3−6)3=−18; new weight=1.9; new prediction=5.7; loss=0.09. Explain why changing the loss definition without changing the derivative is wrong. Save units, feature order and working in Notes. These calculations need no Python; technical code checks occur after the setup lessons.

## References
OpenStax Calculus, chain rule: https://openstax.org/books/calculus-volume-1/pages/3-6-the-chain-rule
