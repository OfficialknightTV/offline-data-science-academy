# CSV and JSON: two useful data formats

## Simple explanation

CSV is like a simple table: each line is a row and commas separate columns. JSON is more flexible: it can represent records with nested information.

## Practical example

```csv
name,score
Amina,91
Theo,84
```

```json
{"name": "Amina", "scores": {"python": 91, "sql": 88}}
```

Use CSV for a flat table such as sales transactions. Use JSON when each record has different or nested details.

## Technical explanation

CSV does not carry rich type information: `91` starts as text until a program interprets it. JSON explicitly supports strings, numbers, booleans, arrays, objects, and null values.

## Common mistakes

- Assuming a comma inside quoted CSV text starts a new column.
- Treating JSON as a table before checking its nesting.

## Summary

The format changes how you load and inspect data. Always look at a small sample before analysis.

## A safe inspection workflow

1. Open the first few lines without editing the source file.
2. Confirm the delimiter, column names, and whether values are quoted.
3. Check yourself: choose CSV or JSON for a flat sales table and explain why.

## Worked example: inspect before calculating

Imagine the synthetic CSV below. There are two data rows and three columns. The comma inside the quoted product name belongs to one field.

```csv
product,units,price
"Tea, large",2,15
Bread,3,12
```

Tea revenue is 2 times 15 = 30. Bread revenue is 3 times 12 = 36. The total is 66 currency units. The header is not a sale. Numeric conversion must succeed before arithmetic; missing prices must be investigated rather than silently treated as zero.

## Guided practice

Identify the header, one complete row and the quoted field. Explain why splitting every line on every comma is unsafe. A CSV parser understands quotes.

## Independent challenge

Represent a fictional learner with two course scores in JSON. Choose field names, numbers and nesting yourself. Then explain why a single table might be easier for a weekly sales total. Use the format check below to test your reasoning.

## Check yourself and recap

CSV is useful for flat tables. JSON directly represents nested objects and arrays. Neither format proves that values are complete or correct: inspect structure, types and missing values first.
