# BI tools: import, model, build and inspect externally
## Choose an external tool deliberately
Power BI Desktop is one possible Windows report-authoring tool. A spreadsheet or a written dashboard specification can support the same classroom analysis. The Academy does not install Power BI, start a service or require a paid account. Sharing features, licences and interfaces can change; check the linked official documentation before choosing a distribution method.

## External Power BI walkthrough
1. If you choose to use Desktop, obtain it through Microsoft's official download or Store instructions and review its current system requirements.
2. In a separate practice report, use Get Data > Text/CSV to select a copy of starter_sales.csv. Inspect the preview and headers before loading.
3. In the transformation view, inspect data types, column names, missing values and any steps that change rows. Retain order_id as an identifier, not a quantity to sum.
4. With this single table, create measures corresponding to the written specification: total revenue, total units and their ratio. In DAX, an illustrative measure is Total Revenue = SUM(Sales[revenue]); Revenue per Unit = DIVIDE([Total Revenue], [Total Units]). Replace Sales with your actual table name.
5. Add KPI cards, a regional bar chart, a detail table and a region filter. Test the unfiltered totals 997 and 14, then North 225 and 4. Verify reset behaviour.
6. Save the report in your analysis project and export a small screenshot or specification for review. Keep the bulky report file outside the Academy's synced workspace.

## If multiple tables are involved
Check keys and relationship direction before using a visual. A many-to-many relationship or duplicate lookup can change totals. Verify the relationship against a hand-worked example. Do not use a relationship setting merely to remove a warning. A measure must be evaluated in the intended filter context; a calculated column is evaluated differently from an aggregate measure.

## Review and sharing
Inspect the result with a user question in mind: what does the view show, what decision can it support, and what remains unknown? Treat publishing as a separate deliberate action. Public sharing can expose the underlying data; do not follow a tutorial's public-publish step with private customer data. The classroom task can be completed with synthetic data and a local export.

## Your turn
Create a test plan with four states: no filter, North selected, a reset, and an empty result. State the expected cards and the explanation for no data. If you do not have a BI tool, submit the specification and expected values instead. Check yourself: the test proves defined report behaviour, not business effectiveness or production reliability.

## Sources
Microsoft Desktop getting started: https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-getting-started

## Complete all three measures
Name the imported six-row starter-sales table Sales. Create each measure separately:
```text
Total Revenue = SUM(Sales[revenue])
Total Units = SUM(Sales[units])
Revenue per Unit = DIVIDE([Total Revenue], [Total Units])
```
DIVIDE leaves a zero-denominator ratio blank by default. Check that revenue and units are numeric and region is text. These measures respond to the selected report filter context.

Use a horizontal regional revenue bar chart, a table with all three measures, and a region selector. Unfiltered revenue=997, units=14, ratio≈71.2143. North=225/4=56.25; South=272/7≈38.8571; East=500/3≈166.6667. Averaging the regional ratios does not give the overall unit-weighted ratio.

## Free spreadsheet route
No BI account is needed. In a compatible spreadsheet, import headers to row 1 and six records to rows 2–7. Units is F, revenue G, region C. Preserve the original on a Source sheet.

On a summary sheet put North, South, East in A2:A4. In B2 use =SUMIF(Source.$C$2:$C$7;A2;Source.$G$2:$G$7); C2 uses the same pattern with Source.$F$2:$F$7 as sum range. Some tools use commas or Source!$C$2:$C$7 notation. Fill down and use =IF(C2=0;"";B2/C2) for ratio. Verify B=[225,272,500] and C=[4,7,3] against the source.

Make a bar chart from the summary; label recorded revenue and include a value table. A written dashboard specification with these calculations is an equally valid core-course route. No purchase or public publishing is required.

## Inspect the decision view
Title the view “Recorded revenue, 3–7 January 2026, synthetic fixture.” It reports revenue, not profit: costs are absent. Test all regions, North, reset, and a selection with no observations. The last should say “No recorded rows for this selection”, with an undefined ratio. Keep a readable table so colour is not the only encoding.

A supported brief says East has the largest recorded revenue in this fixture. It cannot conclude that East is most profitable or needs all stock. Costs, demand, coverage and longer history remain unknown. Save the specification/export, metric definitions and four-state check record with external tool/version details.

## Technical references
Microsoft measures: https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-measures
Microsoft DAX basics: https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-quickstart-learn-dax-basics
Reviewed 1 November 2026. Fixture arithmetic and teaching are original MBANI material; interface locations can change.
