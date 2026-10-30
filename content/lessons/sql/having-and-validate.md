# Filter and validate a grouped result

`WHERE` filters individual rows before a grouping. `HAVING` filters the groups after an aggregate has been calculated.

## Example

```sql
SELECT category, COUNT(*) AS product_count
FROM products
GROUP BY category
HAVING COUNT(*) >= 2
ORDER BY category;
```

The result has one row per category that contains at least two products. The condition belongs in `HAVING` because it depends on `COUNT(*)`, not on one source row.

## A validation habit

Before presenting a grouped query, write down its grain: “one row per category.” Check that the selected columns, aggregate, filter, and ordering all match the decision question. Compare the filtered summary with an unfiltered count so an accidentally empty or over-filtered result is visible.

## Common mistakes

- Using `WHERE COUNT(*) >= 2`, which cannot filter an aggregate.
- Forgetting that a group filter changes the population represented by the result.
- Treating a larger group as automatically more important without defining the decision metric.

## Practice

Use the local SQL lab to return categories with at least two products and their product counts. Explain what one result row represents and what the filter excludes.
