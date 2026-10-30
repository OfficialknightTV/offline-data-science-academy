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
