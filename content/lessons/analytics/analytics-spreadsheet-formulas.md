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
