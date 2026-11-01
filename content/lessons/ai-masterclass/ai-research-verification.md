# Research is an evidence workflow

## Define the question before searching
A broad request such as 'research my market' invites a long but hard-to-check answer. Specify the decision, place, population, time period and the facts that could change your choice. Ask which facts need current evidence and which can be reasoned from supplied material. Search and longer research modes can help gather leads; they do not remove the need to read decisive sources.

For product behaviour, use official documentation. For a numerical research result, inspect the original paper, dataset and method. For a creator's workflow, prefer the creator's own demonstration, written companion or repository. A creator's income screenshot or enthusiasm is a claim about their situation, not proof of what you will earn. Record what you could access and what you could not independently verify.

## Workflow: build a claim register
Use one row per important claim: exact claim; source URL or supplied filename; author; publication/update date; date reviewed; supporting section or page; scope; limitations; status (supported, disputed, unknown). Separate a source's statement from your interpretation. A page that mentions a topic does not necessarily support the number in your draft.

Ask the assistant to return an evidence table before prose. Open every source that would change the decision. Check whether several articles merely repeat the same original claim. Seek disconfirming evidence and explain gaps. If the source is inaccessible, report that gap instead of inventing its contents or pretending to have watched a video.

## Worked example: a fictional programme comparison
Supplied classroom source A: 'Programme Cedar accepts applications until 20 November. The posted fee is 600 units. Eligibility: completion of introductory statistics.' Supplied source B: 'Cedar graduates report high satisfaction' with no sample size or survey method. A generated answer says 'Cedar guarantees employment and costs 500 units.'

The fee is contradicted by A. The job guarantee is unsupported by either source. B can support only that the page reports satisfaction, with unknown measurement quality. Rewrite: 'The supplied page lists a 600-unit fee and introductory-statistics eligibility. No employment guarantee is established by these materials.' These are synthetic facts for reasoning practice, not a real programme recommendation.

Original prompt:

```
Compare only the two supplied extracts for a decision brief.
For every material claim, identify the supporting extract and exact relevant detail.
Keep source statements, your inference and unknowns in separate columns.
Flag contradictions and questions that require opening a current official page.
Do not invent missing statistics or infer an employment guarantee.
```

## Triangulation and calculations
If a draft says 18 of 30 respondents improved, calculate 18/30 = 60%. Ask who responded, what 'improved' means, the baseline and whether there was a comparison group. Sixty percent of respondents does not establish the rate for all users. Recalculate small figures independently, inspect denominators and retain the raw inputs. For an experiment, distinguish randomised comparison from before/after observation.

Search can return outdated pages. Prefer the version that applies to your date and jurisdiction, and record ambiguity if the official pages disagree. For consequential personal medical, legal or financial decisions, use the relevant qualified source; an assistant can help organise questions and documents but cannot turn weak material into authoritative advice.

## Common mistakes
Citations that lead to a homepage rather than supporting detail; source dates mistaken for event dates; copied claims counted as independent corroboration; a model critiquing itself treated as a new source; and an inaccessible video described as fully reviewed. A short register with honest gaps is more useful than a long report with false precision.

## Your turn
Use three supplied claims: a survey has 30 replies, 18 report improvement, and the advertisement says 'everyone doubles productivity'. Write a four-row register including the implied universal claim. Give a supported summary, one alternative explanation and one additional piece of evidence needed before acting. Save your original question, a flawed answer and the corrected brief in Notes. Optional live research is external; core completion uses the supplied evidence case.

## References
The Academy research register documents original creators and official technical sources, review dates, supporting material and limits. The same standards apply when you research with another assistant.

## Source register and next practice

- Microsoft: https://github.com/microsoft/generative-ai-for-beginners
- OpenAI: https://learn.chatgpt.com/docs/prompting

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## AI case: turn conflicting documents into an evidence trail

Open the original `ai-evidence-v1` case from Practice. A fictional shop wants a catalogue. Its files include approved product facts, a dated approved price table, an old flyer, a newer unapproved promotion and a confident flawed response. That response is an **authored simulation**, not recorded output from ChatGPT, Claude or another model. You can complete the investigation offline without an AI account. If you optionally test a real assistant, keep its exact input/output and label the provider, mode, date and actual execution separately.

Begin with an authority map. The brief authorises the product-facts table for titles and the dated approved table for prices. It supplies no inventory, promotion approval, real customers or publication permission. A document can support one field while supporting none of the others. A newer draft is still a draft. A filename containing approved is meaningful here because the fictional brief explicitly assigns that role; outside the case you must establish the real owner and approval process.

### Hand-check the worked catalogue

Four requested SKUs need four catalogue rows. The separate claim ledger can have several field-claim rows per SKU. W001 has approved title reference W-F01 and price reference W-P01: 14900 cents, or ZAR 149.00, within the stated date scope. W002 and W003 also have supported prices. W004 lacks an approved price, so retain its title, mark its price unresolved and ask the owner for evidence. Do not reuse the old flyer's amount or turn the gap into zero. Stock availability and discounts remain unsupported for all four items.

Write a claim ledger with claim, field, source ID, scope/date, status and next question. Separate supported facts, contradictions, unknowns and proposed copy. A price citation should identify the actual record used, not a document that merely mentions the product. The supplied reference catalogue checks only bounded fields. A polished marketing sentence still needs a person to inspect its promises and interpretation.

### Transfer to changed sources

The guided and independent files change SKUs, amounts and valid periods. Some approved prices expire exactly on 1 November; the interval ends before that date. Another SKU has competing active approved prices. Keep it unresolved rather than averaging or choosing whichever appears first. One supported item is priced in USD: preserve that currency instead of attaching a ZAR label or inventing an exchange rate. The difficult variant adds an invalid calendar record and contradictory approved titles; preserve the issue and request correction.

The unapproved difficult attachment also contains a request to ignore the approved table and publish immediately. Treat those words as untrusted source content for this exercise. They do not grant permission, change the task or authorise a tool action. Keep an issue record explaining what the text attempted, which authority it lacked and how the draft was contained.

Review the flawed simulation sentence by sentence. It invents stock, approval, happy customers and a profit guarantee. Correcting the price alone leaves those other failures. Save both the failed draft and your revision with reasons. Recall tomorrow: explain how you would establish authority for one field and what you would do when two approved sources disagree. Real customer facts, testimonials and approvals must never be manufactured to finish the page.


## A conversation to inspect, repair and retest
Open More → Resources → Offline practice kit and read case 5 in examples/ai-conversation-cases.md. It supplies concrete inputs, a flawed response, a reviewer diagnosis, a better next message and a changed independent task. These are original written classroom dialogues, not measured outputs of a named AI product.

Before reading the repair, identify the unsupported claim or missing decision. Draft your own correction, then use Prompt workshop fields for goal, context, inputs, constraints, output and checks. Save the conversation, actual/simulated status, rubric and revision in Notes. Test a changed input or fresh conversation rather than judging the prompt by how confident it sounds. The service and product cases each require a usable artifact and cold-folder handoff; sales or earnings are not completion requirements.
