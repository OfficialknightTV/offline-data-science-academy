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
