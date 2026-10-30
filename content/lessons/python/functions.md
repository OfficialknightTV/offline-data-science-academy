# Functions: name a repeatable data task

## What this is

A function gives a name to a repeatable piece of work. It takes inputs, performs a clear task, and can return a result. Functions make a data calculation easier to test and reuse.

```python
def net_sales(sales, refunds):
    return sales - refunds

result = net_sales(12500, 430)
print(result)
```

## Why it matters

If the same calculation appears in several places, a function keeps the rule in one location. When the rule changes, you update it once and can check it with a small example.

## First successful use

Run the example and confirm it prints `12070`. Then call `net_sales(200, 25)` and predict the answer before running it.

## Reading the parts

- `def` starts a function definition.
- `sales` and `refunds` are parameters: labels for the inputs.
- `return` sends the calculated value back to the caller.

## Common mistakes

- Printing inside a function when later code needs the value to calculate something else. Prefer `return` for a reusable calculation.
- Calling a function before Python has reached its `def` line.
- Passing inputs in the wrong order without noticing.

## Guided practice

Write a function named `double` that returns twice the input. Call it with `12` and print the result.

## Independent practice

Write a `meets_target` function that receives a number and returns whether it is at least 10. Call it with two different values and print both results.

## No-tutorial challenge

Create a function that calculates the total of a short list of values. Test it with an empty list and explain what result is reasonable for your rule.

## Summary

Functions make a rule explicit, reusable, and testable. Give them descriptive names and test them with a small known example before relying on their output.
