-- Intentionally broken: ignores date/currency/copies and can sum mixed currencies.
SELECT COUNT(*) AS naive_joined_rows,
       COUNT(DISTINCT o.order_line_id) AS visible_source_lines,
       SUM(o.quantity_int * p.price_int) AS invalid_mixed_currency_cents
FROM orders AS o
JOIN price_history AS p ON o.product_id = p.product_id;
