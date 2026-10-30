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
