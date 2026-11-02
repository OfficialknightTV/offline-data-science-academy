# Reference brief — independent

This is a demonstration using fictional Luma Corner Shop records, not a real business recommendation or learner submission.

Question: did accepted net sales activity increase from March to April 2026? The unit is one transaction line; sale orders are separate. Currency is ZAR. Events follow the declared source, date, duplicate, price, amount and return policy.

The 214 source rows reconcile to 158 included events, 38 duplicate exports, 16 unresolved rows and 2 otherwise valid out-of-window events. Gross accepted sales 9992.45 minus refunds 486.70 give 9505.75 net activity. March net is 4980.73; April net is 4525.02. Change is -455.71, or -9.15% using March net as denominator.

This accepted subset does not support increased April net activity. Duplicate exports, unsigned credits and unresolved records need attention before treating a draft dashboard as evidence. decision_log.csv, cleaned_sales.csv and the monthly sums make this narrower result inspectable.

Recommendation: preserve source, repair the export/join process and request evidence for the unresolved rows before generalizing. Do not choose an arbitrary product price or date to make the table look complete.

Limitations: quarantined values are unresolved, not zero. The export is a closed classroom snapshot and may lack an original needed by a return. Event activity is not profit, audited revenue, real demand or evidence that a promotion caused a result. A changed decision rule needs an explicit version and new reconciliation.

Reproduction: apply POLICY.json to raw/independent/sales_export.csv and product_prices.csv, retain all source decisions, and sum accepted signed integer cents by event month. Review formulas/code and judgments as well as totals. No substantive human or learner usability review is claimed by this reference brief.
