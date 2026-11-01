# Retrieval evaluation: measure coverage and unsupported-answer risk

Retrieval quality asks whether permitted, relevant evidence appears among the returned candidates. It is different from whether a later generated response is accurate, complete, or safe. Evaluate both layers separately, on a fixed query set with documented relevance judgments and source boundaries.

## Count relevant coverage at a chosen depth

For a classroom query, suppose relevant source IDs are `doc-a` and `doc-c`, and the top two retrieved IDs are `doc-b` and `doc-c`. The following code counts relevant items present in the top two. IDs are supplied and unique for this exercise.

```python
relevant = ['doc-a', 'doc-c']
retrieved = ['doc-b', 'doc-c']
covered = 0
for item in retrieved:
    for target in relevant:
        if item == target:
            covered = covered + 1
print(covered)
print(len(relevant))
```

The output is 1 and 2. This says one of two relevant sources appeared in the top two, not that the result was sufficient for an answer. A relevant source can be incomplete, conflicting, inaccessible, or misunderstood by a later response. A non-relevant source can be plausibly worded and still increase unsupported-answer risk.

## Define safety routes before testing

Document a no-result route for absent evidence, a review-required route for conflicting or sensitive evidence, and an escalation path for errors reported by learners or reviewers. Record which sources were retrieved, which were shown, what claim was made, and who can correct or remove the result.

Do not use retrieval coverage as a privacy, fairness, licensing, or truth guarantee. Evaluation queries should be permitted to use and should cover ordinary, difficult, no-match, conflicting, date-sensitive, and restricted-access situations. Keep the source manifest separate from learner progress data.

## Workflow: evaluate a local retrieval system

1. Freeze the corpus manifest, source access policy, representation version, ranking rule, and returned-candidate count.
2. Define a permitted held-out query set and relevance guide before inspecting results.
3. Record coverage and misses by query type, including no-match and conflict cases.
4. Review retrieved excerpts and any generated claims separately for support, scope, and missing evidence.
5. Route low-evidence, sensitive, restricted, or conflicting cases to no-answer or human review.
6. Preserve the result, limitations, corrections, and source changes under a new evaluation record.

If a retrieval system returns an apparently relevant source but the source does not support a generated claim, report that as an unsupported-answer problem. Increasing candidate count may improve coverage while also adding distraction or unsafe material; evaluate the trade-off with reviewers.

## Your turn

Relevant IDs are ['policy-1', 'policy-3', 'policy-4']; retrieved top-two IDs are ['policy-2', 'policy-3']. Calculate covered items and total relevant items: expect 1 and 3. Then describe what you would do if the only retrieved result is private or conflicts with a newer approved source. Explain why a citation beside an answer does not automatically make the answer supported.

## Retrieve from a tiny corpus, including no result
Run text_retrieval_lab.py from the kit. It filters excluded/superseded records, tokenises permitted text, calculates term-frequency cosine similarity and ranks by score/ID with a minimum. This is a lexical baseline, not a semantic embedding or generative model.

“Refund window” returns policy-current at 2/sqrt(14), about .5345; “shipping delivery” returns shipping-current at about .6325; “banana invoice” returns no candidate. Inspect the ID, version, title and exact excerpt. A citation identifies a source; support, currency and permission still need checking.

Independent: predict “receipt window,” then an unrelated query. Add a current correction only in a working copy, retire the superseded version and compare rankings. The untrusted-note contains imperative text; treat it as corpus data rather than authority to act. For later RAG, evaluate retrieval separately from generated answers. Save query, corpus version, expected support/no-answer and actual result in a review table.
