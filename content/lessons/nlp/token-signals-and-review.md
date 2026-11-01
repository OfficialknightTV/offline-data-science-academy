# Token signals: use transparent rules carefully

A token signal is a documented condition based on supplied text tokens. It can support a human review queue, but it does not reveal intent, truth, urgency, or a person's identity. A transparent rule is useful for learning because you can inspect every input and every branch before considering a more complex model.

## Define the rule and its limits

For a classroom support queue, route a message to `refund-review` when the supplied token list contains `refund`; route it to `delivery-review` when it contains `late`; otherwise route it to `general-review`. When both signals occur, this example selects refund review first and records the overlap for a human to inspect. This priority is a classroom policy, not an evidence-based operational rule.

The exercise uses equality checks over pre-tokenized values. It does not normalize text, detect spelling changes, understand negation, or decide which words a real organisation should collect. Empty text and unfamiliar vocabulary need an explicit review route rather than a guessed class.

## Worked rule

```python
tokens = ['where', 'is', 'my', 'refund', 'late']
refund_signal = 0
delivery_signal = 0
for token in tokens:
    if token == 'refund':
        refund_signal = 1
    if token == 'late':
        delivery_signal = 1
if refund_signal == 1:
    print('refund-review')
elif delivery_signal == 1:
    print('delivery-review')
else:
    print('general-review')
print(refund_signal)
print(delivery_signal)
```

The output is `refund-review`, 1, and 1. It makes the overlap visible. A reviewer can read the permitted original message, check whether the routing makes sense, and correct the outcome. Do not convert this toy rule into an automatic customer decision.

## Workflow: inspect a text rule

1. Define the pre-tokenized input format, allowed languages, source, and time cutoff.
2. List every signal, priority rule, and empty/unfamiliar-text route in a versioned note.
3. Test examples with no signals, one signal, overlapping signals, and permitted ambiguous cases.
4. Record how often each route occurs and sample errors with a reviewer who understands the task.
5. Change the rule only with a new record, then compare old and new behavior on the same held-out records.

A low route count can mean a rare issue, missing vocabulary, a collection problem, or a rule that never sees relevant messages. Counts alone cannot distinguish those possibilities.

## Your turn

Run the rule with tokens ['delivery', 'late'] and predict `delivery-review`, 0, 1. Then use an empty list and decide what a real workflow should record before sending it to general review. State one reason why a system should preserve a human correction path when vocabulary is unfamiliar or language changes.

## Build a representation from raw permitted text
The kit's text_retrieval_lab.py starts with fictional strings in messages.json, builds a training-only vocabulary and tests a transparent trigger rule on four held-out messages. Inspect raw text, tokens, unknowns, prediction and authored label together.

“It is not broken thanks” produces a false positive; “delivery never arrived” is missed. With one TP, FP, FN and TN, accuracy is 50%. Counts lose meaning, and an unknown word may carry decisive information. These are classroom labels, not established truth about real people.

Independent: write six synthetic messages and reasoned labels before testing. Include negation, ambiguity and an unfamiliar language. Compare the same frozen test set before/after one repair, reporting exact errors and an ambiguity. Fixing one string can break another. Use permitted synthetic text and retain accountable human review before any real support action.
