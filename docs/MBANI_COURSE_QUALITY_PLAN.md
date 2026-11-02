# MBANI course-quality plan

**APPROVED - implementation in progress. Shop pilot released on 31 October 2026; the shared Analytics SQL investigation and AI source-review/offer workshop released on 1 November 2026; release status in DEPLOYMENT_STATUS.md.**

Build one excellent Analytics learning sequence, validate it, then apply its teaching and design standards across the existing Academy. The goal is a coherent MBANI learning experience with original explanations, cases, reasoning and feedback. More pages, effects or certificates do not establish educational quality.

Certificate design, separate course awards, the whole-Academy award and QR verification are handled by the certificate update. This plan preserves that work rather than reopening its design.

## What the current app gives us

The released Academy has 93 canonical lessons. Analytics has eight modules and 36 lessons; AI has 24 modules and 56 lessons including shared foundations. These are inventory counts, not quality ratings.

The sampled material already provides useful foundations:

- [The Analytics decision lesson](../content/lessons/analytics/analytics-decision-contract.md) explains row grain, denominators, missing evidence and the limits of six synthetic sales rows.
- [The AI business lesson](../content/lessons/ai-masterclass/ai-business-reasoning.md) uses an original bakery case, challenges automation assumptions and separates estimated savings from observed results.
- [The neural-network lesson](../content/lessons/ai-masterclass/ai-neural-cnn.md) shows a gradient calculation and a worked convolution. Its external framework example is distinguished from in-app execution.
- [The capstone catalogue](../content/capstones/catalog.json) already requires inspectable artifacts and recorded reviews. The dashboard, roadmaps, Notes and saved practice in [the frontend](../frontend/paths.js) provide a reusable learning shell.

The audit also found specific work to plan. [Spreadsheet formulas](../content/lessons/analytics/analytics-spreadsheet-formulas.md) covers references, ratios and SUMIF, but not a worked lookup despite the curriculum's lookup objective. Analytics practice is predominantly selection and short numeric answers. Its final includes easily dismissed distractors such as a chart's colour count as a metric denominator. The [Power BI walkthrough](../content/lessons/analytics/analytics-powerbi-walkthrough.md) is a useful outline, but a novice still needs an inspected example report and troubleshooting evidence. In [project submission logic](../backend/services.py), structural word markers populate a rubric entry named `analysis-quality`; its explanatory caveat should be made clearer in the learner interface. None of these observations is a verdict on every lesson.

## 1. Map the promise before rewriting

Create a course coverage matrix: learner starting point, observable objective, prerequisite, explanation, worked example, practice, expected evidence and review criterion. Mark each objective **taught and checked**, **introduced**, or **missing**. Keep broad module titles proportional to what is actually taught.

Use a beginner as the Analytics pilot's primary learner. A short diagnostic should recommend preparation and revision; it must not silently award completion or mastery. Distinguish course, module, lesson, practice and project consistently throughout navigation. Keep existing internal IDs and links.

The matrix should expose missing lookup teaching, statistical reasoning gaps and technical steps that need execution checks. Do not impose a word count as a substitute for a usable explanation. This alignment between objectives, instruction and assessment follows [Carnegie Mellon's teaching guidance](https://www.cmu.edu/teaching/assessment/basics/alignment.html).

**Deliverables:** coverage matrix, lesson inventory with keep/revise/add decisions, and a migration note for existing learners. **Exit gate:** every pilot objective has a taught procedure and matching evidence task; missing coverage is explicit.

## 2. Build an original Analytics pilot

Use Module 1 and the spreadsheet sequence as the first complete sample, ending in a small decision brief. Retain the six-row sales file for hand calculations. Add a clearly fictional MBANI classroom case with a modest unseen extension and related lookup tables. Include controlled duplicate keys, unmatched products, missing amounts, returns and ambiguous dates. Supply a data dictionary, provenance/licence note, raw files, issue log and independently reconciled answer key.

Teach one complete chain: define a question, inspect grain, preserve raw data, clean deliberately, calculate a defensible KPI, perform a lookup, reconcile totals and explain what decision remains unsupported. Include a free spreadsheet route, with locale differences and expected results verified. Keep substantial workbook work external.

Each pilot lesson should contain:

1. A concrete outcome and the minimum prior knowledge.
2. A plain explanation followed by the technical model.
3. A worked example showing decisions and checks, not just the final answer.
4. A flawed attempt, diagnosis and repair.
5. Guided practice, then a changed scenario completed independently.
6. Feedback explaining why a method succeeds or fails, with a staged hint before the solution.
7. A short later-review task and references.

Originality means MBANI-authored teaching, cases, diagrams, prompts and answer explanations. Established mathematics and APIs remain credited accurately. Do not paraphrase creator transcripts into a replacement course or present fictional customers as real evidence. Bro Code and other appropriate references remain optional support for Science/Analytics; the written lesson must stand alone.

**Exit gate:** a learner can produce the mini-brief from the supplied materials without copying the worked answer; calculations and free-tool instructions reproduce correctly.

## 3. Refine the learning experience around that pilot

Prototype the dashboard, course home, lesson, practice feedback and project-review screens together. Preserve the locked MBANI artwork and existing light/dark options. Strengthen reading hierarchy, spacing, table and equation presentation, code readability, progress context and a single obvious next action. Use original lightweight SVG teaching diagrams where they clarify an idea; avoid decorative media that competes with the lesson.

Show knowledge-check progress, submitted evidence and reviewed work as different states. Replace any implication that keywords establish analytical quality with wording such as **evidence ready for review**. Keep self-review accurately labelled. Offer annotated strong, borderline and inadequate submissions so rubric criteria are understandable.

Test keyboard navigation, visible unobscured focus, labels, text contrast, text resizing and narrow-screen reflow against the relevant [WCAG 2.2 criteria](https://www.w3.org/TR/WCAG22/). Use contained scrolling only where the content requires it. A passing shell check does not justify claiming accessibility conformance.

**Exit gate:** pilot tasks work on desktop and phone, with keyboard access, draft recovery and offline written content; diagrams and interaction add measurable value without regressions in loading or responsiveness.

## 4. Assess transfer, then scale

Improve checkpoints with plausible distractors based on real errors: wrong grain, average-of-averages, failed joins, leakage and unsupported conclusions. Add output prediction, debugging, comparing alternatives and explaining a choice. Keep objective bounded checks automatic; subjective analysis needs recorded rubric review, not keyword correctness.

Retain the existing 80 percent policy. Pair it with independent artifacts and review; a quiz result alone does not demonstrate spreadsheet, BI, coding or professional ability. Compare pilot work with the objective matrix and record where learners needed help. Complete the repository's human review record; arrange any learner participation explicitly rather than inventing feedback.

After the pilot meets its gates, improve the rest of Analytics, then AI Masterclass; apply the same standard to the retained Data Science course. Data Science needs reproducible small external workflows with baselines, data checks and honest limitations. AI needs practical daily/business cases, equal service/product depth, failed-output review and technical examples whose execution status is explicit. Verify external package examples in a recorded environment before labelling them tested. AI remains written-only; business/income stays inside it, and engineering expansion remains excluded.

## Delivery and release conditions

Release complete reviewed units, not a large unfinished rewrite. Preserve canonical progress, immutable issued records, locked assets and existing access policies. Version substantial curriculum/requirement changes and define bridging work for existing learners without silently resetting achievements. Keep large installations, datasets and training outside the app; require no paid subscription or API key for core learning.

For each unit, require an objective/evidence map, checked examples and answer key, original-source/provenance review, useful feedback, an inspectable independent task, accessible responsive behaviour and an honest review record. Run the full validation gate plus focused browser journeys on isolated learner databases. Back up local/cloud state, pause sync during incompatible upgrades, verify matching versions and learner records, then resume it.

The first complete unit is the original Shop Revenue v1 pilot: four changed datasets, worked/guided/independent/difficult tasks, checked spreadsheet files, staged feedback and reviewable deliverables. Its objective map is in SHOP_PILOT_COVERAGE.md and actual checks are in SHOP_PILOT_VALIDATION.json. The broader Analytics, AI and Data Science extensions remain pending; only complete validated units are released. User approval to implement the plan is recorded; online review is not a prerequisite for further work.

The second complete unit is `sql-join-v1`, extending the existing joins, CTE and window lessons. Its original four-stage cases, 249 order lines, historical-price failure/repair, coverage and actual verification are in SQL_CASE_COVERAGE.md and SQL_CASE_VALIDATION.json. Further Analytics/AI/Data Science improvements remain pending.

The third complete unit is `ai-evidence-v1`, extending seven AI lessons with source authority, flawed-output review and balanced service/product casework. Four changed variants, ten bounded checks, independently reconciled field/economics results and an optional nine-artifact project are released. AI_CASE_RELEASE.md records validation and limits; no real model run, learner trial or income experiment is claimed. Profile and limited cloud preview are released alongside it, preserving full local access. This unit does not complete the broader curriculum rewrite.


The fourth increment is `course-quality-2.0.0`, implementing the 1 November whole-corpus review: revised versioned assessments and function checks, beginner sequencing, corrected factual teaching, focused technical/dashboard examples and reviewed optional video segments. COURSE_QUALITY_RELEASE.md and COURSE_QUALITY_VALIDATION.json record the implemented scope, release checks and limits. The wider lesson-by-lesson expansion and real beginner trial remain open; earlier case units, artwork, accounts and progress are preserved.


The next independent milestone is course-core-2.1.0: complete downloadable workflows, explicit artifact/quality boundaries and an agent-labelled fresh Analytics sequence with cold-folder and backup/reopen checks. CORE_COMPLETION_STATUS.md and CORE_COMPLETION_VALIDATION.json record scope and evidence. Real human beginner/pedagogy review and real owner authentication remain pending. Manual accessibility review is deferred by the user and is outside this milestone gate; existing accessibility features and normal regression checks remain required. This is not a 100-percent verification claim.
