# Spreadsheets: formulas, references and defensible KPIs
## Formulas encode a definition
A formula should express a business definition you can explain in words. In the supplied sales table columns F and G contain units and revenue. =SUM(G2:G7) gives 997; =SUM(F2:F7) gives 14. =SUM(G2:G7)/SUM(F2:F7) gives revenue per unit. =AVERAGE(G2:G7) instead gives revenue per recorded row. Name the measure so the denominator is visible.

## Worked example: relative and fixed references
Create a separate illustrative price table with quantity in B and unit price in C. In D2 use =B2*C2 and fill down. The references change by row because each row has its own quantity and price. Put a scenario discount rate of 0.10 in H1. =D2*(1-$H$1) keeps the discount cell fixed when copied. This is a scenario calculation, not a change to the original revenue records.

If a ratio divides by zero, choose an explicit missing or not-applicable result. For quantities and totals in a summary, =IF(B2=0,"not applicable",C2/B2) documents a deliberate denominator check. Blanket IFERROR around every calculation can hide broken references, misspelled names and type errors. Investigate the error first.

## Workflow
1. Write each KPI's numerator and denominator in a small dictionary.
2. Calculate one row manually and compare it with the formula.
3. Copy the formula and inspect the first, middle and last references.
4. Use COUNTIF or a filter to check category counts; use SUMIF/SUMIFS to summarise matching records.
5. Reconcile the summary with the raw totals before making a chart.

For example =SUMIF(C2:C7,"North",G2:G7) gives 225 for the supplied file. North's share is 225 / 997, approximately 22.57%. Changing a cell to percentage formatting changes its display, not its underlying ratio. A displayed 0.23 may represent a rounded ratio; keep sufficient precision for calculations and round only for presentation.

## Common mistakes
Do not subtract a percentage written as 10 when the intended fraction is 0.10. Do not add a discount to revenue and describe the result as verified sales. Do not mix currencies or periods without stating a conversion and coverage rule. Formula names and list separators can differ by spreadsheet locale; a semicolon may replace a comma.

## Your turn
Create a tiny table with three quantities 2, 3 and 5 at a price of 20 each. Calculate row values, the grand total and the effect of a hypothetical 10% discount. Expected undiscounted total: 200; discounted scenario: 180. Explain which references move and which remain fixed. Keep the scenario on a separate sheet so it cannot be mistaken for observed revenue.

## Shop outcome and lookup model

You will attach a supported product price, derive eligible missing amounts and reconcile signed monthly measures. Start after the import/cleaning section. You need fixed ranges, basic IF logic and the difference between blank and zero. Work outside the Academy in your local spreadsheet or the pack's executable Python route.

A lookup maps a key to attributes. For this case, one usable product ID must lead to one coherent product record. Finding a value is not the same as proving that the source key is unique. The raw worked catalogue contains a repeated P002 record with equivalent price spelling and whitespace, and conflicting PX90 prices. The case policy permits the coherent duplicate to collapse, but it does not make either conflicting PX90 price authoritative.

## Shop worked setup: construct the lookup before using it

Keep Products raw unchanged. Normalize IDs in a working copy with `UPPER(TRIM(...))`, parse valid prices as exact cents, and compare product name, category, price and currency within each product-ID group. Record the retained source record for coherent duplicates. Put conflicted keys in an issue list and keep their source rows. Do not delete one conflicting row to make COUNTIF equal one.

For the worked variant, construct a sheet named Lookup with five columns: A product_id, B product_name, C category, D unit_price, E currency. The eight coherent products P001 through P008 occupy rows 2 through 9; headers occupy row 1. P002 keeps the coherent record under the policy. PX90 is unresolved and is not in this approved lookup. A missing canonical key therefore means “unresolved”; inspect the source issue list to distinguish an unknown product from a conflicted one.

The supplied worked workbook demonstrates these reviewed decision inputs and formulas. The independent template leaves decision, normalized-date and approved-lookup inputs for the learner. These are supplied teaching decisions in the worked example. The worksheet consumes those decisions; it does not judge their analytical quality. Rebuild them and record your own policy review for each changed variant.

## Shop exact lookup: count, then retrieve

Working retains source columns A:L, so H is `product_id`. Check the normalized key before retrieving a price:

```text
=COUNTIF(Lookup!$A$2:$A$9,UPPER(TRIM(H2)))
```

A result of one permits this lookup; zero requires an issue decision; more than one means the lookup has not satisfied the one-record-per-key rule. A return value does not remove that rule.

```text
=IF(COUNTIF(Lookup!$A$2:$A$9,UPPER(TRIM(H2)))=1,IF(COUNTIFS(Lookup!$A$2:$A$9,UPPER(TRIM(H2)),Lookup!$D$2:$D$9,">0")=1,VLOOKUP(UPPER(TRIM(H2)),Lookup!$A$2:$E$9,4,FALSE),"UNRESOLVED"),"UNRESOLVED")
```

The final FALSE requests an exact match. Column four of A:E is D, the price. The fixed range must cover the complete approved table when you fill down. These eight rows describe the worked version; inspect the actual last row before adapting the formula to another file.

An alternative retrieves from the price column using an exact position:

```text
=IF(COUNTIF(Lookup!$A$2:$A$9,UPPER(TRIM(H2)))=1,IF(COUNTIFS(Lookup!$A$2:$A$9,UPPER(TRIM(H2)),Lookup!$D$2:$D$9,">0")=1,INDEX(Lookup!$D$2:$D$9,MATCH(UPPER(TRIM(H2)),Lookup!$A$2:$A$9,0)),"UNRESOLVED"),"UNRESOLVED")
```

The supplied policy permits only positive unit prices. The COUNTIFS guard therefore requires both the single key and a populated positive price. A blank matched price can otherwise be returned as zero. As a failure check, clear P001's approved price: both formulas must show UNRESOLVED. Restore the supported price and explain the repair in the decision log.

MATCH's zero requests an exact position. INDEX/MATCH does not resolve duplicate keys; retain the count guard. Formula examples use English names, Excel A1 sheet references and commas. Calc supports configurable formula syntax/names/separators: use its Excel A1 syntax for these examples, or adapt sheet references to Calc notation and commas to your configured semicolons. If a formula is rejected, inspect syntax/settings before changing a business rule.

## Shop worked amounts: price origin matters

The helper formulas retrieve information; they do not replace validation of dates, quantities, currency, duplicate events, supplied amounts or return relationships. Apply the case decisions before admitting a row to the KPI. Preserve raw blanks and keep a separate origin field for derived values.

In the worked sales sheet, headers occupy row 1. These hand checks use actual supplied rows:

- W-E0001 is row 2: P001, quantity 1, blank transaction price and amount. Its coherent catalogue price is 25.99. A checked exact lookup supports 1 × 2599 = **2599 cents**. Record catalogue price and derived amount origins.
- W-E0004 is row 5: P004, quantity 2, explicit price 17.99 and amount 35.98. The catalogue's 18.99 does not overwrite this explicit transaction price. `=I5*ROUND(J5*100,0)` gives **3598 cents**; `=ROUND(K5*100,0)` gives the same value. Record the explicit transaction origin.
- W-E0017 is row 18: one returned P004 unit linked to W-S0004. Its original effective price is 17.99, not the current catalogue value 18.99. After link, date and group-quantity checks, its contribution is `=-I18*ROUND(J18*100,0)`, or **-1799 cents**. Apply the return sign once.
- W-E0019 uses absent PX99; W-E0020 uses conflicted PX90. Neither becomes a zero-priced sale. Keep the unresolved reason and exclude its unknown contribution from the eligible subtotal under policy.

Prices and amounts must first pass the supplied two-decimal input rule. Multiplying validated prices into cents and reconciling integer cents avoids comparing two independently accumulated decimal displays. A provided line amount must agree with quantity times effective price. A blank amount can be derived only when those inputs are supported; a contradictory amount is not an unexplained discount.

## Shop workflow: build a Checks and Summary sheet

1. Retain source IDs, reviewed disposition and normalized date alongside the working calculations. A failed or unresolved record must remain traceable.
2. Calculate only eligible sale/return contributions. A blank or excluded KPI contribution is not a claim that the original unknown amount was zero.
3. Reconcile raw rows with included, duplicate, quarantined and outside-window rows. Show unresolved counts separately; a SUM that ignores text cannot establish that missing records have been handled correctly.
4. Group included events by normalized event month. Display positive gross sales, positive refund magnitudes and net cents = gross minus refunds. Reconcile both months to the included signed total. Convert cents to ZAR for display only after the check.
5. Count included sale lines and distinct included sale order IDs separately. Do not divide net activity by raw export-row count and call it average order value. Returns can link to original sales outside the reporting month.
6. Show the March amount, April amount, absolute difference and, when meaningful, the explicitly defined baseline percentage. Keep the data-quality boundary beside the comparison.
7. Compare the worked result with the pack's independently checked answer key after completing your own calculations. Then repeat on guided and independent inputs; their answers are not the worked answer with a different title.

## Shop worked summary: compare like with like

The independently cross-checked worked key gives March gross/net activity of **44,209 cents (R442.09)**. April gross sales are **44,409 cents**, with **13,784 cents** of validated refund magnitudes, leaving **30,625 cents (R306.25)** net. Across the two months, 88,618 gross cents minus 13,784 refund cents equals **74,834 net cents (R748.34)**.

The month-to-month difference is 30,625 - 44,209 = **-13,584 cents (-R135.84)**. Dividing by the positive March baseline gives **-30.73%** when displayed to two decimal places. That is a decline in the supplied eligible event activity. It does not prove that demand fell: April refunds may relate to earlier sales, and unresolved rows remain outside the eligible subtotal.

The worked file contains 16 included sale lines, two included returns and eight distinct in-window sale order IDs. Calling 25 raw export rows “25 orders” would confuse the source grain with the business grouping. Reproduce these checks before the guided task. Different variants have different checked answers; do not reuse the worked totals.

## Shop flawed lookup and repair

A flawed formula searches the unsorted raw product table with VLOOKUP's final argument omitted. It can use an approximate match. Another wraps every error in `IFERROR(...,0)`, silently turning an absent or conflicted product into a free item. A third expands a join across both conflicting price records, multiplying one transaction into multiple rows.

Repair the model: preserve raw products, document coherent duplicate resolution, quarantine conflicted keys, count approved-key matches, use an exact lookup and reconcile transaction cardinality. Do not replace the error wrapper with a manually chosen price. A repaired worksheet should explain why the earlier result changed and which uncertainty remains.

## Shop guided, independent and difficult tasks

On the guided version, show the lookup result and its origin for a blank-price row, an explicit-price row, an unresolved key and a return. Hand-check one of each before filling down. Deliberately break a fixed reference in a copy and diagnose why later rows differ; then repair the range and rerun the checks.

On the independent version, build the approved lookup and signed summary yourself, retain formulas or a script, and submit the decisions that support them. The supplied template is a starting structure, not a solved model.

For the difficult version, consider a return with a missing transaction price whose catalogue fallback differs from the original sale's effective price. A valid-looking multiplication is insufficient: the supplied policy quarantines that unresolved credited price rather than inventing it. Also diagnose a lookup with a conflicting key even when the transaction carries its own price. Explain why an explicit amount does not establish an authoritative product mapping.

## Shop staged hints, feedback and later recall

### Hint 1: inspect the key, not the displayed result

Count normalized matches in the approved lookup. If the result is zero, inspect the raw/key-issue record; if it exceeds one, stop before retrieving attributes.

### Hint 2: trace the price origin

Compare the transaction price with the catalogue and original sale where relevant. Identify which source the policy permits for this event. A convenient price is not necessarily the supported price.

### Hint 3: rebuild a small contribution

Choose one included sale and one valid return. Calculate their integer-cent contributions manually, then compare formula, sign and month. Only then investigate the larger summary.

### Feedback and recall

If the lookup returns a price but your key count is not one, the method remains unsupported. If all line checks match but the grand total does not, inspect the selected range and row dispositions. If the total matches only after replacing unknowns with zero, restore the unknown state and report its effect on coverage.

In a later session, explain without the workbook why exact MATCH still needs a uniqueness check and why W-E0017 uses 17.99 rather than 18.99. Record your first answer, then inspect the worked row and policy. The Calc route is documentation-reviewed; the release record states which workbook engine was actually exercised.

Official Calc spreadsheet functions:
https://help.libreoffice.org/latest/en-US/text/scalc/01/04060109.html

Official COUNTIF reference:
https://help.libreoffice.org/latest/en-US/text/scalc/01/04060181.html

Formula syntax/settings:
https://help.libreoffice.org/latest/en-US/text/shared/optionen/01060900.html
