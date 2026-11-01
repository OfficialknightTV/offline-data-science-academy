# pandas: inspect, clean and summarise a local dataset
## A small, repeatable workflow
Use an untouched source, a script, a cleaning log and a separate output folder. A notebook can document exploration, but another person should be able to restart it and run its cells in order. Hidden state from previously executed cells can otherwise make a result impossible to repeat.

## Worked external analysis
```python
import pandas as pd

raw = pd.read_csv("starter_sales.csv", dtype={"order_id": "string"})
sales = raw.copy()
sales["order_date"] = pd.to_datetime(sales["order_date"], errors="coerce")
sales["revenue"] = pd.to_numeric(sales["revenue"], errors="coerce")
assert len(sales) == 6
assert sales["order_id"].is_unique
assert sales[["order_date", "revenue"]].notna().all().all()
summary = sales.groupby("region", dropna=False)[["revenue", "units"]].sum()
summary["revenue_per_unit"] = summary["revenue"] / summary["units"]
print(summary)
summary.to_csv("regional_summary.csv")
```
Run this only in the external pandas environment described previously. Expected revenue totals are East 500, North 225 and South 272. Corresponding units are 3, 4 and 7. Revenue per unit is approximately 166.67, 56.25 and 38.86. The combined ratio is 997 / 14, not the unweighted average of those three regional ratios.

## Why explicit checks matter
errors="coerce" turns unparseable values into missing values; it does not fix them. The assertion catches such rows before reporting. In a larger real file, inspect bad values, record a policy and quarantine affected rows where appropriate. A blanket dropna can remove records because of an irrelevant optional column. dropna=False in groupby keeps a missing region visible rather than silently omitting that group.

## Extending the workflow deliberately
Use a Boolean filter with an explicit period before comparing totals. Save the filter definition beside the output. Check row count, key uniqueness, missingness and sums after transformations. An assertion about the supplied six-row file is a fixture check, not a general rule that every real export must have six rows.

## Common mistakes
Do not trust an output because every cell contains a number. A parsing assumption may still be wrong. Sorting a dataframe does not prove time coverage. Reading a CSV from a changed working folder can silently select a different file with the same name; retain a source path and hash in real project records. The synthetic dataset is for skill practice, not evidence of an actual shop's performance.

## Your turn
Modify the workflow on your own external copy to filter the Office category. Before running it, predict the totals: three rows, ten units, revenue 377. Explain why Office's share of revenue is 377 / 997 and why that is different from its share of units. Keep the output and your interpretation in separate files.

## Sources
pandas groupby: https://pandas.pydata.org/docs/user_guide/groupby.html

## Reproduce a file before changing the input
The offline kit supplies the exact six-row starter_sales.csv and pandas_worked.py. It locates the CSV beside its script. Executed reference environment: Python 3.12.14, pandas 3.0.1. Regional revenues/units are East 500/3, North 225/4 and South 272/7; Office has three rows, ten units and revenue 377. These version checks do not imply every package version was tested. The Academy installs no pandas.

Independent: implement the different April activity policy in your external copy, comparing with analytics_lab.py and your hand ledger. Import amounts as text and convert valid money to integer cents; preserve returns, unknowns, duplicate conflicts and exclusion reasons. Match exact accepted IDs, group totals and denominators, not merely a printed count. Keep code, source identity, issue log and interpretation together. A successful merge can still double rows; inspect before/after identities and sums.
