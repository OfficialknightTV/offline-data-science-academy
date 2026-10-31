# Spreadsheets: preserve raw data and clean a working table
## A spreadsheet is a small data system
Use separate Raw, Working, Checks and Summary sheets. Raw preserves the source; Working contains documented changes; Checks reconciles row counts and totals; Summary answers the decision question. A formatted cell can still contain the wrong underlying type. A currency format does not convert arbitrary text into a trustworthy number.

## External setup workflow
Open Excel or LibreOffice Calc on your PC, or an existing spreadsheet service you already use. The Academy does not install or launch it. Import the supplied starter_sales.csv using its Text/CSV import option. Choose comma as the separator. Inspect the preview before accepting. Keep order_id as text if an identifier may contain leading zeros, use a date type for order_date, and check that units and revenue are numeric. CSV files do not store formulas, multiple sheets or formatting; save the working workbook separately and retain the original CSV.

## Worked cleaning example
Suppose a new source has three region labels: "North", " north " and "NORTH". A new helper column can use =UPPER(TRIM(C2)) to produce NORTH. Preserve the old column until the mapping is checked. Standardising spaces and case is different from deciding that two different customers are the same person.

If a row repeats, inspect the business key and source context before deleting it. Two order lines may legitimately have the same product and amount. In the supplied file order_id is unique, but that fact alone is not a universal rule for every order export. Record the duplicate policy rather than clicking Remove Duplicates without a definition.

## Checks before and after cleaning
The unchanged supplied file should have six data rows, fourteen units and 997 total revenue. Record those values in Checks. If cleaning removes a row, record its reason and reconcile the change. A missing revenue is unknown until its meaning is established; filling it with zero can understate totals. Maintain a small decision log with field, issue, rule, affected rows and limitation.

## Common mistakes and troubleshooting
Sorting only one column separates values from their records. Select the entire table when sorting. A number stored as text may be ignored by SUM; inspect import types instead of trusting the appearance. Date interpretation can vary by locale: use the supplied ISO dates, and verify year, month and day. Do not overwrite Raw to make an inconvenient check pass.

## Your turn
Write an import checklist for an export containing order IDs 0012 and 0013, region values with spaces and one blank revenue. Explain how you will retain the IDs and treat the blank. Check yourself by predicting which checks should remain unchanged when you only standardise region labels. A full cleaning task is performed in the external spreadsheet; the in-app checks are small knowledge tasks.
