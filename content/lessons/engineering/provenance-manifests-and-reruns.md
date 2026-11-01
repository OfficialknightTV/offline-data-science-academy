# Provenance manifests: explain what produced an output

Provenance is the record of where an output came from and how it was produced. A small manifest can connect a source snapshot, contract version, transformation version, run identifier, counts, output identifier, and limitation. It helps someone reproduce or investigate a result; it does not prove that a source is truthful, complete, permitted, or secure.

## Build a run summary from supplied values

This classroom example checks a one-to-one pipeline run. The source had 8 input records, 6 accepted and 2 rejected records, and a published output count of 6. It prints whether the validation and publish counts agree with the documented stages.

```python
input_count = 8
accepted_count = 6
rejected_count = 2
published_count = 6
if input_count == accepted_count + rejected_count and accepted_count == published_count:
    print('manifest-ready')
else:
    print('manifest-incomplete')
```

The output is `manifest-ready`. This only checks the supplied count relationship. A manifest still needs human-readable context: source snapshot ID, input and output grain, contract and transformation versions, run time, output location, reason counts, and known limitations.

## Version the evidence, not just the code

When a source snapshot changes, create a new run record even if the code stays the same. When a transformation changes, create a new transformation version even if output counts remain equal. Record which source and rule versions produced each output so a later learner or reviewer can distinguish a new result from a revised one.

Avoid treating a file name such as `final.csv` as provenance. Names can be reused. Use a run identifier and stable source/output references where permitted. If the Academy stores learner project evidence, keep those artifacts separate from any data source manifest and respect the access boundaries of both.

## Workflow: rerun a pipeline honestly

1. Select the documented source snapshot and confirm its access and version boundary.
2. Load the contract and transformation versions used by the intended run.
3. Run validation, record accepted/rejected counts and reasons, and stop if the documented invariant fails.
4. Produce the output with its defined grain and record its identifier and count.
5. Create a manifest with source, rule, run, count, output, and limitation fields.
6. Compare the new manifest with the previous run and explain material changes before replacing a published result.

Two runs can share a count but differ in source content, exclusions, timing, or transformation. Never declare outputs equivalent from row counts alone. Conversely, a changed count can be expected after a documented source update; the manifest provides the evidence to explain it.

## Your turn

Input count is 10, accepted count is 7, rejected count is 3, and published count is 7. Predict `manifest-ready`. Then change published count to 6 and predict `manifest-incomplete`. Write a compact manifest with a source snapshot ID, contract version, transformation version, run ID, counts, output ID, and one limitation. Explain why the manifest is an audit aid rather than proof of source rights or file integrity.

## Inspect actual stage and release artifacts
Inspect the kit's release-worked raw, accepted, rejected and manifest files before running release_lab.py. Compare identity sets and disjointness as well as totals, units and source hash. Four raw IDs reconcile to three accepted and one rejected.

Six simulated monitor rows contain five observed outcomes and one missing outcome. Observed MAE is .4; nearest-rank P95 latency is 140 ms. Neither tiny-sample result establishes sustained reliability. A passed mechanical check yields evidence-ready-for-review, not human approval or deployment.

Independent: diagnose the source-m/model-km conflict. In the difficult case, counts balance while accepted L2 repeats and L3 disappears. Cite exact IDs and source-backed repairs. Write an incident record with trigger, affected scope, evidence, containment, previous version, decision owner and rollback verification. Every action here is simulated; the Academy changes no external service.
