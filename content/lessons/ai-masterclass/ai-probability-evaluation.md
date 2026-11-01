# Ask what a result means beyond its score

## Probability is conditional on a model and information
A probability describes uncertainty under stated assumptions. P(A|B) asks about A among cases where B holds; it is generally different from P(B|A). A classifier's score may rank cases well without matching their true frequencies. Calibration asks whether, for example, events assigned 0.7 occur roughly 70% of the time in a relevant set of cases. It does not mean every individual 0.7 prediction is correct.

Base rates matter. Suppose 1% of 10,000 synthetic cases are positive. A detector finds 90 of the 100 positives and incorrectly flags 495 of the 9,900 negatives. Among 585 flagged cases, only 90 are positive: precision is 90/585, about 15.4%. High sensitivity alone does not imply that a positive alert is usually correct. These are fictional arithmetic inputs, not a claim about a medical test.

## Worked confusion matrix
For another classroom classifier: true positives = 18, false positives = 6, false negatives = 2 and true negatives = 74. Total = 100. Accuracy = (18+74)/100 = 92%. Precision = 18/(18+6) = 75%. Recall = 18/(18+2) = 90%. Specificity = 74/(74+6) = 92.5%. F1 = 2PR/(P+R), about 81.8% for P=.75 and R=.9.

Choose metrics based on the decision and error costs. A high accuracy can hide failure on a rare but important class. A threshold changes which scores become positive labels. Compare the resulting false positives and negatives rather than claiming a threshold is good because it is 0.5. Precision and recall tradeoffs depend on the score distribution and data; inspect actual results.

Small deterministic calculation:

```
tp = 18
fp = 6
fn = 2
tn = 74
precision = tp / (tp + fp)
recall = tp / (tp + fn)
accuracy = (tp + tn) / (tp + fp + fn + tn)
print(precision)
print(recall)
print(accuracy)
```

Expected lines are `0.75`, `0.9` and `0.92`. Check denominators before interpreting a metric. If no case is predicted positive, precision needs an explicit undefined/zero convention; silently dividing by zero or hiding the case is misleading.

## Sampling and uncertainty
A sample estimate varies across samples. A rough standard error for a sample proportion p under simple independent sampling is sqrt[p(1-p)/n]. With p=.6 and n=100, it is about .049. A rough normal 95% interval is .6 ± 1.96×.049, approximately [.504,.696]. This approximation has assumptions and can be poor near boundaries or with small, dependent or biased samples. More data do not automatically remove selection bias.

For model comparisons, use the same relevant evaluation cases and inspect uncertainty in the difference. A one-point score change on a tiny test set may be noise. Grouped observations, repeated customers and time series need split designs that respect dependence. Bootstrap or cross-validation can help estimate variability when used appropriately, but neither repairs a fundamentally unrepresentative dataset.

## Experimental thinking
An observational improvement after adopting an AI tool may reflect easier tasks, more experienced users or changed demand. A controlled experiment defines the unit of assignment, comparison, outcome, time window and stopping rule. Random assignment helps reduce confounding, but practical implementation and measurement still matter.

Synthetic experiment: randomly assign similar editing tasks to a manual workflow or a human-reviewed AI workflow. Measure time to an acceptable result and factual defects. Define acceptability before seeing results. Include review time. If the AI group produces faster but more error-prone work, report both outcomes. Do not select only successful examples after the fact.

## Evaluation for generative answers
Use a rubric and source checks rather than exact string match alone. Assess factual support, task completion, instruction adherence and critical action boundaries. Record whether review is human, model-assisted or self-attested. A model grading its own answer can share the same blind spots. Held-out scenarios and independently inspected sources provide stronger checks than repeated self-confidence questions.

## Common mistakes
Reversing conditional probabilities, ignoring class prevalence, reporting only a favourable metric, repeatedly tuning on the test set, treating correlation as causation, and showing confidence intervals without describing sampling assumptions.

## Your turn
Recalculate all four confusion-matrix metrics and explain which matters for a fictional review queue with costly missed positives and limited staff. For 30 generated summaries, propose a sampling/review plan, a factuality rubric and a comparison with a manual baseline. Explain what conclusion would remain uncertain. Save your calculations and experiment design in Notes; no external model evaluation run is required for the written module.

## References
Shared Statistics lessons, StatQuest's official index, scikit-learn evaluation documentation and the research register support further study. All numerical cases and the experiment design above are original synthetic MBANI teaching examples.

## Source register and next practice

- Josh Starmer / StatQuest: https://statquest.org/video_index.html
- scikit-learn project: https://scikit-learn.org/stable/getting_started.html

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

'## Work from observations to an uncertainty claim
The offline kit includes statistics_lab.py. Control values [1,2,3] have mean 2 and sample variance 1; treatment [2,4,6] has mean 4 and sample variance 4. The mean difference is 2 and estimated standard error sqrt(1/3+4/3), about 1.291. With only three observations per group, do not turn a familiar 1.96 multiplier into a trustworthy small-sample confidence claim without checking its assumptions.

For this explicitly hypothetical random-assignment model, the script enumerates all twenty index assignments of three observations to each group. Six produce an absolute mean difference at least 2, so the two-sided randomisation p-value is .30. Equal values still represent distinct observation identities. A visible difference is not automatically strong evidence against the assignment model, and a p-value is not the probability a hypothesis is true.

Independent: change the treatment values to [3,5,7], calculate the new means and enumerate assignments before checking the script. Name the estimand, assignment process, missingness and independence assumptions. If groups were selected observationally, explain what prevents a causal conclusion. Retain the effect estimate and limitations rather than reporting only a threshold label. The kit runs externally; manual tables are sufficient for this small calculation.
