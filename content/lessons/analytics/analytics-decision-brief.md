# Analytics: deliver a finding, limitation and next decision
## A brief helps someone make a bounded decision
Use a consistent structure: decision question, source and scope, method, finding, interpretation, recommendation, limitation and next check. A chart is supporting evidence, not a substitute for an explanation. Make the difference between an observation and a proposed action visible.

## Worked brief from the supplied sales file
Question: Which region has the highest recorded revenue in the supplied sample? Source: starter_sales.csv, six synthetic order lines dated 3-7 January 2026. Method: group by region and sum revenue; reconcile the grouped total to 997. Finding: East contributes 500, South 272 and North 225. Interpretation: East has the largest recorded amount in this file. Limitation: the sample has no cost, opportunity, customer-count or complete-market coverage information. Recommendation: validate a complete comparable period and costs before deciding stock allocation. Next check: request a data dictionary, coverage record, costs and regional exposure data.

This brief does not claim that an intervention will raise revenue. A before/after difference could reflect seasonality, selection, missing records or a changing customer mix. An experiment or a carefully justified observational design is needed for a causal claim. Do not add a confidence interval to a convenience sample and imply that it solves the sampling problem.

## Guided sales package
Create a small package outside the Academy containing the original source reference, cleaning log, grouped calculations, dashboard specification and brief. Reproduce the known totals 997 revenue and 14 units. Then change one question: examine Office-category revenue. The expected recorded revenue is 377. Explain the category filter and keep it distinct from regional totals.

## Independent capstone
Use a different supplied classroom dataset, such as starter_marketing_campaigns.csv, or a clearly documented synthetic dataset you create. Define its grain and metrics rather than copying the sales formulas blindly. Produce four small artifacts: cleaned data, calculations or queries, dashboard specification/export and decision brief. Keep large workbooks, models and original private records outside the synced Academy workspace. The capstone page lists accepted file types and size limits.

## Review workflow
1. Check the source, transformations and manual reconciliation.
2. Ask whether every factual claim can be traced to an output.
3. Inspect the denominator, period, units and uncertainty.
4. Record the recommendation and the evidence that would change it.
5. Submit small evidence files, then record a rubric review of that exact submission. Label a self-review honestly.

## Your turn
Rewrite "East is our best region, so double its budget" as an evidence-bound brief. Explain what is observed, what is assumed and what would need testing. Passing checks records completion of this teaching programme; it does not certify an employer's approval, guaranteed income or independently reviewed professional competence.

## Shop outcome and evidence package

You will produce an independent investigation that another person can inspect, reproduce and challenge. Start after the shop contract, cleaning and lookup sections. Keep the worked example available for later comparison, but begin the independent variant from its raw files and a blank working copy.

This is applied practice in a fictional classroom shop. It does not require a real client, sale, financial decision, subscription, API key or external AI call. The Academy's small checks and evidence upload support learning; your local spreadsheet, query or script performs the substantial work.

Your package should contain the case/version and original source reference, a contract, a working workbook or executable calculation, a cleaned eligible table, row-level decision log, count/amount checks, a short decision brief and reproduction instructions. A workbook is useful only if a reviewer can inspect its inputs and formulas. A query/notebook/script is useful only if its local inputs and execution steps are provided. Retain raw files rather than presenting a cleaned file as the original source.

## Shop worked brief: a traceable structure

Write the brief in this order:

1. **Question and scope:** name the fictional case version, event window, currency and defined measure.
2. **Method:** identify transaction-line grain, duplicate/key/date/price/return policies and the files needed to repeat the calculation.
3. **Evidence:** report reconciled included monthly amounts and row dispositions, with a source or sheet/cell/output reference for each number. State the comparison's baseline before presenting its percentage.
4. **Interpretation:** explain what those eligible records show under the policy. Do not translate a recorded difference automatically into increased demand, promotion effectiveness or profit.
5. **Uncertainty:** name unresolved records and the assumptions that would change the result. An unknown amount is not zero and is not necessarily bounded by the observed subtotal.
6. **Recommendation and next evidence:** propose the smallest justified action, such as reconciling the export or clarifying a conflicted price source, and state what evidence would permit a stronger decision.

A short worked finding could read: “Under case policy 1.0.0, the included March activity is R442.09 and April activity R306.25, a decrease of R135.84 (30.73% against March). The 25-row export reconciles to 18 included events, three duplicate copies and four quarantined records. April includes R137.84 of validated refunds. These are fictional eligible event amounts, not a conclusion about customer demand or profit. Resolve the unknown/conflicted product, date ambiguity and amount mismatch before claiming a complete comparable business result.” Trace those figures to the checked monthly summary and decision log rather than treating this paragraph as standalone evidence.

The complete worked package supplies the actual checked figures and row log. Use it after an attempt to diagnose a discrepancy, not as values to paste into the independent version. Its brief is authored teaching material, not a report of a real shop's performance.

## Shop compare three flawed or bounded submissions

An **inadequate** brief says: “Revenue doubled, so order more stock.” It has no source version, no period/grain definition, no return sign rule and no treatment of unresolved records. The failure is unsupported reasoning, not the absence of a particular keyword. Repair it by reproducing the eligible metric and narrowing the claim.

A **borderline** brief reports a plausible monthly total and mentions duplicates, but does not preserve the row decisions or show whether return quantities were checked as a group. Another person cannot distinguish a justified exclusion from a deleted row. Repair the evidence trail and reconciliation before asking the reviewer to accept the comparison.

A **stronger, bounded** brief traces the amounts to retained raw files and formulas, reconciles dispositions, distinguishes catalogue fallback from transaction/original-sale prices, discloses unresolved cases, and proposes a source correction before a business intervention. This is an example of the qualities a reviewer should inspect. It is not a claim that any particular learner has achieved them.

## Shop guided deliverable and explicit review

First submit a guided package and ask a reviewer, or your clearly labelled self-review, to inspect the exact submitted artifacts. Save a review record tied to that version of the submission. Do not imply independent review when you reviewed your own work.

Use these rubric questions. A score is an observation about this evidence, not a professional licence or guaranteed ability:

- **Reproducibility:** Can the reviewer identify the raw version, tools, steps, workbook formulas or code, and output files? Missing source or undocumented edits require revision.
- **Metric correctness:** Do grain, date window, price precedence, return signs, group quantities and integer-cent checks follow the stated policy? A matching grand total alone is insufficient.
- **Evidence and interpretation:** Can factual claims be traced to checked outputs, with assumptions and unresolved records visibly separated?
- **Recommendation boundaries:** Does the recommendation fit a fictional event snapshot and protect the stated uncertainty, without inventing demand, profit or causal evidence?
- **Communication:** Can the intended reader locate the question, finding, limitation and next check without reconstructing the whole workbook?

For each question, use the case's anchored rubric: absent/unusable evidence; material gaps needing revision; adequate evidence with minor clarification; or clear, complete evidence for the stated scope. Record what you inspected and why. Automatic file, schema, row-count or exact-value checks cover bounded properties only. They cannot establish the substantive quality of a brief by presence, length, keywords or a quiz result.

## Shop independent task: change the input, retain the method

Use `raw/independent/sales_export.csv` and its matching product lookup. Do not combine one variant's transactions with another variant's catalogue. Write a fresh contract, import/preserve the raw files, construct the approved lookup, classify all rows, reconcile counts and totals, and produce your own brief.

Include a small reproduction note: prerequisites, input paths, import/locale choices or command, expected output filenames, and one check that detects the wrong input version. Keep an issue/revision log if a calculation changes. If your result differs from the worked example, that is expected for changed data; explain the independent source and checks rather than forcing its total to match.

Before opening an independent solution, retain a dated first attempt in Notes or your output folder. After comparison, record the first failing check, its cause and your repair. Learning evidence includes this reasoning trail; copying the final number conceals it.

## Shop difficult task: diagnose, recover and rerun

The difficult variant tests skills already taught: conflicting event keys, ambiguous dates, nonunique product lookup keys, missing prices/amounts and linked returns whose quantities must be checked together. Produce a failure diagnosis before a revised result. Name which policy rule applies, identify the affected source rows, and explain why the tempting shortcut is unsupported.

A second failure is operational. Suppose a workbook or local workflow stops after producing a cleaned file but before completing its checks, and internet is unavailable. Treat that partial output as unverified. Preserve the failed attempt, reopen the bundled instructions and original inputs, check that the intended version is present, correct the identified problem and rerun the complete local process into a fresh output folder. Do not label an existing file “verified” because it survived the failure. Compare the final checks and record the repaired step. If your installed tool cannot run offline, use the documented local alternative after the prerequisite tool is available; do not pretend an unexecuted route passed.

## Shop staged hints before the solution

### Hint 1: find the first broken invariant

Check raw-row conservation, approved-key cardinality and supported line amounts before comparing a chart. The first failed invariant often narrows the investigation more than the final percentage does.

### Hint 2: inspect a small affected group

Choose the disputed transaction line, product key or original-sale/return group. Show all relevant source rows and the exact rule. Distinguish missing evidence from a known arithmetic error.

### Hint 3: write a testable repair

State what you will change in the working transformation, which evidence authorizes it and which check should then pass. Keep the original source untouched. Recalculate all dependent outputs rather than patching the summary alone.

### Feedback and repair

When an automatic check passes, state exactly what it checked. When a reviewer requests revision, attach the reason to the artifact and criterion, revise the method or explanation, and record a new review of the new submission. Do not erase an earlier failed attempt to create a false clean history. If no qualified independent reviewer is available, label your own rubric inspection accurately and preserve the remaining uncertainty.

## Shop later recall, offline use and references

After another lesson or a later session, try three prompts without opening a solution: explain why a confident brief can still be unsupported; name the count invariant that detects a lost row; and describe how to recover after a partial local run. Then inspect your first independent attempt and explain one decision you would now make more carefully.

The bundled policy, dictionary, raw files, authored task instructions and solution comparisons support offline work once the required local tools are installed. Reference links and optional videos need internet when opened, but watching is not required for this case. The original decision-brief lesson remains the model for a bounded recommendation. The release record distinguishes executed calculations from documentation-reviewed instructions and unperformed human review.

Official reference for keeping multi-sheet workbooks separate from CSV sources — LibreOffice CSV import/export documentation:
https://help.libreoffice.org/latest/en-US/text/scalc/guide/csv_formula.html
