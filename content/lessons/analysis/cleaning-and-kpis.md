# Clean a question before calculating a KPI

A KPI is useful only when it is tied to a decision, defined consistently, and checked against the data that produced it.

## Start with a decision

Instead of “analyse sales,” ask “Which region should receive the next local promotion based on recorded revenue?” This tells you what to group, what period matters, and what limitation to mention.

## Check data before calculation

For the local starter-sales CSV, inspect column names, row count, duplicate order IDs, missing revenue, numeric units, and dates. Do not quietly drop a surprising value: record why a change was made.

```text
Revenue by region = sum of revenue for orders in that region
Average order value = total revenue / number of orders
```

## Evidence-bound reporting

Report the calculation, time range, and limitation together: “East has the highest recorded revenue in this six-order synthetic sample; it is not enough evidence to forecast next quarter.”

## Check yourself

Before opening a spreadsheet or notebook, write a one-sentence decision question and two data-quality checks for the starter-sales dataset.

## Practical workflow

1. State the decision and row grain.
2. Inspect missing values and duplicates before calculating the KPI.
3. Save the formula, scope, and limitation beside the result.
