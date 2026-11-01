# Feature contracts: define what the model receives

A feature contract describes the meaning and permitted form of each model input. It connects a business definition to the values your code accepts. A numeric value can be valid Python and still be wrong for a model: 2500 cents is not 2500 currency units, and a measurement taken after the prediction is unavailable at prediction time.

## Build the contract before preparing data

For a classroom order model, define `days_since_order` as a whole number of calendar days between order creation and the prediction cutoff. Use zero for an order created today. Permit values from 0 through 365 for this exercise, and reject missing values. The upper limit is a classroom assumption, not a universal business rule. A real contract requires agreement about time zones, cancellations, and orders outside the chosen population.

Record the feature name, type, unit, allowed range, missing-value policy, source field, calculation, and availability cutoff. Also record a contract version. A later change to any meaning needs a new version and evaluation, even if the column name stays the same.

## Worked validation

Run this in the Academy Python practice environment. It checks the classroom range and missing-value policy for values already known to be integers or None. It does not validate arbitrary input types.

```python
values = [0, 12, None, -1, 366]
accepted = 0
rejected = 0
for value in values:
    if value == None:
        rejected = rejected + 1
    elif value < 0 or value > 365:
        rejected = rejected + 1
    else:
        accepted = accepted + 1
print(accepted)
print(rejected)
```

The output is 2 followed by 3. Keep rejected rows available for investigation in a real data pipeline; silently deleting them can change the population being evaluated. Report rejection counts with the input count and reason categories.

## Workflow: investigate a contract failure

1. Identify the failed feature and contract version.
2. Inspect a small permitted sample without exposing private data.
3. Check units, source definitions, missingness, and the prediction cutoff before changing a rule.
4. Decide whether the source is wrong, the row is outside the target population, or the contract needs revision.
5. Rerun preparation and evaluation after an approved meaning change, and keep the old experiment record.

If every value suddenly becomes about 100 times larger, investigate a unit change before widening the accepted range. If a useful feature is only populated after delivery, remove it from a pre-delivery prediction workflow even when its numerical values pass validation.

## Your turn

Write a contract for `order_amount` in your local notes. State the currency, whether tax and refunds are included, the prediction cutoff, and your missing-value policy. Do not invent a maximum as though it were a business fact; label any practice limit as an assumption.

Then validate integer values [0, 365, 366, None, -4, 25] using the classroom day contract. Predict accepted and rejected counts first: both should be 3. Finally explain why this result does not establish that the measurements were available at prediction time. Numerical checks cannot prove source provenance or timing.

## Inspect a contract in a complete run
The kit's model_lab.py accepts distance in kilometres available before delivery and elapsed-hours labels observed afterward. It rejects duplicate identities, malformed chronology, empty/overlapping splits and values outside the classroom range. Source identity and feature meaning accompany actual predictions.

In data/release-independent/manifest.json source_unit is m but model_unit is km. Widening a range does not fix meaning. Confirm the source change, document a conversion and rerun a versioned preparation/evaluation. One metre and one kilometre can both pass a 0–100 check. Independent: create a copied input with an invalid date and another with an out-of-range distance; predict where fitting must stop. Then name a numerically valid feature unavailable at prediction time and explain why range validation cannot legitimise it.
