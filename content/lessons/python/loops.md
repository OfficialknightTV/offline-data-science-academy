# Loops: repeat a calculation safely

## What this is

A `for` loop repeats a small piece of code once for every item in a sequence. It is useful when the same calculation should be applied consistently to several values.

```python
sales = [120, 85, 140]
total = 0

for sale in sales:
    total = total + sale

print(total)
```

## Why it matters

Manual repetition is easy to miscopy. A loop gives every value the same treatment and makes the process reviewable.

## How to check your work

The example should print `345`. Check it by adding the three values yourself. A small manual check is a useful way to catch a faulty loop.

## Common mistakes

- Resetting `total = 0` inside the loop, which loses earlier values.
- Forgetting indentation after the `for` line.
- Treating the loop variable as the entire list instead of one item.

## Guided practice

Replace the sales values with three temperatures. Adapt the names and calculate their total.

## Independent practice

Create a list of five daily order counts. Use a loop to count how many days meet a target of 10 orders. Print the count and check it manually.

## No-tutorial challenge

Write a short program that totals positive values from a list while ignoring negative corrections. Explain one limitation: this simple rule does not prove the corrections are invalid.

## Summary

Use a loop when a rule must be repeated. Start with a small list, predict the output, run the code, then compare the result with your prediction.
