# Retrieval pipelines: show sources and handle no match

A retrieval pipeline receives a query, ranks permitted records, returns a small set of candidates, and makes their source identity available for review. It does not answer a question by itself. If a later system writes a response using retrieved material, evaluate retrieval quality and response quality separately.

## Rank fixed candidates transparently

This classroom example ranks two already-scored records. Higher score ranks first; when scores tie, the lower supplied ID wins. The score and IDs are provided so you can inspect the rule without downloading a model or corpus.

```python
ids = ['doc-a', 'doc-b', 'doc-c']
scores = [4, 7, 7]
best_id = ids[0]
best_score = scores[0]
for index in range(1, len(ids)):
    if scores[index] > best_score:
        best_id = ids[index]
        best_score = scores[index]
    elif scores[index] == best_score and ids[index] < best_id:
        best_id = ids[index]
print(best_id)
print(best_score)
```

The output is `doc-b` and 7. A deterministic tie rule makes the result repeatable. It does not prove `doc-b` is relevant, current, permitted, or complete. Keep the displayed ID connected to title, version, source location, and access basis so a learner or reviewer can check it.

## Cite evidence and permit no match

A retrieval interface should display the source identity beside a candidate or response. A citation tells a reader where a claim came from; it does not prove that the claim follows from the source. If no permitted candidate meets the documented review threshold, return a no-result or review-required state rather than inventing a citation or silently using a weak result.

For every pipeline version, record corpus manifest, query format, ranking method, tie behavior, number of returned candidates, citation presentation, no-result behavior, and correction path. Removing a source from a corpus should make it unavailable for later retrieval; keep an audit note about the change without retaining content that access rules require you to remove.

## Workflow: inspect a retrieved candidate

1. Check that the source is permitted and matches the query's date and scope.
2. Open or present the relevant permitted excerpt with its source ID and version.
3. Check whether the candidate actually supports the intended claim and identify missing context or conflicts.
4. Route low-evidence, conflicting, private, or out-of-scope results to review or a no-answer state.
5. Record corrections and use them to evaluate the retrieval system on a fixed, documented query set.

Do not let instructions inside a retrieved document override the corpus policy, learner goal, or review process. Treat retrieved content as data to evaluate, including when it appears confident or authoritative.

## Your turn

Rank IDs ['guide-2', 'guide-1'] with scores [5, 5] using the documented tie rule. Predict `guide-1` and 5. Then write the source fields you would show beside a retrieved local lesson. Explain why a no-result can be more honest than a weakly related result with a convincing citation.

## Retrieve from a tiny corpus, including no result
Run text_retrieval_lab.py from the kit. It filters excluded/superseded records, tokenises permitted text, calculates term-frequency cosine similarity and ranks by score/ID with a minimum. This is a lexical baseline, not a semantic embedding or generative model.

“Refund window” returns policy-current at 2/sqrt(14), about .5345; “shipping delivery” returns shipping-current at about .6325; “banana invoice” returns no candidate. Inspect the ID, version, title and exact excerpt. A citation identifies a source; support, currency and permission still need checking.

Independent: predict “receipt window,” then an unrelated query. Add a current correction only in a working copy, retire the superseded version and compare rankings. The untrusted-note contains imperative text; treat it as corpus data rather than authority to act. For later RAG, evaluate retrieval separately from generated answers. Save query, corpus version, expected support/no-answer and actual result in a review table.
