# Analysis: load and profile a local CSV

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
