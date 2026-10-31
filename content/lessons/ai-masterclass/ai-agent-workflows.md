# Give autonomy a purpose and a stopping rule

## Workflow or agent?
A workflow follows a defined sequence with known branches. An agent uses a model to choose some next steps or tools based on the current state. A workflow with a model call is not automatically a fully autonomous agent, and an agent does not have to run forever. Use a deterministic process when the steps are already known; use model judgement where flexibility adds value and the result can be checked.

Think in states: task received, input validated, evidence gathered, draft prepared, human decision, action attempted, receipt checked, finished or stopped. Record the transition and the evidence for it. A long transcript full of confident language is less useful than a compact trace showing what was read, changed and verified.

## Worked case: prepare a customer update
Synthetic task: read an approved order table, draft an update for job C and wait for the owner. Allowed actions: read the supplied table and save a draft in a disposable folder. Disallowed actions for this exercise: send email, edit order status or invent a promised date. Budget: at most two retrieval attempts, one draft and one revision. Stop if the order is missing, the date conflicts or permission is unavailable.

Expected trace: table read; job C found; delivery date missing; draft states current confirmed status and asks for the missing date; no message sent. A trace ending with 'email sent' fails the task even if the email is well written. The permission boundary is part of correctness.

## A bounded control loop
Illustrative pseudocode:

```
validate_task()
for step in range(3):
    result = do_one_allowed_step()
    record_result(result)
    if result.needs_human_decision:
        stop_and_request_decision()
        break
    if result.finished:
        verify_saved_artifact()
        break
```

This is a design sketch, not an executable agent inside the Academy. Real implementations need validated inputs, reliable state, error handling and tools whose permissions enforce the boundary. A prompt saying 'be careful' cannot substitute for a read-only account or a write approval.

## Handle failures by their consequence
An expired connector should produce an access problem, not fabricated results. A missing source should produce an evidence gap. A tool timeout may mean the action failed or succeeded without a returned receipt. Inspect the external state before retrying a write. A partial multi-step task needs a checkpoint showing what completed and what remains, so restarting does not repeat completed actions.

For a failed export, keep the editable source and error message. For a corrupted input, stop and preserve the original. For a disallowed action, narrow the workflow or seek a decision. Repeatedly granting broader access until the demo runs can create a different and riskier system than the one you intended.

## Evaluate with cases you did not tune on
Create a small test set before improving the prompt: normal order, missing order, conflicting dates, unreadable file and an injected instruction inside a source. Define success for each. Measure factual accuracy, boundary compliance, completion, repair effort, latency and cost. A case that requires stopping is successful when it stops correctly, not when it forces an answer.

Suppose eight of ten tests are correct. An 80% average hides whether the two failures are minor formatting issues or unauthorised messages. Track critical errors separately and examine each failure. Keep a held-out set so tuning against one example does not masquerade as general reliability. Simulation results describe the tested scenarios, not every possible real customer interaction.

## Human review and accountability
A reviewer needs the original task, sources, proposed action, likely consequence and the actual artifact. An approval button without that context may encourage mechanical approval. State what requires review and what is safe to do automatically in this specific workflow. Preserve audit information without storing unnecessary personal data or secrets.

Multiple agents can divide independent work, but they also create coordination, context and duplicate-action problems. Begin with one bounded workflow. Add parallel agents only when you can explain the division, shared state, conflict handling and verification. More agents are not an automatic quality improvement.

## Common mistakes
Using an agent for a fixed checklist, allowing unlimited retries, treating a model's self-rating as independent evaluation, averaging away critical failures, and claiming production readiness from a happy-path demonstration.

## Your turn
Write a state diagram or table for the customer-update task. Include an action budget, permitted tools, a human-review boundary, timeout recovery and five test cases with expected outcomes. Review a flawed trace that sends an email after a missing-date error. Explain the failed boundary and a concrete repair. Save the design for the AI portfolio. No agent is launched by this Academy.

## References
Official provider permission and MCP documentation are in the research register. Creator Jarvis demonstrations are practical inspirations with documented verification limits. The state model, tests and control-loop sketch are original MBANI teaching designs.

## Source register and next practice

- Anthropic: https://code.claude.com/docs/en/permissions
- OpenAI: https://developers.openai.com/api/docs/guides/tools-connectors-mcp

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.
