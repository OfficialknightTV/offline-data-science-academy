# Samples, variation, and careful claims

A dataset is often only a sample: a subset used to learn about a larger population. Statistics helps you describe what was observed without pretending uncertainty disappeared.

## Population, sample, and variation

The population is the full group you care about. A sample is the observations available to you. Variation is how much observations differ. Two regions can share the same average while having very different order values.

## A defensible workflow

1. Define the population and time period.
2. Inspect the number of observations and missing values.
3. Describe the observed pattern and spread.
4. State what the sample cannot establish, especially causation.

For example: “In these six synthetic orders, East has the highest recorded revenue.” This is an observation. “East will always outperform every region” is an unsupported conclusion.

## Common mistakes

- Calling a convenient sample representative without checking how it was collected.
- Confusing correlation with causation.
- Hiding variation behind one average.

## Check yourself

Write one sentence that distinguishes the six-row starter-sales dataset from all possible future company orders.

## Work from raw values to spread
For [2,4,6,8], the mean is 5. Deviations are [−3,−1,1,3]; squared deviations sum to 20. Sample variance is 20/(4−1)=6.6667 and sample standard deviation s=2.5820. Dividing by n−1 gives the usual sample-variance estimator; it is not the formula for treating the four observations as the whole population.

Estimated standard error of the mean is s/sqrt(n)=2.5820/2=1.2910 under the usual independent, identically distributed sampling assumptions. SD describes individual spread. SE describes uncertainty in the estimated mean under a sampling model. Increasing n can reduce SE under these assumptions, but does not remove selection bias.

Do not automatically use a 1.96 multiplier with four observations. A small-sample mean interval may need a t distribution and approximate normality, or another method justified by the design. The estimate±1.96×SE task uses a supplied SE as an approximation, not a universal recipe.

## Design a comparison before observing outcomes
A fictional shop tests two reminders. Randomise eligible customers once, record the unit of randomisation, and choose the conversion window and exclusions before looking. Retain a comparison group. Repeated visits by one customer may not be independent: analyse at the agreed unit or account for dependence.

For simplified independent groups, A has 12/100 conversions and B has 9/100. Rates are 0.12 and 0.09; the observed difference is 0.03 or 3 percentage points. The unpooled estimated SE is sqrt(0.12×0.88/100+0.09×0.91/100)=0.0433. A rough normal interval is 0.03±1.96×0.0433, about [−0.0549,0.1149]. It spans harmful and helpful differences. Sparse outcomes and design can require better interval methods; this illustration does not establish a useful effect.

## Independent spread calculation
For [3,5,7,9], calculate mean, squared-deviation sum, sample SD and estimated SE. Answers: mean=6, sum=20, SD≈2.5820, SE≈1.2910. Adding one to each observation changes the mean but not spread. Explain why using deviations, then state why doubling a biased sample cannot ensure representative evidence.

## References
NIST statistical handbook: https://www.itl.nist.gov/div898/handbook/eda/section3/eda35.htm
