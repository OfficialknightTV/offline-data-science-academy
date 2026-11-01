# A working demonstration is the beginning of operating a system

## Define the service and its limits
Deployment makes a system available in an environment with real users, credentials, data and failure consequences. A notebook that works once does not establish service reliability. Describe the input contract, intended users, permitted actions, dependencies, data retention, output checks and human-review boundary. Identify who owns an incident and how the system can be stopped or rolled back.

Start with a small staged environment and synthetic data. Preserve the last working version. Verify the deployed artifact, configuration and user interaction at the actual URL or interface. Endpoint health alone does not prove account permissions, data access, persistence or the final user workflow. An external deployment may require a hosting account and costs; the Academy does not deploy a learner's model automatically.

## Release evaluation
Keep a versioned set of representative cases including edge cases, missing information, conflicting sources and attempted boundary violations. Define acceptance criteria before seeing results. Separate factual support, task usefulness, critical action compliance, latency and cost. Report failed cases and the limits of the sample. A single average score can hide an unacceptable action failure.

Compare the candidate with a simple baseline. For a summary assistant, a baseline might be an extractive template plus human review. Use held-out cases and inspect actual sources. Record who reviewed the results and whether a judgement was self-attested. The Academy's certificate records completion evidence and rubric review; it does not certify externally demonstrated professional skill from reading or quizzes alone.

## Worked cost calculation
Assume illustrative rates of 2 units per million input tokens and 8 units per million output tokens. One request uses 5,000 input and 1,000 output tokens. Estimated model cost is (5,000/1,000,000)×2 + (1,000/1,000,000)×8 = .018 units. One hundred such requests cost 1.8 units before storage, retrieval, hosting, retries, tools, support and tax. These are fictional rates for arithmetic, not current provider pricing.

If 10% of requests repeat the same token usage because of retries, the model component rises to 1.98 units for the hundred-request workload. Real retries can have different sizes, and charging rules depend on the provider. Measure actual usage and current official rates. A low per-call rate can still become expensive through long contexts, large outputs, repeated tools or uncontrolled loops.

```
input_tokens = 5000
output_tokens = 1000
cost = input_tokens / 1000000 * 2 + output_tokens / 1000000 * 8
print(round(cost, 3))
print(round(cost * 100, 2))
```

Expected output is `0.018` then `1.8`. A cost budget should include a maximum work/step limit and a response when the budget is exhausted, rather than hoping the model stops.

## Monitor what matters
Track service errors, timeouts, latency percentiles, tool failures, usage and cost. Also review task quality using representative samples and, when available, delayed outcomes. Input drift means the input distribution changes; performance drift means task results degrade. One does not automatically prove the other. A shift from short to long documents may increase both cost and failure rate even when the model version is unchanged.

Synthetic latency sample [1,1,2,2,10] seconds has median 2. The slow tail matters to users; five cases are far too few to establish a robust service-level claim. Choose monitoring windows and alert thresholds for the actual service. Test an alert and its escalation path; a dashboard that nobody checks is not a response plan.

## Privacy and operations
Collect only necessary data, control access, protect credentials and define retention/deletion procedures. Keep logs useful without storing secrets or unnecessary personal content. Check where each tool sends data and the current provider/organisation controls. A local interface can still call a cloud model; a cloud-hosted app can still expose data through a connector. Trace the data path rather than relying on a label such as 'private AI'.

Version prompts, models, retrieval indexes and configuration alongside code. Test upgrades against saved cases. For an incident, contain the effect, preserve relevant evidence, identify the affected version/data, repair and verify, then decide whether to resume or roll back. A rollback plan needs the previous artifact and compatible data handling, not merely a sentence saying rollback is possible.

## Final portfolio and honest review
Your AI portfolio includes a tested prompt/context profile, a research/everyday/business decision record, a service proposal and delivery plan, a digital-product package and distribution plan, a bounded assistant design and a technical calculation/evaluation record. Label synthetic or hypothetical evidence. Include common failures, limitations, next tests and a revision history. Use the recorded rubric; self-review is clearly identified.

## Common mistakes
Shipping directly from a demo, measuring only uptime, ignoring review labour and tool costs, logging private inputs without a purpose, upgrading prompts without regression cases, and claiming production expertise from a simulated portfolio.

## Your turn
Write a release checklist and rollback plan for the Hall B notice assistant. Include a cost estimate using stated assumptions, two quality metrics, one critical failure, a monitoring sample and a privacy/data-flow table. Complete the portfolio and record its rubric review. Actual hosting, model training, customers and earnings are not completion requirements; your written evidence must accurately describe what you did and what remains unverified.

## References
Official provider documentation and scikit-learn evaluation references are in the research register. Current prices and data policies must be checked before external use. The cost assumptions, latency sample and notice service are original MBANI classroom examples.

## Source register and next practice

- scikit-learn project: https://scikit-learn.org/stable/getting_started.html
- OpenAI: https://developers.openai.com/api/docs/guides/tools-connectors-mcp

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Inspect actual stage and release artifacts
Inspect the kit's release-worked raw, accepted, rejected and manifest files before running release_lab.py. Compare identity sets and disjointness as well as totals, units and source hash. Four raw IDs reconcile to three accepted and one rejected.

Six simulated monitor rows contain five observed outcomes and one missing outcome. Observed MAE is .4; nearest-rank P95 latency is 140 ms. Neither tiny-sample result establishes sustained reliability. A passed mechanical check yields evidence-ready-for-review, not human approval or deployment.

Independent: diagnose the source-m/model-km conflict. In the difficult case, counts balance while accepted L2 repeats and L3 disappears. Cite exact IDs and source-backed repairs. Write an incident record with trigger, affected scope, evidence, containment, previous version, decision owner and rollback verification. Every action here is simulated; the Academy changes no external service.
