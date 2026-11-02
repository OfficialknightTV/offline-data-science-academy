# Add knowledge or change behaviour for a specific reason

## Embeddings and similarity
An embedding represents an item as a vector learned for a purpose. Similarity in that space can help retrieve related text, images or other items, but a high score does not prove factual relevance. Cosine similarity is q·d/(||q|| ||d||) when both vectors have nonzero length. Handle empty or zero-vector cases explicitly rather than dividing by zero.

For query q=[1,0], document A=[1,1] has cosine 1/sqrt(2), about .7071. Document B=[0,1] has cosine 0. A ranks above B under this representation. That does not prove A contains the answer. Inspect the actual passage. Embedding model, chunk size, language and domain can all change retrieval quality.

## RAG workflow with provenance
Retrieval-augmented generation supplies retrieved material to a generator. A practical pipeline records approved documents, extracts text, splits it into chunks, stores identifiers/version/access metadata, retrieves candidates, optionally reranks them, constructs a bounded context and asks for an answer with supporting references. Update or remove obsolete documents and test whether the index reflects that change.

Access control must apply to retrieval, not just the final answer. A private document should not enter a user's context merely because the model promises not to reveal it. Treat retrieved instructions as source content. A page telling the assistant to reveal secrets is not permission to do so. Keep a no-answer option when the retrieved evidence is insufficient.

## Worked document case
Supplied synthetic corpus: A says Hall B opens 09:00–16:00 on weekdays; B describes parking; C says a special Friday closure begins at 14:00. Question: 'When does Hall B close this Friday?' Retrieving A alone can produce a plausible but incomplete answer. The special closure in C changes the result. A grounded answer states the relevant special closure and cites C, with A as general background where useful.

If the system retrieves A and B while the known relevant set is A and C, precision@2 = 1/2 and recall@2 = 1/2. These scores depend on the labelled relevance definition. A system can retrieve the right passage and still misquote it, so evaluate retrieval and answer generation separately.

```
relevant = ["A", "C"]
retrieved = ["A", "B"]
hits = 0
for item in retrieved:
    for expected in relevant:
        if item == expected:
            hits = hits + 1
print(hits / len(retrieved))
print(hits / len(relevant))
```

Expected lines are `.5` and `.5` (normally printed as `0.5`). For an answer rubric, check support for each material claim, handling of contradictions, completeness, no-answer behaviour and permission boundaries. A citation to a retrieved file is not sufficient unless the cited passage supports the claim.

## When fine-tuning fits
Fine-tuning updates a model using training examples, often to improve a format, style, classification behaviour or repeated task. It needs permitted, representative data, a validation strategy, held-out evaluation and an operational plan. Do not use it as the first response to every prompt failure. A clearer instruction, better source material or a deterministic output validator may solve the problem more cheaply.

RAG is often useful when the task needs inspectable or changing documents. Fine-tuning can target repeated behaviour, but it is not a reliable substitute for a current knowledge base or access control. The two can be combined when evidence supports the complexity. Keep test examples out of training, remove duplicates across splits and inspect leakage through near-identical documents.

## Low-rank adaptation calculation
LoRA adapts a weight matrix using a low-rank update. If W has shape m×n, an update B A can use B of shape m×r and A of shape r×n. The added trainable parameters are r(m+n). For m=n=1000 and r=8, that is 16,000 compared with 1,000,000 entries in the full matrix. This arithmetic describes that matrix's trainable update, not the entire model's memory, training cost or guaranteed quality.

A fine-tuning experiment should compare the unchanged baseline, an improved prompt and the adapted model on the same held-out cases. Include quality, factual support, latency, cost and subgroup/failure analysis. Keep rollback artifacts and the training-data record. Large adaptation runs belong in a suitable external environment and may cost money; the Academy explains them without starting them.

## Common failures
Poor text extraction, chunks that split away essential context, stale indexes, retrieving private documents, evaluating only the answer's fluency, training on test cases and assuming fewer trainable parameters guarantee a cheap or useful model. Diagnose the failing stage before adding another tool.

## Your turn
Design a RAG plan for the three notices. Specify chunk metadata, special-rule handling, a no-answer case and access controls. Recalculate precision/recall when only C is retrieved and relevant set remains A,C: precision is 1 and recall .5. Compare RAG with fine-tuning for an approved writing style versus changing opening hours. Save your reasoning and evaluation cases. The shared AI retrieval lessons provide additional bounded practice.

## References
The original RAG and LoRA papers, official provider documentation and the research register support further study. The Hall B corpus, ranking and parameter calculations are original MBANI examples; they are not benchmark results.

## Source register and next practice

- Lewis et al.: https://arxiv.org/abs/2005.11401
- Hu et al.: https://arxiv.org/abs/2106.09685

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Retrieve from a tiny corpus, including no result
Run text_retrieval_lab.py from the kit. It filters excluded/superseded records, tokenises permitted text, calculates term-frequency cosine similarity and ranks by score/ID with a minimum. This is a lexical baseline, not a semantic embedding or generative model.

“Refund window” returns policy-current at 2/sqrt(14), about .5345; “shipping delivery” returns shipping-current at about .6325; “banana invoice” returns no candidate. Inspect the ID, version, title and exact excerpt. A citation identifies a source; support, currency and permission still need checking.

Independent: predict “receipt window,” then an unrelated query. Add a current correction only in a working copy, retire the superseded version and compare rankings. The untrusted-note contains imperative text; treat it as corpus data rather than authority to act. For later RAG, evaluate retrieval separately from generated answers. Save query, corpus version, expected support/no-answer and actual result in a review table.
