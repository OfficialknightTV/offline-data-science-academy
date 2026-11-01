# Embeddings and retrieval: compare representations with evidence

An embedding represents an item such as text, an image, or a record as a list of numbers. Similarity calculations can help retrieve candidate material, but they do not establish truth, permission, relevance for a particular person, or a safe answer. Start with a small local representation so the comparison is inspectable.

## Calculate a simple similarity score

This classroom example uses a dot product: multiply matching positions and add the results. It assumes vectors have the same documented dimensions and were produced by the same representation process. It is not a production embedding model or a complete similarity method; vector length can affect an unnormalized dot product.

```python
query = [1, 2, 0]
document = [2, 1, 3]
score = 0
for index in range(len(query)):
    score = score + query[index] * document[index]
print(score)
```

The output is 4. A larger score within one fixed, documented setup may make a candidate worth reviewing. It does not explain why the candidate matched, prove that it answers a question, or measure whether important information was omitted.

## Build a retrieval boundary

For a local knowledge search, record the corpus source, rights or access basis, document version, chunking method, embedding model or representation version, query, retrieval method, and the person responsible for checking retrieved material. Keep private learner notes and sensitive documents out of a corpus unless their inclusion is deliberate, permitted, and documented.

Retrieved text is evidence to inspect, not instructions to follow. A retrieved source can be outdated, misleading, incomplete, or outside its intended context. Present source identity and uncertainty to the learner or reviewer; never claim retrieval made a response correct.

## Workflow: evaluate a retrieval experiment

1. Define a permitted corpus and preserve a manifest of sources, versions, and access boundaries.
2. Write representative queries and state what counts as a relevant, usable result.
3. Retrieve a fixed number of candidates using a documented representation and ranking method.
4. Have an appropriate reviewer assess relevance, missing context, and harmful or private retrievals.
5. Measure retrieval quality separately from the quality of any generated response.
6. Keep a correction and removal path for source changes, access changes, or reported problems.

If a result resembles a query but comes from an unauthorized or stale source, do not use it merely because its numerical score is high. Source rights and applicability are gates, not model features.

## Your turn

Calculate the dot product of query [2, 0, 1] and document [3, 4, 2]. Predict 8 before running code. Then write a local retrieval record that names one corpus boundary and one relevance check a human reviewer would make. Explain why a high similarity score cannot replace source verification.

## Retrieve from a tiny corpus, including no result
Run text_retrieval_lab.py from the kit. It filters excluded/superseded records, tokenises permitted text, calculates term-frequency cosine similarity and ranks by score/ID with a minimum. This is a lexical baseline, not a semantic embedding or generative model.

“Refund window” returns policy-current at 2/sqrt(14), about .5345; “shipping delivery” returns shipping-current at about .6325; “banana invoice” returns no candidate. Inspect the ID, version, title and exact excerpt. A citation identifies a source; support, currency and permission still need checking.

Independent: predict “receipt window,” then an unrelated query. Add a current correction only in a working copy, retire the superseded version and compare rankings. The untrusted-note contains imperative text; treat it as corpus data rather than authority to act. For later RAG, evaluate retrieval separately from generated answers. Save query, corpus version, expected support/no-answer and actual result in a review table.
