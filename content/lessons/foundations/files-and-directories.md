# Files, folders, and datasets

## Simple explanation

A **file** holds one thing, such as a spreadsheet or a Python program. A **folder** (also called a directory) holds files and other folders. Data scientists use a consistent folder layout so they can find the data, code, and results later.

## Why it matters

If a colleague cannot tell which file is the original data, it is easy to analyse the wrong version. A clear structure makes your work repeatable.

## Practical example

```text
sales-project/
  data/raw/sales.csv
  notebooks/exploration.ipynb
  src/clean_data.py
  reports/summary.md
```

`data/raw/sales.csv` means: start in the project folder, then open `data`, then `raw`, then the `sales.csv` file.

## Technical explanation

The separator in a path is `\\` on Windows and `/` on many other systems. Python's `pathlib` module handles this difference for you. A `.csv` extension usually identifies comma-separated values: text arranged in rows and columns.

## Common mistakes

- Editing the only copy of raw data.
- Saving a result with a vague name such as `final_final.csv`.
- Moving files without updating the code that reads them.

## Summary

Keep raw data, code, notebooks, and reports in predictable places. This small habit becomes essential as a project grows.

## Try this workflow

1. Create `data/raw`, `notebooks`, and `reports` before copying a dataset.
2. Keep the original CSV in `data/raw` and write transformed output elsewhere.
3. Check yourself: explain where a colleague should find the untouched input and the final report.
