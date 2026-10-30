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

## Worked example: a small shop question

A fictional shop asks, "Which product sold most this week?" Its source is `data/raw/shop_sales.csv`. The analyst saves corrected rows to `data/processed/shop_sales_clean.csv`, calculations to `src/sales_summary.py`, and the explanation to `reports/weekly_sales.md`. These are synthetic practice records, not a claim about a real business.

Follow the path `data/raw/shop_sales.csv`: open data, then raw, then the file. The extension tells you the expected format; inspect its contents to confirm.

## Guided practice

Sketch those four locations on paper or create a new practice folder. Point to the unchanged input, the cleaning result, the code and the report. Do not move any existing personal files.

## Independent challenge

Design a folder layout for a fictional school's term results. Keep original scores separate from a corrected copy. Write two sentences explaining how another learner could reproduce your result. Then answer the practice checks below.

## Check yourself and recap

Can you trace a path without guessing and identify the untouched input? A clear name describes the contents; a directory describes its place in the project. A backup protects against loss, while a tidy layout protects against confusion.
