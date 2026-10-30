# Analysis: clean data with a visible decision log

Cleaning is not deleting inconvenient rows. It is a sequence of stated checks and decisions that another learner can inspect. Start from the profile: row grain, fields, possible missing values, duplicate identifiers, invalid types, and values outside the documented scope.

## Make each treatment explicit

For each issue, record what you found, the rule you applied, how many rows it affected, and what the rule cannot repair. For example: “one supplied revenue value was blank; excluded it from the revenue total and retained the original row in the source file.” Do not silently replace a missing value with zero: zero and unknown have different meanings.

## Count a supplied quality check

The constrained practice runner uses supplied values rather than files. This exercise counts blank revenue entries without changing the source list.

```python
revenue = [120, '', 80, 100]
missing = 0
for value in revenue:
    if value == '':
        missing = missing + 1
print(missing)
```

The result is `1`. It is a quality observation, not an instruction to drop or fill the row. The appropriate treatment depends on the metric, source meaning, and documented limitation.

## Workflow: create a transform log

1. Keep the original local CSV unchanged.
2. Check one field at a time for blanks, invalid types, duplicates, and impossible values.
3. Record the check, the count affected, the treatment, and the reason.
4. Save a cleaned copy only when the rule is reproducible.
5. Reconcile the cleaned row count with kept, excluded, and flagged rows.
6. State one limitation that remains after cleaning.

## Your turn

For the starter-sales data, write one transform-log entry with a field, check, affected-row count, treatment, reason, and limitation. Explain why the original CSV should remain unchanged.
