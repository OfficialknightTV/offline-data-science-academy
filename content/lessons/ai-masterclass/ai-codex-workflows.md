# Collaborate with a coding assistant

## A coding task needs an environment
Codex can help explore a permitted codebase, implement changes and use development tools in its configured environment. Access, execution, network and approval settings depend on the surface and organisation. An assistant in a plain chat may only draft code; an integrated coding tool may edit real files. Confirm the working folder, allowed actions and available tools before relying on it.

This Academy teaches the workflow. It does not install Codex or run an external agent. You can complete the written case with the supplied code and patch. If you choose external practice, use the setup guide, an account with appropriate access and a disposable project. Preserve existing work before editing. A subscription, API entitlement or tool approval should be checked in current official documentation rather than assumed from a video.

## Prepare a concrete brief
State the problem with a reproducible input and expected result. Include the relevant files, the project's conventions, what must remain unchanged and the checks that will demonstrate success. Ask the assistant to inspect before changing. Project instructions should record useful repository-specific facts, not a long collection of generic demands.

Original brief:

```
In this disposable project, receipt_total([2, 3, 4]) returns 4 instead of 9.
Read receipt.py and its caller. Preserve the function's public name and input type.
Make the smallest complete fix and add meaningful checks for an empty list
and multiple items. Show the diff and report the actual commands/results.
Do not publish, install dependencies or touch files outside this project.
```

## Worked debugging case
Supplied code:

```
def receipt_total(amounts):
    total = 0
    for amount in amounts:
        total = amount
    return total
```

The loop replaces the total rather than accumulating it. A proposed fix is `total = total + amount`, or the clearer `return sum(amounts)` if that matches the existing input contract. Expected results: [2, 3, 4] gives 9; [] gives 0; [5] gives 5. Check the caller's expectations before adding rounding, strings, taxes or unrelated features. A fix that changes the input type can break another part of the application.

Annotated local verification, shown as teaching code:

```
assert receipt_total([2, 3, 4]) == 9  # catches the original bug
assert receipt_total([]) == 0        # checks the empty-input boundary
assert receipt_total([5]) == 5       # preserves the one-item behaviour
```

These checks are meaningful because they fail or protect relevant behaviours. A test that merely repeats the implementation can preserve the same mistake. Running only the new test does not prove that the entire app still works; use the project's appropriate broader checks and interact with the changed feature.

## Review the work, not the narration
Inspect the diff for unrelated edits, deleted content, changed dependencies, secrets and altered public behaviour. Read actual command output and exit status. 'Tests should pass' differs from 'tests passed with this result'. A screenshot can show layout but cannot prove persistence. Close and reopen a saved artifact or use the relevant user interaction to verify it.

Separate states: authored source, locally tested change, committed history, pushed branch, reviewed change and deployed service. Each needs its own evidence. An assistant saying 'deployed' is not enough; open the correct live URL, verify the version/behaviour and check preserved data. For a reversible local bug fix, review and test the result before deciding whether to publish it externally.

## Use context deliberately
Show a nearby implementation and explain which conventions to preserve. Include current documentation for unfamiliar libraries and the smallest useful reproduction. Cole Medin's context-engineering examples are a practical source for assembling requirements, examples and validation material; their promotional reliability claims are not a guarantee. A context pack should make verification easier, not simply increase the amount of text.

When the assistant gets stuck, narrow the reproduction and inspect the specific error. Repeatedly asking it to 'try harder' can produce unrelated changes. Record what was attempted, what failed and what would resolve the uncertainty. Keep your own working checkpoint.

## Common mistakes
Letting an assistant guess the repository, approving a vague rewrite, trusting test claims without results, accepting silent dependency growth, and confusing a GitHub push with a live deployment. More autonomy is useful only when the task boundaries and verification are clear.

## Your turn
Write a brief for the receipt bug. Review two hypothetical patches: one changes only accumulation; another rewrites the application and adds a large framework. Explain your choice using the public contract and checks. Produce a change record containing reproduction, proposed diff, expected outputs and what remains unverified. Save it in Notes. Optional external implementation happens in a disposable folder; no paid account is required for the written case.

## References
Official OpenAI quickstart/prompting documentation and Cole Medin's public repository are in the research register. The receipt example and review exercise are original MBANI material.

## Source register and next practice

- OpenAI: https://learn.chatgpt.com/docs/prompting
- OpenAI: https://learn.chatgpt.com/docs/quickstart
- Cole Medin: https://github.com/coleam00/context-engineering-intro

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Complete disposable starter
Copy this original fixture into assistant_starter.py in a new folder. It includes the deliberate receipt bug and two bounded examples for subsequent modules. Run externally with `python assistant_starter.py` or your verified interpreter. It uses only the standard library and makes no AI calls. The written route can inspect it and propose a fix without installing any tool.

```python
"""Disposable typed assistant simulation. No live API, mail, voice or credentials."""
from datetime import date
def receipt_total(amounts):
    total=0
    for amount in amounts:
        total=amount  # Deliberate learner bug: accumulation is missing.
    return total
def daily_brief(tasks,today):
    cutoff=date.fromisoformat(today)
    due=[]
    for task in tasks:
        if set(task)!={"title","due"} or not isinstance(task["title"],str):
            raise ValueError("Expected title and due fields.")
        when=date.fromisoformat(task["due"])
        if when<=cutoff:
            due.append(task["title"])
    return sorted(due)
def simulate_create(request,records):
    if set(request)!={"idempotency_key","title"}:
        return {"status":400,"error":"Unexpected fields"}
    key=request["idempotency_key"]
    if not isinstance(key,str) or not key or not isinstance(request["title"],str):
        return {"status":400,"error":"Invalid input"}
    if key in records:
        if records[key]["title"]!=request["title"]:
            return {"status":409,"error":"Key reused for a different request"}
        return {"status":200,"record":records[key],"replayed":True}
    records[key]={"id":len(records)+1,"title":request["title"]}
    return {"status":201,"record":records[key],"replayed":False}
def run():
    print("receipt_bug",receipt_total([2,3,4]),"expected",9)
    tasks=[{"title":"Prepare brief","due":"2026-01-02"},{"title":"Future task","due":"2026-01-04"}]
    print("daily_brief",daily_brief(tasks,"2026-01-03"))
    records={}
    request={"idempotency_key":"practice-1","title":"Draft only"}
    first=simulate_create(request,records)
    replay=simulate_create(request,records)
    conflict=simulate_create({**request,"title":"Different"},records)
    print("request_statuses",first["status"],replay["status"],conflict["status"],"records",len(records))
if __name__=="__main__":
    run()

```
Expected output:
```text
receipt_bug 4 expected 9
daily_brief ['Prepare brief']
request_statuses 201 200 409 records 1
```

## Repair and independently check
Ask a permitted coding tool to inspect the starter, fix only receipt_total, preserve its input/return contract and check [2,3,4]→9, []→0, [5]→5 and [−2,5]→3. You can also edit manually. The corrected loop accumulates total=total+amount; return sum(amounts) is another valid implementation. After repair the first line should show 9 expected 9; all other lines should be unchanged.

Inspect the diff and run both the new checks and starter. Explain why a one-item test misses the original bug. Record whether you executed code, reviewed a proposal only, or used an assistant. A written patch review is not a tested deployment.
