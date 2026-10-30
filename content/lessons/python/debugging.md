# Debugging: turn an error into the next check

## What debugging is

Debugging is not guessing until code runs. It is a short cycle: read what happened, make one small testable change, run again, and check whether the result makes sense.

## A syntax error

This code is missing a colon:

```python
if sales >= 100
    print("target met")
```

Python reports a `SyntaxError` near the line it cannot understand. Add the colon after the condition, then run the smallest possible example.

```python
sales = 100
if sales >= 100:
    print("target met")
```

## A logic error

Code can run and still be wrong. This loop resets the total each time:

```python
for sale in [10, 20, 30]:
    total = 0
    total = total + sale
print(total)
```

It prints `30`, not `60`. Move `total = 0` before the loop, predict the result, and run it again.

## A practical debugging routine

1. Read the error type and line number without changing anything yet.
2. Reduce the problem to the smallest input that still fails.
3. Change one thing at a time.
4. Predict the new output before running it.
5. Keep a short note about the cause so you can recognise it next time.

## Common traps

- Fixing several lines at once, then not knowing which change mattered.
- Treating output as correct because no error appeared.
- Copying a solution before you can explain the original failure.

## Guided practice

Fix a program with an unindented `print` inside an `if` block. Run it with a value that takes both branches.

## Independent practice

Write a three-number total, intentionally place the accumulator in the wrong location, observe the output, fix it, and explain the difference in your own words.

## Summary

Errors are evidence about a program’s current state. Use them to choose the smallest next check, then verify the corrected behaviour with a known example.
