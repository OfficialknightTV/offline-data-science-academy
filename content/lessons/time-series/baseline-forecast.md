# Transparent baseline forecasts

A baseline gives a forecast method something simple to beat. A last-value baseline predicts the next value from the most recent observed value. A seasonal-naive baseline reuses the value from the same season in the previous cycle when enough history exists. The baseline must use only information available before each forecast.

## Forecast workflow: evaluate in time order

1. Define the target, horizon, region, and error measure.
2. For each evaluation point, fit the baseline using earlier rows only.
3. Produce the forecast and calculate the error.
4. Aggregate errors across the evaluation window and retain the individual rows.
5. Compare any more complex method with the same horizon and rows.

Mean absolute error is the average absolute difference between actual and forecast. It is in the target's units, which helps communication, but it does not make large errors more costly than small ones. State the choice and its limits.

## Troubleshooting and boundaries

If a forecast looks unusually accurate, inspect the cutoff and feature timestamps for leakage. Four months of synthetic observations cannot establish a stable seasonal pattern or production readiness.

## Check yourself

Explain why a random train/test split is a poor default for a future forecast. Name the information that could cross the boundary.

## Your turn

Complete the baseline exercise, report the error in target units, and write one limitation before recommending a next model.
