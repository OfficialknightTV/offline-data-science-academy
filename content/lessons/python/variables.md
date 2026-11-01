# Variables: naming pieces of information

## Simple explanation

A variable is a label for a value. Good labels make code read like a short explanation.

```python
monthly_sales = 12500
refunds = 430
net_sales = monthly_sales - refunds
print(net_sales)
```

The output is `12070`.

## Why it matters

Analysis is a chain of small decisions. Named values let you test each step and make the reasoning easy to review.

## Technical explanation

The `=` operator assigns the value on the right to the name on the left. Python is dynamically typed, so `monthly_sales` refers to an integer here without declaring its type first.

## Common mistakes

- Using spaces in a variable name (`monthly sales` is invalid).
- Starting a name with a number.
- Reusing a meaningful name for an unrelated value.

## Summary

Choose descriptive `snake_case` names. They reduce mistakes and make future analysis easier to understand.

## Using the supplied practice function

The practice editor supplies a function header such as `def solve(sales, refunds):`. A function is a named calculation. The checker calls it with different inputs; `sales` and `refunds` are the names for those inputs. Keep the supplied header and indent its calculation underneath it with four spaces.

Here is a different example that adds a fee to an amount:

```python
def solve(amount, fee):
    total = amount + fee
    return total
```

`solve(20, 3)` returns `23`, while `solve(40, 2)` returns `42`. `return` sends the computed answer back to the checker. `print` only displays a value and does not return that answer. Use the provided input names instead of replacing them with fixed example numbers. In this lesson the header is a scaffold: concentrate on naming values and calculating the result. The Functions lesson explains reuse and function design in more depth.

## Practice workflow

1. Name each input, intermediate calculation, and output.
2. Run the short example and compare the printed value with the expected result.
3. Check yourself: rename `x` to a meaningful variable without changing the calculation.
