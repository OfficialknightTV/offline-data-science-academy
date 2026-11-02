# Dashboards: design for a decision and visible filters
## Begin with a question, not a chart gallery
A useful dashboard supports a defined audience and decision. For the supplied sales data, design a descriptive regional overview. Display the source period and the fact that the data is synthetic. Include a revenue KPI, a units KPI, a regional bar chart and a detailed table. The design should remain understandable when printed or read without interacting.

## Worked specification
Title: Recorded sales overview. Scope: six synthetic order lines, 3-7 January 2026. Revenue: SUM(revenue), currency labelled as the dataset's classroom amount; do not invent a real currency conversion. Units: SUM(units). Revenue per unit: SUM(revenue) / SUM(units), with an explicit zero-denominator state. Main chart: revenue by region with a zero baseline and direct labels. Detail table: region, row count, units and revenue. Footnote: no cost, customer or market-exposure data, so this view does not establish profit or regional efficiency.

Default totals should show 997 revenue, 14 units and six records. Selecting North should show 225 revenue and four units. Provide a visible label for that filter and a Reset control. Test that cards and charts agree about whether a filter applies. A hidden filter can make two true charts appear contradictory.

## External build workflow
Sketch the layout on paper or in a text document first. Build it in your spreadsheet or preferred external BI tool. Keep the imported source and metric definitions inspectable. Test totals before styling. Use colour for meaning and sufficient contrast; include text labels so colour is not the only carrier of information. Label units, axes and the period. Avoid decorative effects that distort comparisons.

## Compare and diagnose
A pie chart with many similar slices makes ranking difficult. A bar chart is clearer for three regions. A truncated bar axis exaggerates differences. A line chart needs a meaningful ordered time axis and adequate coverage; six sample rows over a few days do not justify a forecast. A dashboard refresh timestamp is different from the latest date in the source data.

## Your turn
Write a one-page dashboard specification with audience, decision, measures, source, period, chart choices, filters, reset behaviour and limitations. Include a test table with expected default and North-filtered totals. A specification is an accepted small artifact for the capstone; you do not need to run a BI application inside the Academy.
