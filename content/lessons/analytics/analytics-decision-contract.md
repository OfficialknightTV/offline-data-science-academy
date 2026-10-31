# Analytics: define the decision before the dashboard
## Start with a decision
A shop owner asks, "Can you make a dashboard?" A dashboard is an output, not yet a question. Ask what decision it should support: which product needs a stock review, whether sales differ across regions, or whether records are sufficiently complete to report. Write the audience, decision owner, time period and intended next action before choosing a tool.

A useful analysis contract contains: the decision question; the population and period; the unit represented by one row; the metric formula; the source and exclusions; the comparison; and the evidence that would change your recommendation. Keep observed values separate from assumptions. A classroom dataset does not establish customer demand or a real business result.

## Worked example: six sales rows
Use the supplied dataset at content/datasets/sales/starter_sales.csv. Each row is one recorded order line with order_id, order_date, region, category, product, units and revenue. Do not assume one row equals one customer: there is no customer_id. The six revenues are 105, 97, 120, 260, 175 and 240, giving a total of 997. Units total 14. Revenue per unit is 997 / 14 = 71.2143; revenue per row is 997 / 6 = 166.1667. These answer different questions.

North contributes 225, South 272 and East 500 in this six-row example. East's total does not prove better sales performance: the file has no regional customer counts, opportunity measures, costs or comparable exposure. Write "East has the largest recorded revenue in this supplied sample" and propose checking coverage before changing stock.

## Workflow
1. Preserve the original CSV and inspect its README and columns.
2. State the row grain and identify what the file cannot describe.
3. Define the numerator, denominator, currency and period for each KPI.
4. Calculate a small result manually before using a spreadsheet or Python.
5. Write a bounded finding and the missing evidence needed for an action.

## Common mistakes
Summing identifiers does not create a business metric. Averaging regional averages without their counts changes the denominator. Calling revenue profit invents costs that are absent from the data. Treating a six-row synthetic file as representative of a market overstates the evidence.

## Your turn
A manager asks which region to expand. Draft a five-line analysis contract using this file. Name at least two additional inputs you would request. Check yourself: a strong answer states a decision, identifies the row grain, defines a metric, and explains why expansion cannot be justified from this sample alone.

## References and external practice
Use the existing Data Analysis and SQL lessons for the calculations. Open the CSV in your preferred spreadsheet externally if you want to repeat them; the Academy installs nothing. The video gives supporting context; your written contract and calculation checks are the evidence.
