# Analysis: clean data with a visible decision log

## Start without Python
In the Analytics sequence, Python setup comes in Module 6. Complete the following profiling and cleaning reasoning in a spreadsheet, a calculator or written Notes first; the Python snippets below are a later external implementation route. No code installation or execution is required to complete this lesson's factual practice.

Use the six-row starter-sales table. Each row records a supplied order/product entry. There are six data rows and seven fields. Units [3,2,1,1,5,2] sum to 14; recorded revenue [105,97,120,260,175,240] sums to 997. The supplied fixture has no blank amount cells and six distinct order IDs. Those facts describe this fixture, not every export.

A profile records row count, key uniqueness, field types, missingness, period and units. A cleaning log states what changed, why and which rows were affected. Preserve raw input. If one amount is empty, keep it unknown until the policy explains how to handle it; do not silently make it zero. For grouped metrics, reconcile regional totals 225+272+500=997 and units 4+7+3=14. A written observation names the metric and period, then states that revenue is not profit.

When returning after Module 6, reproduce the same counts with the external Python workflow and compare its outputs with the hand-worked figures. If they differ, investigate the input file, type conversion and grouping before trusting the code.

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

## Trace each record through an issue log
In the kit's worked data, A3 has an unknown amount and A6 has an ambiguous date. Quarantine both with reasons and preserve their original rows. A2 repeats exactly; log one duplicate removal. A5 is a signed return and remains included. Reconcile 8 raw = 5 accepted + 1 duplicate + 2 quarantined.

“Removed invalid data” is insufficient. Name the record, field, failed rule, treatment, affected output and confirmation needed. If A3 later has a confirmed amount of 40.00, create a new working version: accepted rows rise to six and activity from 300.00 to 340.00. An invented amount is not such confirmation.

Independent: prepare the changed case's issue log before running code. Distinguish exact duplicates, conflicting identities and missing evidence. The difficult file must stop on conflicting B2. Reveal HINTS.md one stage at a time and preserve your attempt before downloading answers. Review identity sets as well as totals: balanced counts can still hide a missing and duplicated record.
