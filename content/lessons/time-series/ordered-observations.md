# Ordered observations and time grain

A time series has an order that carries information. Each row should have a clear time grain, such as one region per month, and the data should be checked for gaps, duplicates, late-arriving values, and changes in definition. Shuffling rows before a forecast evaluation can let future information influence a past prediction.

## A practical workflow

1. Parse the time field and state the row grain.
2. Sort by time and inspect gaps or duplicate periods.
3. Plot or tabulate trend and repeated seasonal patterns.
4. Define the forecast horizon and the information available at that moment.
5. Split earlier observations for training and later observations for evaluation.

The supplied sales-forecast data has monthly rows for North and South. It is synthetic and short, so it can teach the workflow without proving a production forecast.

## Common mistakes

Do not fill a missing month silently, mix regions into one series, or calculate a feature using values after the forecast cutoff. A moving average needs a stated window and a decision about how the first incomplete windows are handled.

## Check yourself

Write the grain of one row in the supplied dataset and name one check you would run before comparing January with April.

## Your turn

Complete the time-grain exercise, then state an order-aware train and evaluation split in Notes.

## Calculate a chronological baseline
Use the kit's model-observations.csv, ordered M1–M12. At M9 the latest observed elapsed time is M8's 17. A rolling one-step baseline predicts M9–M12 as [17,19,20,22], assuming each actual arrives before the next prediction. Against [19,20,22,25], absolute errors [2,1,2,3] give MAE 2 hours.

If all four predictions are issued before M9's outcome arrives, the fixed-origin forecast stays [17,17,17,17]. Errors [2,3,5,8] average 4.5. Updating with unavailable actuals leaks information. Write issue time, horizon, update policy and label availability beside every score.

Independent: produce the prediction/error table before executing model_lab.py. For a delayed-label case, M9's actual arrives after M10's prediction: identify the latest available value then and revise that forecast. Explain why shuffling rows or reporting a low average alone cannot justify an operational forecast.
