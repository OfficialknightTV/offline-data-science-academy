# Shop case: import, classify and reconcile messy records

## Shop outcome and external setup

You will create a working copy, a row-level decision log and a count reconciliation without changing the raw files. Start after writing the shop analysis contract. You need to distinguish an identifier from a number and know the roles of Raw, Working, Checks and Summary sheets.

Use an installed local spreadsheet, or the pack's local Python route. LibreOffice Calc is a free option. Its menu/import instructions here were reviewed against official documentation; they are not a claim that this release was tested through the Calc interface. The release validation record names the tools and operations actually executed. The Academy installs nothing. Download or copy the complete case pack while connected if you intend to work offline later.

## Shop worked import: retain evidence before interpreting it

Create a new workbook. Import the worked sales CSV and product CSV as separate raw sheets. Retain the original CSV files outside the workbook as well: a protected or hidden sheet is convenient, but it does not preserve the source independently.

In Calc's Text Import dialog, inspect UTF-8 text, comma separation and double-quote delimiters. Keep **Merge delimiters off** so adjacent commas retain missing fields. Keep **Evaluate formulas off** for raw data. Set ALL columns in Raw and Products raw to Text, including quantities and money. Preserve original strings and missing fields before interpreting them. Copy to Working, validate the original forms against the policy, then convert only supported quantities and dot-decimal amounts there. Do not let import convert an invalid original quantity such as 02 or 2.0 into a valid-looking integer. Retain blanks and verify quantity, price and amount against the unchanged source text.

Expected checks are visible, not decorative: the sales header has twelve fields, product prices have six, identifiers stay intact, and `03/04/2026` remains available for interpretation using its hint. A currency display alone is not evidence of a numeric import. Save a separate `.ods` or `.xlsx` working workbook; CSV cannot preserve multiple sheets and formulas.

If all fields appear in one column, correct the separator in a fresh import. If identifiers lose characters or a date is already interpreted without its hint, discard that working import and repeat from the retained raw file. Do not repair the raw CSV to make the spreadsheet's guess look correct.

## Shop workflow: classify each source row under one policy

Add a Working sheet and a decision log. Suggested helper concepts are normalized event date, supported unit price, signed amount, price origin, amount origin, disposition and reason. You may choose your own column names; document them. Keep `export_row_id` and `transaction_line_id` so each decision can be traced back.

1. Inspect product-key groups before using prices. Collapse only the coherent duplicates allowed by the policy, documenting the retained price record. A conflicting or absent product key is unresolved; a convenient first match is not a correction.
2. Compare every repeated transaction-line key using the policy's business payload. Identical export copies retain one canonical event and mark the remaining copies as duplicates. Conflicting payloads quarantine that line key rather than choosing one version.
3. Interpret dates with supplied hints. `03/04/2026` with DMY means 3 April; the same text with MDY means 4 March. Without a hint, both interpretations are plausible, so quarantine it. A component greater than twelve can remove that particular ambiguity; equal day/month values agree. Invalid dates still require a valid-calendar check. Preserve the source text and the rule used.
4. Validate source text before converting it: quantity must be a positive integer without leading zeroes or a decimal part, so `02` and `2.0` fail this policy even if a spreadsheet could turn them into 2. Price/amount text must be positive dot-decimal digits with at most two decimal places; commas, signs, currency symbols and scientific notation are not accepted. Require an order ID, SALE or RETURN record type and ZAR currency. A SALE must not carry an original-sale reference. A missing transaction price may use an eligible unique catalogue price. An explicit transaction price takes precedence over that fallback. Record the origin. Do not infer a discount from a contradictory amount because no discount field supports it.
5. Validate return links against original valid sales: identity, product, currency, original effective unit price and date order must agree. Compare the eligible return quantity for the original line with the quantity sold. If the group exceeds that quantity, quarantine the eligible return group; retaining whichever rows you encountered first creates an arbitrary answer.
6. Apply the March/April reporting window after validation. A valid sale outside the window can support a later return without becoming an in-window sale. Mark outside-window records separately from unresolved records.
7. Give every physical source row exactly one final disposition: included, duplicate copy, quarantined or outside-window/excluded. Keep its reason even when it contributes no KPI amount.
8. Reconcile counts and inspect examples of every disposition before calculating the monthly summary. Follow the exact versioned case policy when a more detailed rule is needed.

The log is part of the method. An excluded row with no reason cannot be distinguished from an accidentally lost row.

## Shop worked reconciliation: account for rows and uncertainty

Use this invariant with the actual variant's counts:

```text
raw export rows
= included source rows
+ duplicate export copies
+ quarantined source rows
+ valid rows outside the reporting window
```

For the checked worked version, 25 raw rows reconcile to 18 included, 3 duplicate copies, 4 quarantined and 0 outside-window rows. The four quarantines are an unknown product, a conflicted lookup key, an ambiguous date and an amount mismatch. These figures were cross-checked by a separate calculation against the frozen raw files; they are not results from a real learner.

These are disjoint final dispositions. An issue report may list several problems for one row, so adding issue counts is not necessarily a row reconciliation. Reconcile final dispositions first; show the overlapping issues separately.

For included events, sales add their supported amounts and valid returns subtract them. Raw returns carry positive magnitudes; applying a negative sign twice would turn them back into positive activity. Check a sale, a return, a duplicate copy and an unresolved record by hand. The worked solution log and checked expectations show the case's results after your own attempt; they are not source data to import in place of doing the investigation.

## Shop flawed attempt: deleting duplicates and filling zero

A flawed attempt removes repeated `order_id` values and replaces missing amounts with zero. It may discard legitimate second lines in an order, retain conflicting copies of another event, and report unknown value as no activity. A lower row count is not evidence that cleaning improved the data.

Repair by returning to the raw copy. Use transaction-line payload comparisons, preserve unresolved amounts, and log each disposition. If quantity and a supported price justify a missing amount, derive it and label its origin. If they do not, retain the unknown and quarantine according to policy. Compare your row partition before and after the repair, then explain which original conclusions must be revised.

## Shop guided practice and changed independent task

On the guided variant, complete the decision log with staged help. Find one exact export duplicate, one date needing its hint, one unresolved price/key issue and one return. For each, record a source ID, decision, supporting rule and its effect on the reporting measure. Reconcile all raw rows, not just these four examples.

On the independent variant, create the working table and log from its raw files without copying the worked classifications. Save the log as CSV and the formulas or script separately. Explain any checks that changed and why. A changed total alone is not an explanation of a changed dataset.

## Shop difficult failure: apparently reasonable rows that do not combine

The difficult variant can contain individually plausible return records that collectively exceed the original sold quantity. A row-by-row test is insufficient: a group constraint must also hold. Explain why selecting only early rows would make results depend on sorting. Diagnose the group and apply the supplied rule consistently.

Also test the tempting date shortcut: set the entire date column to DMY and call the import finished. Predict which hint-marked or ambiguous records this could misclassify. Repair the working transformation from preserved source text, then recalculate both the row partition and monthly summary. Do not silently overwrite the first result; record what changed.

## Shop staged hints and useful feedback

### Hint 1: keep identity visible

Filter by a repeated transaction-line key and show every raw row in the group. Compare the relevant business fields, not just the amount or the order ID.

### Hint 2: classify before summing

For a troublesome row, write its proposed disposition and the policy reason. Ask whether the failure is resolvable from supplied evidence or whether it remains uncertain.

### Hint 3: check at group level

For a linked return, find the original valid sale and all eligible linked returns. Sum their quantities before deciding that any one row belongs in the KPI.

### Feedback and repair

If your disposition counts do not sum to the raw-row count, locate unclassified or multiply classified source IDs. If your counts reconcile but the monthly amount differs, inspect sign, date interpretation, price origin and duplicate-key treatment. A matching number obtained by deleting unexplained rows is not a reproducible method. Repair one cause, rerun the checks and record the reason for the difference.

## Shop later recall and references

After a later session, diagnose this statement without reopening the workbook: “All three returns were smaller than the original sale, so they were all valid.” Name the missing group check. Then explain why issue counts may exceed the number of quarantined rows without contradicting the row partition.

Source rules and expected classifications are in the bundled case policy, dictionary and solution log. Free-tool import behaviour was reviewed against the official references below. Links are optional online references; the supplied raw files and written workflow remain available offline.

LibreOffice Text Import:
https://help.libreoffice.org/latest/en-US/text/shared/00/00000208.html

Calc CSV import/export documentation:
https://help.libreoffice.org/latest/en-US/text/scalc/guide/csv_formula.html
