SELECT 'orders' AS source, COUNT(*) AS source_rows FROM orders
UNION ALL
SELECT 'price_history', COUNT(*) FROM price_history;
