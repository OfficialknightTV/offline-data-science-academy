# Distributions and uncertainty

An average is a useful summary, but it is never the whole dataset. A distribution is the pattern of all observed values: where they tend to sit, how much they vary, and whether unusual values or uneven clusters are present. This lesson uses small synthetic Academy data for practice. It does not describe real learners, customers, or future results.

## What to inspect before comparing groups

Start by naming the row, population, and time window. Then inspect both groups, not just two averages. Centre can be represented by a mean or median; spread can be described by a range or an interval containing most observations. Shape asks whether values are balanced, skewed, clustered, or affected by outliers. Two groups can have the same mean while one has stable values and the other has large swings.

## A step-by-step distribution workflow

1. Write what one row represents and which rows are included.
2. Count observations and check missing or impossible values.
3. Calculate a centre and at least one measure of spread for each group.
4. Look at the individual values or a suitable plot before trusting the summary.
5. State the observed pattern with its scope: “In this synthetic sample…”
6. State what remains uncertain: the sample may not represent a wider population and does not establish a cause.

## Common mistakes

- Declaring one group “better” because its mean is higher while hiding much larger variation.
- Treating a small convenient sample as representative without knowing how it was collected.
- Calling an outlier an error before checking the source and the business meaning.
- Saying a descriptive difference proves that a campaign, support group, or policy caused it.

## Check yourself

Imagine two channels with mean conversion rates of 10%. One has values close to 10% every week; the other ranges from 1% to 19%. Write one sentence explaining why the means alone are not enough for a decision.

## Your turn

Open the supplied marketing-campaign dataset, identify what one row represents, and compare channel conversion rates only as a small synthetic classroom example. Record one uncertainty you would need to investigate before recommending budget changes.

'## Work from observations to an uncertainty claim
The offline kit includes statistics_lab.py. Control values [1,2,3] have mean 2 and sample variance 1; treatment [2,4,6] has mean 4 and sample variance 4. The mean difference is 2 and estimated standard error sqrt(1/3+4/3), about 1.291. With only three observations per group, do not turn a familiar 1.96 multiplier into a trustworthy small-sample confidence claim without checking its assumptions.

For this explicitly hypothetical random-assignment model, the script enumerates all twenty index assignments of three observations to each group. Six produce an absolute mean difference at least 2, so the two-sided randomisation p-value is .30. Equal values still represent distinct observation identities. A visible difference is not automatically strong evidence against the assignment model, and a p-value is not the probability a hypothesis is true.

Independent: change the treatment values to [3,5,7], calculate the new means and enumerate assignments before checking the script. Name the estimand, assignment process, missingness and independence assumptions. If groups were selected observationally, explain what prevents a causal conclusion. Retain the effect estimate and limitations rather than reporting only a threshold label. The kit runs externally; manual tables are sufficient for this small calculation.
