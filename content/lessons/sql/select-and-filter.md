# SQL: ask a focused question of a table

## What SQL is

SQL is a language for asking questions of structured tables. In the Academy SQL lab, each attempt uses a fresh local copy of a small practice database. Your query cannot change Academy progress or course files.

```sql
SELECT name, price
FROM products
WHERE category = 'Stationery'
ORDER BY price ASC;
```

## Read the query in order

- `SELECT` chooses the columns you want to see.
- `FROM` names the table.
- `WHERE` keeps only rows that meet a condition.
- `ORDER BY` makes the displayed order explicit.

## Why it matters

A clear query says exactly which records and fields support a decision. Without an explicit filter and order, a result can be misleading or hard to reproduce.

## First successful use

Open the SQL practice exercise. Run the example, then change `Stationery` to another available category and observe what changes.

## Common mistakes

- Forgetting quotes around text such as `'Stationery'`.
- Writing `=` in the `SELECT` list instead of using it inside `WHERE`.
- Assuming the database will return rows in a useful order without `ORDER BY`.

## Guided practice

Return the name and price of Stationery products, ordered by the lowest price first.

## Independent practice

Choose a category, return only its names and prices, and explain why an explicit order makes the result easier to review.

## Summary

Use `SELECT` for fields, `WHERE` for a stated rule, and `ORDER BY` for reproducible presentation. The Academy lab accepts read-only queries only.
