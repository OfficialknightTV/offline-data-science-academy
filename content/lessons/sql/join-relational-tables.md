# Join related tables without losing the grain

Relational data keeps different facts in separate tables. A join connects rows through a key so a question can combine customer, order, and product information.

```sql
SELECT c.customer_name, p.name AS product, o.units
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN products AS p ON p.product_id = o.product_id
ORDER BY c.customer_name, p.name;
```

Each result row above represents one order line. The `ON` clauses are explicit relationships: `orders.customer_id` points to `customers.customer_id`, and `orders.product_id` points to `products.product_id`.

## Checks before trusting a join

State the grain of each input and output. Count rows before and after the join. Confirm that the selected key is unique on the lookup side; otherwise one source row can multiply into several result rows. Choose `JOIN` or `LEFT JOIN` based on whether unmatched records should be excluded or retained.

## Common mistakes

- Joining on a descriptive name instead of a stable key.
- Selecting columns without saying which table they come from.
- Treating a multiplied row count as a higher number of orders.

## Practice

Use the local SQL lab to list each customer and ordered product. Explain what one output row represents and which rows would disappear if a related key were missing.

## SQL case: the report grew without another order

Open the original MBANI case `sql-join-v1` from Practice. This optional investigation uses external files; the Academy's small SQL lab keeps its existing toy tables. Do not paste the case queries into that unrelated lab. Download the starter once, extract it, and use its free Python/SQLite workspace offline. Python's `sqlite3` module must be available; the setup guide gives a short verification before any analysis. Nothing is installed or executed automatically by the Academy.

A fictional shop asks for **catalogue value at the ordering date** for March and April 2026. Each source row is an order line containing a quantity, product, currency and date. A separate table stores prices that change over time. This is an estimate under the supplied pricing policy. It is not invoiced revenue, profit, collected cash or evidence that a promotion worked. Those claims need discounts, taxes, invoice/refund records, costs or an appropriate experiment that this pack does not provide.

The draft author joins on product and announces a large increase. Start with a smaller question: did the report create more *combinations* or did the shop receive more *orders*?

### Predict four rows before running anything

In the worked data, product P001 costs 1000 cents before 1 April and 1200 cents from 1 April. Product P002 costs 700 cents during April. There are later prices as well, but they do not apply to earlier orders. The four lines are:

| Line | Ordering date | Product | Quantity | Supported calculation |
|---|---|---|---|---|
| W-L001 | 31 March | P001 | 2 | 2 × 1000 = 2000 cents |
| W-L002 | 1 April | P001 | 1 | 1 × 1200 = 1200 cents |
| W-L003 | 15 April | P002 | 3 | 3 × 700 = 2100 cents |
| W-L004 | 30 April | P002 | 1 | 1 × 700 = 700 cents |

The supported total is 6000 cents: ZAR 20.00 in March and ZAR 40.00 in April. An interval begins **at** `valid_from` and ends **before** `valid_to`; an empty end means open ended. Consequently 1 April belongs to the new price, not both prices. In this bounded pack quantities and prices must be positive integer forms. Real free items require a different explicit policy; a missing price is never silently zero.

Now inspect the intentionally broken product-only join. Three price versions for each product give three combinations per line: four lines become twelve joined rows, and the wrong sum is 19,200 cents. SQL followed the requested relationship. The analyst supplied an incomplete relationship.

### Diagnose the hundred-line failure

The guided data contains 100 order lines, each from a different order, and six historical prices for each product. Joining on product alone returns 600 rows. `COUNT(DISTINCT order_line_id)` still returns 100; it does not repair the multiplied money. `SUM(DISTINCT amount)` is also unsafe: two real lines can legitimately have equal amounts. Dividing the inflated sum by six is not a repair, because the six prices differ and the applicable version depends on date.

For clean, unique intervals, the essential relationship includes product, currency and time:

```sql
SELECT o.order_line_id, p.history_row_id
FROM orders AS o
LEFT JOIN price_history AS p
  ON o.product_id = p.product_id
 AND o.currency = p.currency
 AND o.ordered_on >= p.valid_from
 AND (p.valid_to = '' OR o.ordered_on < p.valid_to)
ORDER BY o.order_line_id, p.history_row_id;
```

This is a diagnostic query, not the finished independent solution. It deliberately leaves exact copies, conflicts and unsupported prices visible. A trustworthy final table needs one reviewed result per source line, including unresolved lines, rather than only a smaller list of successes.

### Match count is evidence, not authority

Count matching intervals per line. Zero means there is no supported price at that time; one is only usable when the price is valid; more than one is ambiguous. An exact repeated payload can collapse while retaining all source identifiers in the audit trail. Two distinct overlapping intervals remain ambiguous even when their prices happen to agree. A `ROW_NUMBER` that picks the latest row gives a deterministic answer, but the policy has not authorised that choice.

Keep interval predicates in the `ON` clause of a left join when inspecting unmatched orders. Moving `p.valid_from <= o.ordered_on` into `WHERE` removes rows whose right-hand fields are NULL. A disappearing exception has not been resolved. Likewise, filtering out blank-price records before counting matches can conceal an overlap. Count candidates first, then validate the uniquely supported price.

Your independent submission contains the query, one disposition for every source line, currency-separated monthly totals and a decision brief. Show the unsupported population beside the supported amount; the amount is partial when exceptions remain. In the difficult variant 62 lines represent only 31 source orders, and some valid prices are in USD. Line count, order count and monetary totals answer different questions.

Recall tomorrow: explain why adding DISTINCT can make a wrong report look tidy without fixing its relationship. Reference: SQLite's SELECT documentation explains join processing and filtering: https://www.sqlite.org/lang_select.html . The pack research register records the source review and its scope.
