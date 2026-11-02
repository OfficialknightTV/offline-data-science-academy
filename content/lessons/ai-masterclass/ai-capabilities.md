# AI foundations: work with a fallible assistant

## What you are learning
AI is a broad field. A classifier predicts a label; a forecasting model predicts a future quantity; a generative model produces text, images, audio or code. A conversational assistant combines a model with a product interface and sometimes search, files, memory or tools. These are different components. An assistant can describe an action without performing it. Look for the actual saved artifact or tool receipt.

A language model estimates likely continuations from patterns learned during training and the context supplied now. Training is not the same as a live database lookup. A fluent answer may combine real facts with an invented date, source or calculation. Useful reasoning can still contain mistakes. Treat confidence in the wording separately from confidence in the evidence.

## Workflow: start with a bounded outcome
1. Name one deliverable and its audience. For example: a five-line summary of a supplied notice for a neighbour.
2. Supply the relevant input. Remove account numbers, private addresses and information that the task does not need.
3. Define the check: every deadline must match the notice; absent details must remain unknown.
4. Ask for a draft. Read it against the input before using it.
5. Record corrections. Decide whether the task was worth repeating with AI.

A task with a clear check is easier to delegate than an open request such as 'manage my life'. Start small, learn the failure pattern, and widen the scope only when you can inspect the result.

## Worked example: a deliberately incomplete notice
Classroom input: 'Community library closes at 16:00 on Friday for maintenance. Saturday hours will be announced later.' No calendar date, reopening time or contact number is supplied.

Original MBANI prompt:

```
Goal: Explain this notice in three bullets for library visitors.
Input: Community library closes at 16:00 on Friday for maintenance.
Saturday hours will be announced later.
Constraints: Use only this input. Do not infer a calendar date or Saturday time.
Output: Three bullets, then a list of details still unknown.
Check: Compare every time and date with the supplied notice.
```

Expected result: Friday closing at 16:00; maintenance as the reason; Saturday schedule pending. Unknowns include the calendar date and Saturday hours. A response saying 'reopens Saturday at 09:00' fails, even if its tone is helpful. Ask the assistant to remove the unsupported claim, then recheck yourself.

## Know which component failed
If the notice was cut off, the input is incomplete. If the full notice was present but the answer invented a time, the generated answer failed. If search found an old notice, source selection failed. If a correct draft was sent to the wrong people, the action workflow failed. 'AI made a mistake' is too broad to guide repair; identify the component and the check it needs.

Use a plain four-column evidence log: claim, supporting input, uncertainty, action needed. 'No supporting input' is a valid entry. Asking another model can expose disagreements but does not create independent evidence.

## Common mistakes
- Assuming a paid model cannot invent facts. Payment does not replace checking.
- Asking for confident wording when the evidence is weak.
- Treating an image, polished chart or apparent citation as proof.
- Uploading every personal document when a short redacted extract would do.
- Believing a chat message saying 'saved' without opening the saved file.

## Your turn: independent practice
Use this supplied input: 'A club has 12 registered members. Nine replied to a survey. Six respondents prefer Saturday.' Write a prompt for a factual two-sentence summary. Identify the denominator for the Saturday preference: six of nine respondents, not six of all twelve members as an established population preference. Write one flawed output and explain its unsupported inference.

Save your prompt and critique in Notes. The linked knowledge tasks check the factual distinction; your written reasoning is reviewed later with the portfolio rubric. You need no AI account to analyse this classroom case. Optional use in an external chat may help compare responses, but do not paste private information.

## References
See the research register for Microsoft Generative AI for Beginners and official product documentation. These references support terminology; the notice and membership cases are original synthetic MBANI examples.

## Source register and next practice

- Microsoft: https://github.com/microsoft/generative-ai-for-beginners
- OpenAI: https://learn.chatgpt.com/docs/prompting

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.


## A conversation to inspect, repair and retest
Open More → Resources → Offline practice kit and read case 1 in examples/ai-conversation-cases.md. It supplies concrete inputs, a flawed response, a reviewer diagnosis, a better next message and a changed independent task. These are original written classroom dialogues, not measured outputs of a named AI product.

Before reading the repair, identify the unsupported claim or missing decision. Draft your own correction, then use Prompt workshop fields for goal, context, inputs, constraints, output and checks. Save the conversation, actual/simulated status, rubric and revision in Notes. Test a changed input or fresh conversation rather than judging the prompt by how confident it sounds. The service and product cases each require a usable artifact and cold-folder handoff; sales or earnings are not completion requirements.
