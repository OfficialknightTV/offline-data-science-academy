# Conditionals: make a data rule explicit

## What this is

A conditional lets a program choose an action based on a rule. Data work uses conditionals to classify records, check assumptions, and make decisions visible.

```python
revenue = 1250

if revenue >= 1000:
    label = "high revenue"
else:
    label = "standard revenue"

print(label)
```

## Why it matters

An explicit rule can be inspected and challenged. That is safer than a hidden guess about what counts as high or low.

## How to read it

`>=` means “greater than or equal to.” The indented lines belong to the matching branch. Python requires consistent indentation; use four spaces.

## First successful use

Change `revenue` to `800`, run the program, and confirm that the label changes. Then change the threshold and explain why a business might choose a different threshold.

## Common mistakes

- Writing `=` instead of `==` when comparing two values.
- Forgetting the colon after `if` or `else`.
- Mixing tabs and spaces in the same block.

## Guided practice

Create a variable called `orders`. Print `"enough data"` when it is at least 30, otherwise print `"collect more data"`.

## Independent practice

Choose a transparent rule for flagging a refund amount as small or large. Print both the amount and the resulting label. Write one sentence about why the cutoff is only a working assumption.

## Summary

Conditionals turn a stated rule into repeatable code. Make the rule understandable before treating its output as evidence.
