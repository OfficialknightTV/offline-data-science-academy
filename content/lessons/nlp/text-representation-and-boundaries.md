# Text representation: make language inspectable

Natural-language processing turns text into representations a procedure can compare. The representation is a design choice: a character count, a token count, a fixed vocabulary, or a learned embedding each loses and preserves different information. Begin with the question and the decision boundary, not with a model name.

## Define the text task

For a small classroom support-triage task, the input is the message received before a person responds. The output can be a suggested review queue, not an automatic decision about a person. Record language, collection date, source, redactions, target definition, and who can override the suggestion. Text can expose identities, private information, and cultural context that simple counts cannot understand.

Do not treat lowercasing, removing punctuation, or splitting on spaces as neutral. They may erase product codes, emphasis, names, negation, or language-specific meaning. Store the original permitted text separately from a documented transformed version; do not silently overwrite evidence.

## Start with transparent token counts

This exercise uses tokens supplied by a controlled classroom example. It counts labels without claiming to tokenize arbitrary text. The safe runner deliberately has no file, network, or text-processing libraries.

```python
tokens = ['refund', 'late', 'refund', 'thanks']
counts = {'refund': 0, 'late': 0, 'thanks': 0}
for token in tokens:
    counts[token] = counts[token] + 1
print(counts['refund'])
print(counts['late'])
print(counts['thanks'])
```

The output is 2, 1, and 1. This representation says only how often the supplied labels occur. It cannot tell whether "not late" means the opposite of "late", whether a message is sarcastic, or whether the supplied tokens were created fairly.

## Workflow: create a text-data record

1. State the question, intended user, and harmful mistaken outcome to avoid.
2. Record what text is allowed, its source and date range, languages, consent or access basis, and redaction policy.
3. Preserve a sample of original permitted records and document every transformation with a version.
4. Define the target or review labels, including ambiguous cases and who created them.
5. Split records so related messages, duplicates, and future messages do not cross the evaluation boundary.
6. Compare a transparent baseline with later methods on the same held-out records and inspect error examples with an appropriate human reviewer.

If a label such as `refund` is frequent, it may reflect a campaign, a duplicated message, or a real issue. Investigate the data-generation process before interpreting a count as demand or urgency.

## Your turn

Use supplied tokens ['late', 'late', 'thanks', 'refund', 'late'] and count each of `late`, `thanks`, and `refund`. Predict 3, 1, and 1 before running code. Then write a short note naming one meaning that this count representation loses and one privacy boundary for a hypothetical support dataset.

Finally, explain why a token count cannot justify automatically rejecting, prioritizing, or profiling a person. Any real action needs a defined purpose, appropriate review, error analysis, and accountable human oversight.

## Build a representation from raw permitted text
The kit's text_retrieval_lab.py starts with fictional strings in messages.json, builds a training-only vocabulary and tests a transparent trigger rule on four held-out messages. Inspect raw text, tokens, unknowns, prediction and authored label together.

“It is not broken thanks” produces a false positive; “delivery never arrived” is missed. With one TP, FP, FN and TN, accuracy is 50%. Counts lose meaning, and an unknown word may carry decisive information. These are classroom labels, not established truth about real people.

Independent: write six synthetic messages and reasoned labels before testing. Include negation, ambiguity and an unfamiliar language. Compare the same frozen test set before/after one repair, reporting exact errors and an ambiguity. Fixing one string can break another. Use permitted synthetic text and retain accountable human review before any real support action.
