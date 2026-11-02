# CTEs and checkable query stages

A common table expression (CTE) gives a name to an intermediate query using WITH. It exists for one statement and does not create a saved table. Breaking a calculation into stages helps you check each row's meaning.

## How to build a revenue summary
In a SQL exercise editor, join orders to products, multiply units by price, and inspect the order lines first:

```sql
SELECT o.order_id, o.customer_id, o.units * p.price AS revenue
FROM orders AS o
JOIN products AS p ON p.product_id = o.product_id
ORDER BY o.order_id;
```

Expect revenues 70.0, 48.5, 120.0, and 260.0, totaling 498.5. Prices are synthetic teaching values; real revenue may require discounts, returns, taxes, and historical prices.

## Name and reuse the stage
Wrap the calculation, then aggregate it:

```sql
WITH line_revenue AS (
  SELECT o.customer_id, o.units * p.price AS revenue
  FROM orders AS o JOIN products AS p ON p.product_id = o.product_id
)
SELECT c.customer_name, SUM(l.revenue) AS revenue
FROM line_revenue AS l
JOIN customers AS c ON c.customer_id = l.customer_id
GROUP BY c.customer_id, c.customer_name
ORDER BY c.customer_name;
```

Expect Amina 118.5, Bongani 120.0, and Chipo 260.0. The intermediate grain is an order line; the final grain is a customer. Check that the final total remains 498.5.

## Practice and troubleshooting
Complete the independent regional exercise without copying the customer query: return region and revenue in alphabetical region order. East should total 378.5 and North 120.0. Use HAVING if filtering aggregate groups. A CTE referenced in a separate statement does not exist; run the complete WITH ... SELECT together. The lab accepts one read-only statement per run.

Save both the query and your grain/total checks in Notes. A CTE improves readability; it does not guarantee faster execution or correct joins.

## SQL case: build a decision pipeline you can inspect

Continue `sql-join-v1` after tracing the four worked rows. The goal is an inspectable pricing decision for **every source order line**, not a single attractive aggregate. Keep the original tiny lab example above as preparation; the downloaded case has different tables, fields and claims.

Use stages with a named question at each boundary:

1. **Import and preflight.** Preserve source bytes. The supplied loader retains raw CSV fields as text and adds explicit validity/typed fields. It checks exact ISO calendar dates, positive bounded integer quantities/prices, known currency codes and source-row identifiers. SQLite's permissive type conversion is not a validation policy. `CAST('missing' AS INTEGER)` can conceal a source problem.
2. **Canonical histories.** Group only identical product/currency/start/end/raw-price payloads. Retain a representative source ID and record how many identical copies collapsed. A first/maximum/latest price is not a conflict resolution. If an interval is invalid, its scope cannot be established; this case conservatively blocks that product/currency key until its steward corrects it.
3. **Candidate relationships.** Match valid intervals on product, currency and the half-open time range. Retain blank/zero prices as candidates so their presence cannot hide a conflict. Count candidates before choosing any amount.
4. **Disposition.** Apply the supplied precedence: invalid order; outside report window; blocked history key; unmatched history; overlapping histories; unsupported price; include. Do not turn unresolved amounts into zeros. Record the reason against the source line ID.
5. **Reconcile.** Disposition counts must sum to the raw line count. Included values aggregate separately by currency and month. Count distinct included order IDs separately from included lines. Explain that an order may have both supported and unresolved lines, or lines in different currencies; the included-order count is not a count of fully priced orders.

A CTE names an intermediate result for one statement. It does not save a checkpoint to disk or guarantee that intermediate rows are physically materialised. To inspect a stage, run the complete WITH prefix and replace the final SELECT with a view of that stage. Run each saved query again from frozen inputs; do not rely on hidden state left in a previous editor tab.

### Worked feedback: a partial total presented as a complete answer

Suppose a query returns a plausible amount after an inner join. The analyst writes, "All orders are correctly priced because the query ran." That evidence is inadequate: the join may have removed unmatched lines. A stronger explanation names the source count, supported count, each unresolved reason, currency, reporting window and the reconciliation. The query's successful execution is evidence of syntax/runtime behaviour; it is not evidence that the pricing relationship is justified.

In the guided variant every line has one valid applicable history, so a correctly repaired result retains 100 lines. The independent variant changes dates, prices and quantities and introduces a coherent copy, an overlap, gaps, unsupported prices and a cross-currency history. Predict the treatment of one issue before opening its key. Do not transfer the guided total or solve an overlap with whichever row sorts first.

Use the supplied plan/log/brief templates. Keep your query and exported decision table together. A complete log makes a failed result easier to repair: find the first line whose candidate count or reason differs, inspect its raw histories, and fix the relevant stage. Rerun the entire pipeline and conservation checks after changing it. Editing only the final total leaves the failure unexplained.

### Difficult repair: recover a misleading completed run

The starter includes a successful-looking five-row export and a log claiming completion. Compare its row identifiers/count with the 62-line difficult source. `LIMIT 5` is suitable for inspection but not a complete reconciliation. Preserve that failed artifact, remove the unintended limit from the final export, rerun offline and compare the complete output. File existence or a zero process exit code cannot establish a complete analysis.

Write a repair note: what failed, which assumption was challenged, the smallest change, the rerun evidence and what remains unresolved. The invalid calendar interval is not repaired by dropping that row; the policy blocks the affected key and the brief requests a corrected source. No invoice/refund evidence is supplied, so continue to label the measure catalogue value rather than revenue.

Review anchors: **strong** work reproduces all dispositions, explains key/date/currency authority and limits a recommendation to the evidence; **borderline** work has a plausible total but an incomplete exception trail; **inadequate** work drops unknowns or chooses a conflicting price without authority. A self-attested review records the reviewer's judgement; it is not an independent professional endorsement. Existing certificates and mandatory course requirements are unchanged by this optional case.

Two days later, rebuild the stage names and purpose from memory before reopening the SQL. Reference: https://www.sqlite.org/lang_with.html .
