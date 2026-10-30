# Hypothesis tests and fair experiments

A hypothesis test asks whether observed data would be surprising under a stated null model. It is not a machine for declaring a hypothesis true or false. Experiments can strengthen causal evidence when treatment is assigned fairly, outcomes are measured consistently, and the study is large enough for the decision. Even then, transfer to a different population or time period needs judgment.

## From a question to a testable comparison

Start with a decision question, such as whether a new checkout page changes conversion in a defined population and time period. Write a null hypothesis, usually “no difference” or “no effect,” and an alternative that matches the decision. Decide the outcome, comparison, stopping rule, and analysis plan before inspecting results. This prevents repeatedly trying variants until one looks exciting.

## A practical workflow

1. Define who is eligible, what is assigned, and what one outcome row means.
2. Choose a primary metric and a minimum practically important difference.
3. Randomly assign comparable eligible units where an experiment is appropriate and ethical.
4. Protect assignment, log exclusions, and avoid changing the metric or stopping rule after seeing results.
5. Estimate the difference and its uncertainty; inspect data quality and harms as well as a p-value.
6. Make a bounded recommendation: describe the tested setting, trade-offs, and what follow-up evidence is needed.

## Reading a p-value carefully

Under the null model and its assumptions, a p-value is the probability of results at least as incompatible with that model as the observed result. It is not the probability that the null is true, the chance the result will replicate, or a measure of business importance. A small p-value can accompany a trivial effect; a larger p-value can accompany an important but imprecisely estimated effect.

## Common mistakes

- Saying “not significant” proves no difference exists.
- Running many comparisons and reporting only the favorable one.
- Treating random sampling as if it were random assignment.
- Recommending a rollout without checking effect size, uncertainty, fairness, cost, and operational risk.

## Check yourself

Write a null hypothesis for a randomized comparison of two email subject lines. Then name one result that would still make you cautious even if its p-value were small.

## Your turn

Inspect the synthetic marketing-campaign rows. They are observational teaching data, not a randomized experiment. Practice calculating descriptive channel rates, then list the missing assignment and exposure information you would need before claiming one channel caused a conversion difference.
