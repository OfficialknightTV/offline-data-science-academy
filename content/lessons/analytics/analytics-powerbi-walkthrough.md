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
