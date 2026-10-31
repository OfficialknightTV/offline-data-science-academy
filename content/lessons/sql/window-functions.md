# Window functions without collapsing rows

GROUP BY collapses rows into groups. A window function calculates across related rows while keeping detail rows. OVER defines the window, PARTITION BY separates groups, and ORDER BY within OVER orders the calculation.

## How to number a customer's orders
Run this in the SQL exercise editor:

```sql
SELECT customer_id, order_id,
       ROW_NUMBER() OVER (
         PARTITION BY customer_id ORDER BY order_id
       ) AS order_number
FROM orders
ORDER BY customer_id, order_id;
```

Expect customer 1's orders 101 and 102 to receive 1 and 2; customers 2 and 3 each start at 1. The output still has four rows. The outer ORDER BY guarantees display order; the window's ORDER BY alone does not.

## Build a running total
Replace the row number with SUM(units) OVER (ORDER BY order_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW). Expect cumulative units 2, 3, 4, 5 for order IDs 101 through 104. Explicit ROWS means the current and preceding rows. In real time-series data, include a stable tie-breaker alongside date. Order ID is only the ordering convention in this lab, not evidence of a real transaction time.

## Rank and handle ties
RANK assigns equal values the same rank and leaves gaps afterward; DENSE_RANK leaves no gaps. ROW_NUMBER always assigns distinct numbers, so add a deterministic tie-breaker when selecting exactly one record. Product categories can be ranked with DENSE_RANK() OVER (PARTITION BY category ORDER BY price DESC).

## Practice and check yourself
Complete the row-number exercise, then independently return order_id and running_units with the explicit frame above. Verify four output rows and final total 5. To filter a window result, put it in a CTE and filter in the outer SELECT; a window alias cannot be used in the same SELECT's WHERE.

Save the working query, row count, final total, and ordering assumption in Notes. If SQLite reports a syntax error, check commas and OVER parentheses before changing the calculation.

## SQL case: a running total can faithfully accumulate an error

Use `sql-join-v1` only after the relationship and disposition checks pass. A window function does not repair a multiplied join: it will accumulate the multiplied values just as carefully as the correct values. Keep unresolved rows in the decision log and calculate this running view only from included lines.

The worked included amounts, ordered by date and stable line ID, are 2000, 1200, 2100 and 700 cents. Predict running values of 2000, 3200, 5300 and 6000 cents. The detail row count stays four. March's grouped total is 2000 and April's grouped total is 4000; a grouped table and a running detail view answer different questions.

After creating a reviewed `reconciled` result, the relevant window is:

```sql
SELECT order_line_id, ordered_on, currency, catalogue_value_cents,
       SUM(catalogue_value_cents) OVER (
         PARTITION BY currency
         ORDER BY ordered_on, order_line_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS running_currency_cents
FROM reconciled
WHERE disposition = 'include'
ORDER BY ordered_on, order_line_id;
```

`reconciled` here means the full decision CTE/view you constructed, not a built-in Academy table. The answer archive contains a complete executable version. The currency partition prevents adding ZAR and USD. The stable line ID resolves same-day ties reproducibly; it does not invent an intraday transaction sequence. Explicit ROWS defines a cumulative row frame, while the outer ORDER BY defines display order. Explain these conventions in the brief instead of implying a timestamp precision the source lacks.

In the independent case, compare the final running value for each currency with the ordinary grouped total, and check that the window view has one row per included line. The difficult case has multiple lines per order, unresolved lines and supported USD values. Never sum the final currency balances into a single amount without an authorised exchange-rate date/source and conversion policy. Such rates are deliberately not supplied.

A supplied flawed answer ranks histories by start date and keeps row number one. Explain why a stable ranking is insufficient when intervals overlap. A ranking chooses; authority comes from the pricing contract and source evidence. Repair the relationship before applying the window.

Independent evidence: save the window query and export, its row count, final balance per currency, same-day ordering convention and a comparison with the reconciled monthly totals. A numerical check can confirm those supplied identities; it does not prove general SQL competence or make a partial amount complete. Recall in a week: describe the difference between a grain-changing GROUP BY and a detail-preserving window, then demonstrate both on changed data. Reference: https://www.sqlite.org/windowfunctions.html .
