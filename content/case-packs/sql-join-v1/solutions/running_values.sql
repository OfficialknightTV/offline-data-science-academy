WITH reconciled AS (
WITH canonical AS (
  -- Collapse only records whose complete business payload is identical.
  -- MIN identifies a representative source row; it never chooses between prices.
  SELECT MIN(history_row_id) AS representative_id,
         product_id, currency, valid_from, valid_to, unit_price_cents,
         interval_valid, price_valid, price_int
  FROM price_history
  GROUP BY product_id, currency, valid_from, valid_to, unit_price_cents,
           interval_valid, price_valid, price_int
), blocked AS (
  -- An invalid interval has unknown scope. Quarantine the affected key.
  SELECT DISTINCT product_id, currency
  FROM canonical WHERE interval_valid = 0
), candidates AS (
  SELECT o.order_line_id, COUNT(p.representative_id) AS candidate_count,
         MAX(p.price_valid) AS chosen_price_valid,
         MAX(p.price_int) AS candidate_price_cents,
         MAX(p.representative_id) AS representative_id
  FROM orders AS o
  LEFT JOIN canonical AS p
    ON o.input_valid = 1 AND o.product_id = p.product_id AND o.currency = p.currency
   AND p.interval_valid = 1
   AND o.ordered_on >= p.valid_from
   AND (p.valid_to = '' OR o.ordered_on < p.valid_to)
  GROUP BY o.order_line_id
), decisions AS (
  SELECT o.*, c.candidate_count, c.candidate_price_cents, c.representative_id,
    CASE
      WHEN o.input_valid = 0 THEN 'invalid_order'
      WHEN o.ordered_on < '2026-03-01' OR o.ordered_on >= '2026-05-01' THEN 'outside_window'
      WHEN b.product_id IS NOT NULL THEN 'blocked_history'
      WHEN c.candidate_count = 0 THEN 'unmatched_history'
      WHEN c.candidate_count > 1 THEN 'overlap_history'
      WHEN c.chosen_price_valid = 0 THEN 'unsupported_price'
      ELSE 'include'
    END AS disposition
  FROM orders AS o
  JOIN candidates AS c ON o.order_line_id = c.order_line_id
  LEFT JOIN blocked AS b ON o.product_id = b.product_id AND o.currency = b.currency
)
SELECT order_line_id, order_id, ordered_on, product_id, currency, quantity,
       candidate_count, disposition,
       CASE WHEN disposition = 'include' THEN representative_id END AS history_source,
       CASE WHEN disposition = 'include' THEN candidate_price_cents END AS unit_price_cents,
       CASE WHEN disposition = 'include' THEN quantity_int * candidate_price_cents END AS catalogue_value_cents
FROM decisions
ORDER BY order_line_id
)
SELECT order_line_id, ordered_on, currency, catalogue_value_cents,
       SUM(catalogue_value_cents) OVER (
         PARTITION BY currency ORDER BY ordered_on, order_line_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS running_currency_cents
FROM reconciled WHERE disposition = 'include'
ORDER BY ordered_on, order_line_id;
