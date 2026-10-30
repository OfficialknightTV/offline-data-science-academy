# Group rows into a defensible summary

Filtering answers “which rows?” Aggregation answers “what is the total or count for each group?” SQL can calculate a summary quickly, but you still need to know what one result row represents.

## The pattern

```sql
SELECT category, SUM(price) AS total_price, COUNT(*) AS product_count
FROM products
GROUP BY category
ORDER BY total_price DESC;
```

`GROUP BY category` creates one output row per category. `SUM(price)` adds values in that category, while `COUNT(*)` counts the rows contributing to it.

## A safe query workflow

1. State the grain: one row per product, order, customer, or category.
2. Select the grouping column and aggregate explicitly.
3. Use a clear alias such as `total_price`.
4. Inspect the result before writing an insight.

## Common mistakes

- Selecting an ungrouped column alongside an aggregate.
- Counting rows when the question asks for money, or summing money when the question asks for orders.
- Forgetting that missing values can change a count or sum.

## Check yourself

Use the local SQL lab to return one row per category and the number of products in each category. Explain what a single row means.
