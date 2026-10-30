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

