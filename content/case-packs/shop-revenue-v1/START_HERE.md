# Start the investigation

## Decision and evidence contract

Question: did net sales activity in the supplied export rise from March to April, and which unresolved records could change that interpretation? Use event dates, not download dates. Define one business row as one transaction line; an order can contain multiple lines. Net sales activity is accepted sale amounts minus accepted return credits in the reporting window. This is not profit or audited accounting revenue.

Write source filenames/checksums, row grain, date window, currency, rules and comparison denominator in templates/analysis-plan.md. Do not decide what the answer must be before inspecting inputs.

## Worked → guided → independent → difficult

1. Inspect worked raw files, the dictionary and policy. Import every raw column as Text. Validate original forms before converting supported quantity/money values in Working. Check each source row has a traceable export_row_id. Keep mixed date_text as text until its metadata is reviewed; your tool's locale is not evidence.
2. On a working sheet, normalize IDs and group transaction_line_id before removing rows. Compare all business fields: repeated identical payloads and conflicting payloads require different decisions. Preserve source identities in your log.
3. Inspect the product lookup before joining. Equal business duplicate records can collapse; conflicting keys cannot be resolved by taking the first match. Build a reviewed unique lookup. Use exact matching and explicit NOT FOUND/UNRESOLVED states rather than replacing errors with zero.
4. Parse dates from supplied hints or genuinely unambiguous text. Quarantine unresolved ambiguity. Use integer cents. Explicit valid transaction prices take priority; otherwise use the coherent lookup. Recover a missing amount only when a declared rule supplies the evidence. A recorded amount must reconcile with quantity times effective price.
5. Validate returns against the original valid sale, product, currency, date, price and cumulative units. Raw return amounts are positive absolute credits; apply the minus sign once. A valid return may relate to a sale outside the reporting month. If total otherwise-eligible returns exceed sold units, quarantine the entire return group rather than arbitrarily keeping the first export row.
6. Give every physical row exactly one disposition: include, duplicate, quarantine or exclude. Exclude only an otherwise valid event outside the date window. Unresolved blanks are not zero activity.
7. Calculate monthly gross accepted sales, positive refunds, net activity and accepted line counts. Reconcile source rows to all four actions, gross minus refunds to net cents, and accepted events to source identities. Calculate April minus March; March net is the percentage-change denominator.
8. Write a brief with a finding, traceable evidence, a proportionate recommendation, limitations and missing evidence. Preserve visible formulas/query/code and reconciliation outputs so someone can inspect the method, not just the final number.

Repeat guided without copying reference outputs. Start independent in a new working folder: changed prices/records require a transferable method, not a copied total or fixed row range. Use difficult to diagnose failed joins, contradictory keys, invalid records and over-returns. After a failed run, label partial outputs incomplete, preserve them, then rerun from the bundled raw files in a new working folder. Internet and external AI are not required.

## Deliverables and completion limits

Produce a plan, source-preservation record, all-row decision log, inspectable workbook/query/notebook, monthly reconciliation and decision brief. Ask a reviewer to inspect decisions and method. Presence, keywords and bounded number checks establish only their stated properties; none alone certifies spreadsheet, SQL or analytical competence. Existing Academy achievements and certificate rules are not reset by this optional practice pack.

## Later recall

After a day, explain without your workbook why export_row_id is not the business deduplication key and why a refund receives only one minus sign. After a week, repair a first-match lookup and a wrong-row-grain KPI, then rerun independent from preserved input. Record what changed and why in Notes.
