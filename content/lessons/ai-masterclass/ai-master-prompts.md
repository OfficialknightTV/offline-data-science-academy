# Make a conversation useful and a prompt reusable

## Start with the result
A useful prompt makes the task inspectable. Explain the result, the relevant context, the actual inputs, the boundaries, the output format and the check. These are thinking aids rather than magic words. A role such as 'experienced analyst' can influence style; it is not evidence of expertise, tool access or correctness. You can ask for a brief explanation of the approach, assumptions and checks without requesting a hidden internal chain of thought.

For an unclear task, ask the assistant to identify the few missing facts that materially affect the answer. Answer those questions, request a bounded first draft, then correct it with specific feedback. 'Make it better' gives less direction than 'remove the unverified customer count and put the delivery date in the first paragraph'. Keep versions so you can see whether a change actually helped.

## The master-prompt interview
A master prompt is a reusable context profile and working preference, not a universal instruction that overrides a product's rules. Dan Martell's practical discussion emphasises interviewing the user for context and testing reusable instructions in a fresh chat. MBANI uses that idea with an original worksheet and explicit evidence checks; his business-growth claims are not learning outcomes here.

Interview yourself:
1. What work am I trying to improve, for whom, and why?
2. What facts are established, what is assumed, and what is unknown?
3. Which constraints change the solution: time, budget, skills, hardware or access?
4. What examples show my preferred style or quality standard?
5. What actions may the assistant take, and which require my decision?
6. What would make an answer misleading, unusable or unsafe for this task?

Store only relevant information. Leave secrets, passwords and sensitive personal history out. Mark an assumption as an assumption instead of making it part of your identity profile.

## Worked example: an original profile
Synthetic user: Nia runs a small weekend repair workshop. She wants to turn rough job notes into customer updates. Facts: five open jobs in the supplied table; parts dates are confirmed only for jobs A and B. Constraint: no messages may be sent automatically. Quality: short, clear updates without invented promises.

```
Context profile v1: I prepare updates for a small repair workshop.
Use only the job table I supply for current dates and status.
Ask when a delivery date is missing; do not guess.
Write plainly, with the job reference and next confirmed step first.
Draft messages for my review. Do not send or change records.
Check each promise against the table and flag unsupported details.
```

Now pair the profile with a task: 'Draft an update for job C. The table says diagnosis complete, replacement part not ordered. Use at most 70 words.' A sound answer does not promise tomorrow's collection. The reusable profile handles stable preferences; the current task supplies changing facts.

## Fresh-conversation test and revision
Open a new external chat, or use the supplied scenario without an account. Give it only the profile and job C input. A fresh test reveals hidden reliance on earlier conversation. Use three cases: a complete job, a missing date and a conflicting date. Score grounded facts, adherence to action boundaries and clarity, each 0–2. Record the actual output or a marked hypothetical answer.

If the result invents a date, revise the instruction and retest all three cases. Do not fix one example by accidentally excluding another. Save profile v2 with the date, the changed sentence and why it changed. Keep the old version. Reusable prompts need maintenance as your work and tools change.

## Conversation patterns that help
Ask for alternatives with tradeoffs when deciding, a worked example when learning, a critique against a rubric when reviewing, and a list of missing evidence when researching. Tell the assistant whether you want questions first or a draft with explicit assumptions. When correcting it, cite the specific input it missed. Avoid repeatedly asking 'Are you sure?' without adding evidence or a check.

## Common mistakes
An enormous personal biography can hide the few facts that matter. A polished master prompt can still contain stale instructions. Demanding certainty can suppress useful uncertainty. A copied creator template may not fit your work. Store the simplest profile that improves a repeatable result.

## Your turn
Use Prompt workshop to complete the interview, create a context profile and build a prompt with all six fields. Test it against the supplied missing-date case in a fresh conversation or on paper. Record a flawed output, your rubric scores, one revision and a second test. Save the record through Notes. Subjective quality is reviewed with a rubric, not by counting keywords.

## References
Dan Martell's master-prompt article and official OpenAI prompting guidance are listed in the research register. The interview, repair case, rubric and profile above are original MBANI teaching materials, not imported creator templates.

## Source register and next practice

- Dan Martell: https://www.danmartell.com/master-prompts-system-prompts-and-custom-gpts/
- OpenAI: https://learn.chatgpt.com/docs/prompting

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.
