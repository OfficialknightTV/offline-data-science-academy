# Analysis: load and profile a local CSV

## Start without Python
In the Analytics sequence, Python setup comes in Module 6. Complete the following profiling and cleaning reasoning in a spreadsheet, a calculator or written Notes first; the Python snippets below are a later external implementation route. No code installation or execution is required to complete this lesson's factual practice.

Use the six-row starter-sales table. Each row records a supplied order/product entry. There are six data rows and seven fields. Units [3,2,1,1,5,2] sum to 14; recorded revenue [105,97,120,260,175,240] sums to 997. The supplied fixture has no blank amount cells and six distinct order IDs. Those facts describe this fixture, not every export.

A profile records row count, key uniqueness, field types, missingness, period and units. A cleaning log states what changed, why and which rows were affected. Preserve raw input. If one amount is empty, keep it unknown until the policy explains how to handle it; do not silently make it zero. For grouped metrics, reconcile regional totals 225+272+500=997 and units 4+7+3=14. A written observation names the metric and period, then states that revenue is not profit.

When returning after Module 6, reproduce the same counts with the external Python workflow and compare its outputs with the hand-worked figures. If they differ, investigate the input file, type conversion and grouping before trusting the code.

Before calculating a KPI, establish what one row means and what the file can support. The Academy's `starter-sales` dataset is local synthetic learning data. It is useful for practice, not evidence about a real business.

## What a profile answers

A first profile records the file location, column names, row count, row grain, and values that need closer checking. For this dataset, one row represents one supplied sale record. Do not silently convert a count of rows into a count of customers, orders, or days.

## How to inspect the local file

1. Open **Resources** and create the starter sales notebook copy once.
2. Open that learner copy in Jupyter, or open the CSV from the local dataset resources.
3. Confirm the filename, columns, and row count before calculating anything.
4. Write a small profile note: file, date checked, row grain, fields, and a question to investigate.

The standard-library `csv.DictReader` reads named CSV columns without installing packages. The Academy safe runner deliberately does not allow file access, so this example shows the shape of a profile using supplied records instead.

```python
rows = [
    {'region': 'North', 'revenue': 120},
    {'region': 'South', 'revenue': 80},
    {'region': 'North', 'revenue': 100},
]
total_revenue = 0
for row in rows:
    total_revenue = total_revenue + row['revenue']
print(len(rows))
print(total_revenue)
```

This prints `3` then `300`: three supplied sale records and their supplied revenue total. It does not establish data completeness, source rights, or a real-world revenue result.

## Common mistakes

- Treating a CSV filename as proof that the data is current or complete.
- Assuming one row equals one customer without checking its grain.
- Converting values without recording the rule or checking invalid values.
- Publishing the synthetic exercise result as a business finding.

## Your turn

Open `starter-sales`, write its row grain and column names in a note, and name one field whose type or missingness you would check before using it in a metric. Then explain why the supplied row count alone does not prove dataset quality.

## From a downloaded file to a reproducible profile
Download the offline practice kit from More → Resources and extract it. START_HERE.md gives manual and external Python routes. The April file analytics-worked.csv differs from the older six-row starter_sales.csv; keep their expected results separate.

A CSV reader initially supplies text: 100.00 needs deliberate money conversion, and 04/05/2026 needs a source convention before becoming a date. The worked procedure records the source hash and checks fields and identities before grouping. Predict eight raw rows before running analytics_lab.py --case worked --run first. Inspect the saved profile and cleaned file, rather than trusting the last printed number.

If the script cannot be found, confirm that the ZIP is extracted and PowerShell is in MBANI-core-v1. A full quoted script path also works because the script locates its own data. Use a new --run name after reopening so a second attempt cannot replace your first evidence. File access belongs in the external terminal, not the Academy code box.

Independent: profile the changed file before reading answers. Record source, period, grain, types, raw count and uncertain fields. Compare your profile with the policy and then with the executable workflow. A correct count does not establish completeness or useful labels.

Primary reference: https://docs.python.org/3/library/csv.html
