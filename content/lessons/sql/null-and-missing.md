# NULL and missing matches

NULL means a value is absent or unknown. It is different from zero and from an empty string. Comparisons such as value = NULL do not return true; use IS NULL or IS NOT NULL.

## How to investigate missing matches
Open Exercises and choose the SQL missing-match exercise. The local lab contains customers and orders. All customers have orders, but only Amina has an order for product 1. Start with this read-only query:

```sql
SELECT c.customer_name, o.order_id
FROM customers AS c
LEFT JOIN orders AS o
  ON o.customer_id = c.customer_id AND o.product_id = 1
ORDER BY c.customer_name;
```

Expect Amina / 101, Bongani / NULL, and Chipo / NULL. Here the NULL describes no matching product-1 order, not an unknown customer name. Keep the product filter in ON to preserve all customers. Moving it to WHERE o.product_id = 1 removes unmatched rows.

## Count and label carefully
COUNT(*) counts the preserved customer row, including an unmatched row. COUNT(o.order_id) counts only matches. Group by customer ID and name to obtain counts 1, 0, 0. COALESCE(o.order_id, -1) supplies a display fallback; it does not repair missing source facts. Use a meaningful label such as COALESCE(CAST(o.order_id AS TEXT), 'No matching order') instead of claiming a missing price is zero.

## Practice and check yourself
Find customers with no matching product-1 order by adding WHERE o.order_id IS NULL. Expect Bongani and Chipo. Explain why = NULL returns no matches and why COUNT(*) would report one for each unmatched customer.

Save your query and explanation in Academy Notes with the lesson attached. Reopen Notes after restarting to continue. These are synthetic records; absence within this lab is not proof of a customer's real buying behavior.

