# Spreadsheets: pivots, lookups and reconciliation
## Summaries and lookups solve different problems
A pivot groups records and calculates measures. A lookup adds a value from a related table. Neither operation is trustworthy merely because it returns a number. Check the row grain, matching keys and aggregation before accepting the output.

## External pivot workflow
Select the whole supplied sales table, including its headers. Insert a pivot table on Summary. Put region in Rows and revenue in Values, explicitly choosing SUM. You should see East 500, North 225 and South 272; the grand total is 997. Add units as a separate SUM measure: East 3, North 4 and South 7, totaling 14. If revenue becomes COUNT, the import likely treated numeric values as text or the aggregation was selected incorrectly.

A pivot cache or source range may need refreshing after rows are added. Prefer a recognised table or explicit complete range, refresh it, and compare the new source row count and total with Checks. Filtering a pivot can change the denominator of a percentage; label the active filters in your report.

## Worked lookup example
Create a small product-owner table: Notebook -> Asha, Pen Set -> Joel, Water Bottle -> Asha, Desk Lamp -> Nandi. With product in E2, an Excel-style exact-match formula is =XLOOKUP(E2,Owners!A2:A5,Owners!B2:B5,"unmatched",0). A common fallback is =IFERROR(VLOOKUP(E2,Owners!A2:B5,2,FALSE),"unmatched"). Check which functions your spreadsheet version supports. Inspect unmatched rows explicitly; IFERROR can also mask faults unrelated to missing keys.

If Notebook occurs twice in the owner table with different owners, returning the first match silently hides a data conflict. Check uniqueness in the lookup table before joining. In a database or pandas merge, the same duplicate key can multiply rows and inflate revenue. Reconcile rows and totals after every lookup or merge.

## Common mistakes
An approximate-match lookup may return a plausible but wrong owner. Use exact matching for identifiers. Do not assume blanks and unmatched records mean the same thing. Do not calculate overall revenue per unit by taking the unweighted mean of regional ratios: use total revenue divided by total units.

## Your turn
A source contains ten orders. A merge with an owner table returns twelve rows and a larger revenue total. Write a diagnosis and the check you would run on owner keys. Then sketch a pivot showing revenue and units by region, with a visible filter label and source timestamp. Check yourself: a sound answer pauses interpretation until the duplicated keys and grain are reconciled.
