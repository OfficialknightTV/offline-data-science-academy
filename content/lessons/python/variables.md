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

## Practice workflow

1. Name each input, intermediate calculation, and output.
2. Run the short example and compare the printed value with the expected result.
3. Check yourself: rename `x` to a meaningful variable without changing the calculation.
