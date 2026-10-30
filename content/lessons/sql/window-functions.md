# Window functions without collapsing rows

GROUP BY collapses rows into groups. A window function calculates across related rows while keeping detail rows. OVER defines the window, PARTITION BY separates groups, and ORDER BY within OVER orders the calculation.

## How to number a customer's orders
Run this in the SQL exercise editor:

```sql
SELECT customer_id, order_id,
       ROW_NUMBER() OVER (
         PARTITION BY customer_id ORDER BY order_id
       ) AS order_number
FROM orders
ORDER BY customer_id, order_id;
```

Expect customer 1's orders 101 and 102 to receive 1 and 2; customers 2 and 3 each start at 1. The output still has four rows. The outer ORDER BY guarantees display order; the window's ORDER BY alone does not.

## Build a running total
Replace the row number with SUM(units) OVER (ORDER BY order_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW). Expect cumulative units 2, 3, 4, 5 for order IDs 101 through 104. Explicit ROWS means the current and preceding rows. In real time-series data, include a stable tie-breaker alongside date. Order ID is only the ordering convention in this lab, not evidence of a real transaction time.

## Rank and handle ties
RANK assigns equal values the same rank and leaves gaps afterward; DENSE_RANK leaves no gaps. ROW_NUMBER always assigns distinct numbers, so add a deterministic tie-breaker when selecting exactly one record. Product categories can be ranked with DENSE_RANK() OVER (PARTITION BY category ORDER BY price DESC).

## Practice and check yourself
Complete the row-number exercise, then independently return order_id and running_units with the explicit frame above. Verify four output rows and final total 5. To filter a window result, put it in a CTE and filter in the outer SELECT; a window alias cannot be used in the same SELECT's WHERE.

Save the working query, row count, final total, and ordering assumption in Notes. If SQLite reports a syntax error, check commas and OVER parentheses before changing the calculation.

