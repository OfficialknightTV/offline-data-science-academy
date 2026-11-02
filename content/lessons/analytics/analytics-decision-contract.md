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

## Shop outcome and preparation

By the end of this applied case, you will have a short analysis contract and a source map that another person can inspect. You need the earlier lesson's distinction between a question and a chart, basic addition, and a way to open local text/CSV files. Keep the six-row starter exercise as a hand-calculation example; this pack asks you to deal with uncertainty as well as arithmetic.

The shop is fictional. Its exports are authored MBANI classroom data, not customer records or audited accounts. Use `content/case-packs/shop-revenue-v1/` and read its README, data dictionary and policy before calculating. A local spreadsheet is useful; the supplied standard-library Python route is an alternative for the substantial work. The Academy does not install either tool.

Try this short diagnostic without opening a solution. Does one order containing two products necessarily occupy one row? Is a blank price the same as zero? Does a matching product ID prove there is only one matching price record? Can a larger recorded amount alone establish that customer demand rose? If any answer is uncertain, revisit the explanations below and the spreadsheet cleaning/formula lessons. This diagnostic recommends preparation; it awards no completion, mastery or certificate evidence.

## Shop worked explanation: three grains and one bounded question

An export row is a physical record in a file. A transaction line is one recorded sale or return event. An order may contain several transaction lines. Their identifiers answer different questions: `export_row_id` traces the file row, `transaction_line_id` identifies the event, and `order_id` groups related lines. Repeated order IDs can be legitimate. Repeated transaction-line IDs require investigation.

Suppose two export rows share a transaction-line ID and all their business fields agree under the supplied policy. They are two copies of one event, not two sales. If those business fields disagree, selecting the first row would conceal a conflict. Preserve both and quarantine that line key until the conflict can be resolved. A return is a separate event linked to its original sale; it is not an export duplicate of that sale.

Start with this question: **What signed merchandise activity is supported by eligible records in March and April 2026, and what data issues prevent a stronger comparison?** The numerator is included sale amounts minus included return amounts, in the supplied currency. It is a measure of recorded activity under this case policy, not profit, cash balance, tax reporting or market demand. There are no costs, verified customer populations or complete real-world accounts to support those claims.

For a percentage comparison, first name both monthly amounts and verify that the baseline is positive and comparable. Then use `(April - March) / March`. If the baseline is zero, report the two amounts and the absolute change instead of inventing a percentage. If it is negative, explain the signed amounts rather than casually calling the ratio business growth. Show unresolved counts alongside the result: a precise eligible subtotal is still incomplete evidence when records remain unresolved.

## Shop workflow: write the contract before importing

1. Copy the pack into a new local practice folder. Retain the version label, provenance/licence, dictionary and raw-file checksums. Keep a separate output folder for workbooks, logs and briefs.
2. Start with `raw/worked/sales_export.csv` and `raw/worked/product_prices.csv`. Identify the source-row key, event key, order key and product key from the headers.
3. Write the question, March/April event window, currency, metric formula, duplicate rule, missing-data rule and intended audience in `analysis_contract.md` or an equivalent Notes entry.
4. State what an eligible return must reference, and why its sign differs from the positive source magnitude. The full rule is in the case policy; do not apply a real accounting interpretation that the file cannot establish.
5. List the inputs needed for a stronger decision: for example, reconciled source coverage, an authoritative product-price correction, or clarified date conventions. These are requests for evidence, not values to invent.
6. Make a source map: original filename and version, source column, working transformation, output column and checks. Record where a catalogue value supplies a missing transaction price.
7. Predict two ways a naive total could be misleading before examining the worked result: duplicate export copies and returns treated as positive sales are useful starting hypotheses. Test them rather than assuming they explain every difference.
8. Save the contract before opening a chart or solution. Revisit it if a later check reveals that the measure cannot be calculated as originally defined.

A usable contract is short enough to inspect but specific enough to prevent silent changes in grain, period or exclusions. Its quality comes from those decisions, not from a word count.

## Shop flawed attempt: a persuasive chart without a definition

A flawed analyst sums every nonblank `line_amount`, labels the result “revenue”, and writes, “The shop improved, so increase stock.” The formula may calculate the sum correctly while the analysis remains wrong. Raw amounts are positive magnitudes for both sales and returns; export copies may repeat; some amounts may be unknown; and unresolved dates may move activity between months.

Repair the method before restyling the chart. Define eligible events, preserve the uncertain rows, sign validated returns once, and reconcile raw rows to their dispositions. Replace the conclusion with a statement about the inspected records and the exact missing evidence. Do not start by deleting records until the expected chart appears.

## Shop guided practice: use a larger supplied export

Move to `raw/guided/`. Draft your own contract using the same questions, then compare it with your worked contract. Identify one assumption that still holds and one that must be checked again. Count physical export rows, distinct transaction-line IDs and distinct order IDs separately. Explain why those counts can differ without implying that any one count is automatically wrong.

Your deliverable is the contract plus a source map and three predictions about possible failure modes. Do not copy a worked total into the guided file. The pack provides different records so the checks must be reproduced from their own sources.

## Shop independent and difficult practice

For `raw/independent/`, begin from the raw files and a blank working copy. Produce the contract before looking at any solution. A reviewer should be able to find your metric definition and exclusions without reading your formulas backwards.

Then inspect the difficult version. An undated convention can change which month contains an event. A transaction-line conflict can make a plausible total unsupported. Write a stop rule: which unresolved issue changes a published value, which can be disclosed alongside a bounded subtotal, and which additional evidence would permit revision? Use the supplied policy rather than a locale guess. A defensible answer may explain why the complete-business claim cannot be made; completing the investigation does not require making that claim.

## Shop staged hints before comparing an answer

### Hint 1: locate the grain

Write one sentence beginning “Each physical CSV row represents…” and another beginning “One transaction-line ID represents…”. If the sentences are identical, inspect the duplicate export copies again.

### Hint 2: separate observation from interpretation

Put “eligible recorded amount” and “customer demand” on different lines. List which file fields support each. A missing customer/exposure field is a limitation, not an invitation to invent one.

### Hint 3: predict a check

Before calculating a percentage, name the exact monthly numerator, denominator and record dispositions that must be shown. If you cannot name them, return to the contract rather than adding another chart.

### Feedback and repair

A strong contract identifies the grain, period, signed measure, exclusions and decision boundary. A contract that simply promises “analyse sales” is incomplete because another analyst could use different rows and still claim to have followed it. Revise that wording, then repeat the guided investigation from its own files. The case solution is a comparison aid after an independent attempt, not proof that you performed the work.

## Shop later recall and references

After another lesson or on a later day, close the workbook. Explain why an order key is an unsafe substitute for a transaction-line key, and why an unresolved date can change a monthly result. Write the first explanation in Notes, inspect the policy, then record any correction.

The source of the shop rules is the bundled case policy and dictionary, not a real shop. The next applied section shows how to preserve raw fields while importing. The written lesson and bundled files can be used offline; reference links need internet only when opened.

Official free-tool reference — LibreOffice Text Import:
https://help.libreoffice.org/latest/en-US/text/shared/00/00000208.html
