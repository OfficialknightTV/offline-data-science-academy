# Transparent baseline forecasts

A baseline gives a forecast method something simple to beat. A last-value baseline predicts the next value from the most recent observed value. A seasonal-naive baseline reuses the value from the same season in the previous cycle when enough history exists. The baseline must use only information available before each forecast.

## Forecast workflow: evaluate in time order

1. Define the target, horizon, region, and error measure.
2. For each evaluation point, fit the baseline using earlier rows only.
3. Produce the forecast and calculate the error.
4. Aggregate errors across the evaluation window and retain the individual rows.
5. Compare any more complex method with the same horizon and rows.

Mean absolute error is the average absolute difference between actual and forecast. It is in the target's units, which helps communication, but it penalises errors in direct proportion to their absolute size. State the choice and its limits.

## Troubleshooting and boundaries

If a forecast looks unusually accurate, inspect the cutoff and feature timestamps for leakage. Four months of synthetic observations cannot establish a stable seasonal pattern or production readiness.

## Check yourself

Explain why a random train/test split is a poor default for a future forecast. Name the information that could cross the boundary.

## Your turn

Complete the baseline exercise, report the error in target units, and write one limitation before recommending a next model.


## Compare linear and squared error penalties

An absolute error of 10 contributes 10 to the MAE numerator; an error of 1 contributes 1. The larger error therefore costs ten times as much. Squared errors contribute 100 and 1 respectively, so squared error gives the larger error one hundred times the penalty. MAE is linear in absolute error; it does not ignore large mistakes. Choose the metric before seeing which model wins, and connect that choice to the decision's error costs.

## Calculate a chronological baseline
Use the kit's model-observations.csv, ordered M1–M12. At M9 the latest observed elapsed time is M8's 17. A rolling one-step baseline predicts M9–M12 as [17,19,20,22], assuming each actual arrives before the next prediction. Against [19,20,22,25], absolute errors [2,1,2,3] give MAE 2 hours.

If all four predictions are issued before M9's outcome arrives, the fixed-origin forecast stays [17,17,17,17]. Errors [2,3,5,8] average 4.5. Updating with unavailable actuals leaks information. Write issue time, horizon, update policy and label availability beside every score.

Independent: produce the prediction/error table before executing model_lab.py. For a delayed-label case, M9's actual arrives after M10's prediction: identify the latest available value then and revise that forecast. Explain why shuffling rows or reporting a low average alone cannot justify an operational forecast.
