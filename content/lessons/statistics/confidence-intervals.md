# Confidence intervals for an estimate

An estimate from a sample is not the exact population value. A confidence interval gives a plausible range of population values produced by a stated method and sample, under its assumptions. It is a tool for expressing sampling uncertainty; it does not correct biased collection, missing data, confounding, or an unclear question.

## The parts of an approximate interval

For a simple classroom calculation, start with an estimate and its standard error. When the estimate's sampling distribution is approximately normal and the standard error is appropriate for the sampling design, an approximate 95% interval is `estimate ± 1.96 × standard error`. For an estimate of 72 with standard error 4, the margin is `1.96 × 4 = 7.84`, so the interval is 64.16 to 79.84. In real work, choose a method that fits the measure, design, and sample size instead of applying this shortcut blindly.

## How to calculate and communicate it

1. Define the population, outcome, unit, and time period.
2. Calculate the estimate and confirm how the sample was collected.
3. Obtain an appropriate standard error or interval method for that design.
4. Calculate lower and upper bounds, keeping enough precision while working.
5. Report the estimate and interval together, plus sample size and data limitations.
6. Translate carefully: across repeated samples under the method's assumptions, about 95% of the intervals would contain the fixed population parameter. For this already-calculated interval and fixed parameter, 95% describes the method's repeated-sampling coverage, not a probability assigned to the parameter.

## Common mistakes

- Reporting only the interval and hiding the estimate, sample size, or collection method.
- Calling a wide interval “no effect” rather than saying the estimate is imprecise.
- Reading an interval as a guarantee for every future observation.
- Using an interval to make a causal claim from observational data.

## Check yourself

If an interval for a conversion-rate difference includes zero, what should you say about the evidence from this sample? Write a careful answer without calling the channels identical.

## Your turn

Use the approximate formula in the exercise. Then write a short result sentence that names the estimate, interval, synthetic-data boundary, and one collection limitation you would check in a real study.

'## Work from observations to an uncertainty claim
The offline kit includes statistics_lab.py. Control values [1,2,3] have mean 2 and sample variance 1; treatment [2,4,6] has mean 4 and sample variance 4. The mean difference is 2 and estimated standard error sqrt(1/3+4/3), about 1.291. With only three observations per group, do not turn a familiar 1.96 multiplier into a trustworthy small-sample confidence claim without checking its assumptions.

For this explicitly hypothetical random-assignment model, the script enumerates all twenty index assignments of three observations to each group. Six produce an absolute mean difference at least 2, so the two-sided randomisation p-value is .30. Equal values still represent distinct observation identities. A visible difference is not automatically strong evidence against the assignment model, and a p-value is not the probability a hypothesis is true.

Independent: change the treatment values to [3,5,7], calculate the new means and enumerate assignments before checking the script. Name the estimand, assignment process, missingness and independence assumptions. If groups were selected observationally, explain what prevents a causal conclusion. Retain the effect estimate and limitations rather than reporting only a threshold label. The kit runs externally; manual tables are sufficient for this small calculation.
