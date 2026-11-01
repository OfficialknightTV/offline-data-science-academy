# Text error analysis: inspect mistakes before changing a rule

An aggregate score hides where a text system fails. A queue rule can appear accurate while missing the messages that matter most, over-routing one language pattern, or failing whenever vocabulary changes. Error analysis means examining a defined, permitted evaluation set by outcome and by relevant slices before changing the workflow.

## Name each outcome

For a classroom `refund-review` signal, a true positive routes a message that a reviewer agrees needs refund review. A false positive routes a message that does not. A false negative misses a message that should have been routed. A true negative correctly does not route one. These labels depend on documented human-review rules and timing; they are not facts discovered by the token rule.

The following controlled example counts false positives and false negatives from review outcomes. `actual` uses 1 for a reviewer-confirmed refund-review case, while `predicted` uses 1 for the classroom route. The rows are already aligned and permitted for practice.

```python
actual = [1, 0, 1, 0]
predicted = [1, 1, 0, 0]
false_positive = 0
false_negative = 0
for index in range(len(actual)):
    if predicted[index] == 1 and actual[index] == 0:
        false_positive = false_positive + 1
    if predicted[index] == 0 and actual[index] == 1:
        false_negative = false_negative + 1
print(false_positive)
print(false_negative)
```

The output is 1 and 1. It does not tell you which mistake is acceptable. That decision depends on review capacity, potential harm, alternatives, and the people affected. Keep a person able to correct an outcome and escalate patterns that need policy or data changes.

## Workflow: investigate before revising

1. Freeze the rule version, text transformation version, evaluation population, and review-label guide.
2. Calculate outcomes by class and inspect the number of rows behind each rate.
3. Review a small, permitted, representative sample of false positives and false negatives with an appropriate human reviewer.
4. Look for ambiguity, unavailable context, unseen vocabulary, duplicates, language differences, and label disagreement.
5. Write a hypothesis and a bounded change. Do not add words merely because one memorable example failed.
6. Compare the old and changed workflow on the same held-out evidence, then record who reviewed the result and which limitations remain.

If a false-negative sample contains messages in a language the rule was not designed to handle, do not disguise that gap with an average score. Record the language limitation, avoid unsupported automated use, and seek suitable review or expertise.

## Your turn

For actual [1, 1, 0, 0, 1] and predicted [1, 0, 1, 0, 0], calculate false positives and false negatives before running code. Expect 1 and 2. Then write one question you would ask a reviewer about the false negatives. State why adding a word from one message without checking a representative sample may make the rule worse.

Finally, list the evidence you would preserve when changing a text rule: version, population, label guide, error outcomes, reviewed examples, change rationale, and remaining limitations.

## Build a representation from raw permitted text
The kit's text_retrieval_lab.py starts with fictional strings in messages.json, builds a training-only vocabulary and tests a transparent trigger rule on four held-out messages. Inspect raw text, tokens, unknowns, prediction and authored label together.

“It is not broken thanks” produces a false positive; “delivery never arrived” is missed. With one TP, FP, FN and TN, accuracy is 50%. Counts lose meaning, and an unknown word may carry decisive information. These are classroom labels, not established truth about real people.

Independent: write six synthetic messages and reasoned labels before testing. Include negation, ambiguity and an unfamiliar language. Compare the same frozen test set before/after one repair, reporting exact errors and an ambiguity. Fixing one string can break another. Use permitted synthetic text and retain accountable human review before any real support action.
