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
