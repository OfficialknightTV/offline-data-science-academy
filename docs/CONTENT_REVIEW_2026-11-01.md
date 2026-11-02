# MBANI Academy — complete content review

**Reviewed 1 November 2026. Source: df612e2. Content: applied-cases-1.2.0.**

**Verdict:** useful self-study foundations and strong newer applied cases; substantial revision is still needed before describing the whole curriculum as a consistently rigorous beginner-to-advanced programme. The most urgent work is assessment validity, beginner sequencing and the gap between some Data Science module promises and their teaching. The current course-completion certificates should retain their stated limits.

This was a review. Live course files, prerequisites, certificate requirements, protected artwork and learner records were not edited.

## Scope and evidence

The review covered all 93 canonical lesson bodies (57,202 words), their objectives and prerequisites, all 51 course modules, 203 practice exercises, all 323 questions in 66 assessments, 16 projects, four capstones, 25 registered datasets, the starter notebook/SQL lab, AI workshop/templates/scenarios/setup guides, research registers, case instructions/answer materials and certificate eligibility wording. Shared lessons were counted once. The 318 content files are fingerprinted in the evidence file. Repeated case teaching was compared with its lesson copy; additional unique supporting prose was read separately.

Coverage is recorded in:

- [93-lesson inventory and individual revision actions](CONTENT_REVIEW_LESSONS_2026-11-01.csv).
- [51-module coverage and assessment matrix](CONTENT_REVIEW_MODULES_2026-11-01.csv).
- [Machine-readable counts, probes, source reachability and content hashes](CONTENT_REVIEW_EVIDENCE_2026-11-01.json).

Actual checks in this review:

| Check | Result and boundary |
|---|---|
| Content relationships and released-lesson structure | Passed both existing content screens. These check structure, not pedagogy. |
| Published Python/SQL practice solutions | All 51 executable reference solutions produced their expected output/results: 41 Python and 10 SQL. |
| Python assessment grading | All 46 questions accepted a program that only prints the expected output. Stateless probe; no learner attempts were created. |
| Shop case | Separate implementation reconciled all 733 physical rows and 495 included lines across four variants. |
| SQL case | Separate implementation reconciled 249 order lines and 130 history rows, zero differences. |
| AI case | Separate field/calendar/rational-arithmetic implementation reconciled 25 requested SKUs and four service/product scenario pairs, zero differences. |
| Registered dataset headers | All 25 match their declared schemas. Deliberately invalid fixture values remain teaching inputs. |
| Learner YouTube metadata | 35/35 oEmbed titles and creators match the stored records. This is not full playback/chapter or embedding-availability verification. |
| Non-YouTube reference reachability | 39/40 URLs returned HTTP 200. Perplexity Help returned HTTP 403 to this client and remains unverified; that does not prove it is a broken browser link. PyTorch's stable Conv2d URL returned a redirect page; its Continue target was opened successfully. |

The prior release's 263-test gate was not rerun or represented as a fresh pedagogical review. No paid API, external model, large training job, Power BI/Calc GUI exercise, new learner trial or independent human teaching certification was performed. No exhaustive plagiarism/rights audit is claimed. Online source accessibility does not establish that every linked claim is correct.

## What is working

The strongest teaching is the shop investigation, historical-price SQL investigation and AI source-review/offer workshop. Each has a concrete question, preserved synthetic sources, explicit rules, worked/guided/changed/difficult stages, failure diagnosis, independently reconciled numbers and inspectable artifacts. Keep these as the standard for future units.

The AI foundation lessons explain uncertainty, context, verification, master prompts, everyday work and business reasoning clearly. Business and income remain within the AI Masterclass. Services and products receive meaningful, balanced attention, including fees, refunds, support and labour. The material consistently distinguishes hypothetical planning from actual earnings.

Research includes independent creators rather than only provider material. Dan Martell's context-interview discussion, Jeff Su's instruction/memory workspace pattern and Cole Medin's context/examples/validation structure are represented with explicit limits. Their source pages were opened during this review; promotional results were not adopted as Academy outcomes. See [Dan Martell](https://www.danmartell.com/master-prompts-system-prompts-and-custom-gpts/), [Jeff Su](https://www.jeffsu.org/claude-cowork-build-your-own-jarvis/) and [Cole Medin](https://github.com/coleam00/context-engineering-intro).

The course respects the lightweight app boundary. Substantial work is described for external tools, optional video stays in Science/Analytics contexts, and AI teaching remains written. Capstone review is distinct from file checks, and self-review is identified. The Studio project interface already relabels the older internal `analysis-quality` marker as a structural check; this review does not repeat the older allegation that the current interface presents it as substantive quality.

## Findings, ordered by priority

Priority 1 means substantial learning/assessment work is needed before making a strong advanced-course claim. Priority 2 means a concrete correction or important teaching improvement. Priority 3 means editorial/maintenance work. These are content-quality priorities, not claims of a production security incident.

### CR-01 — Priority 1: final assessments mostly repeat earlier questions

Exact question/input/option reuse:

- Analytics: **16 of 16** final questions appear in module checkpoints.
- Data Science: **19 of 19** final questions appear in module checkpoints.
- AI: **48 of 51** final questions appear in module checkpoints; the three remaining items are small Python calculations.

Analytics uses two-option questions with conspicuously implausible alternatives. Choosing the longer displayed option answers 15/16 final questions correctly, **93.75%**, without requiring the intended reasoning. Examples contrast a KPI denominator with the number of chart colours, or merge validation with whether the result earns money. All ten Analytics-specific practice multiple-choice questions put the correct answer first. The 19 Data Science module checkpoints also share the same generic second question.

**Effect:** familiarity and answer cues substitute for transfer. Repetition is useful for retrieval practice, but these finals provide little new evidence.

**Revision:** retain some review questions; build changed-case final tasks with plausible misconceptions, calculations, output diagnosis and source interpretation. Avoid relying on answer position or length. Preserve historical attempts and version the new banks.

Evidence: `content/assessments/starter_assessments.json`, Analytics final at line 1834, Data Science checkpoints from line 2188/final at 3200, AI final at 6736; `content/exercises/analytics_path.json`. See the evidence JSON for exact reuse counts.

### CR-02 — Priority 1: fixed-output coding grades do not establish implementation correctness

Every one of the 46 Python assessment questions accepts `print(expected_output)` without carrying out its requested calculation, loop, function or workflow. The stateless production grader was probed directly; **46/46** accepted that response. Practice grading uses the same single-output comparison.

For example, printing the supplied imputation result does not demonstrate training-only fitting on changed values. A hard-coded answer can also pass a function exercise without defining the required function.

**Revision:** use a small set of changed inputs and observable function behaviour where implementation is the objective; add short explanations or inspect external artifacts where judgement is the objective. Keep runtime limits and allowlists. Do not treat hiding the expected output as the main repair.

**Boundary:** this finding concerns the evidence from coding questions. It does not bypass the separate capstone review or prove that a full certificate can be obtained from these snippets alone. Existing certificate wording correctly limits its claims.

Evidence: `backend/services.py:355` and the literal-output probe records in the evidence JSON.

### CR-03 — Priority 1: beginner sequencing does not match required work

Two different issues are present:

1. Data Science places `vscode-first-project` in Module 1, but its prerequisite is `py-debugging` in Module 2. Git follows VS Code. A fresh learner cannot finish the first module before moving into the second.
2. Analytics Module 1 requires `math-mean-shifts`, a Python code submission. Python is introduced in Module 6. Module 5's confidence-interval and channel-rate exercises also require Python before that teaching.

There is no prerequisite cycle, so the structural validator passes. The learner nevertheless meets untaught notation or must jump ahead.

**Revision:** align displayed module order and actual prerequisites, and provide a non-code calculation route or a short coding bridge before early Analytics tasks. Retain genuine dependencies, existing lesson IDs and shared completion. Check the sequence from a genuinely blank profile after revision.

Evidence: `content/paths/catalog.json`; `content/curriculum/curriculum.json:164`; `content/exercises/analyst_path_exercises.json:4`; `content/exercises/advanced_statistics_exercises.json`.

### CR-04 — Priority 1: parts of Data Science are advertised more broadly than they are taught

The catalogue says Classical Machine Learning will build regression, classification and clustering models. Its single lesson, `ml-classical-model-choice`, explains task families, baseline selection and a short workflow. Its practical task builds a majority-label baseline. It contains no procedure for fitting those three model families. The stronger scikit-learn example in AI Module 20 is outside the Data Science path.

Likewise, “Mathematics for Data Science” promises models and optimisation but contains only rates/totals/averages. Data Science neural lessons cover weighted units, ReLU and MAE; the gradient/backpropagation worked lesson belongs to AI. The statistics route explains interpretation carefully but provides little raw-data work for spread, standard error or experiment calculations. The advanced Data Science analysis project still reuses the six-row beginner sales data.

**Revision:** either narrow the descriptions to their actual introductory scope or add small complete external labs and changed tasks. Reuse appropriate existing AI technical material where its dependencies fit. Do not solve this by adding packages or training to the app.

Evidence: `content/curriculum/catalog.json:60`; `content/lessons/ml/classical-model-choice.md`; `content/lessons/mathematics/rates-and-averages.md`; `content/lessons/deep-learning/`; `content/projects/catalog.json:855`. These observations concern the taught procedure and evidence, not a word-count rule.

### CR-05 — Priority 2: the MAE explanation misstates the penalty

The time-series lesson says MAE “does not make large errors more costly than small ones.” Larger absolute errors contribute more to MAE; the penalty grows linearly. The useful contrast is that it does not penalise large errors quadratically as MSE does.

**Revision:** say “MAE penalises absolute error linearly; MSE penalises squared error.” Show errors of 1 and 10 contributing 1 and 10 to absolute loss versus 1 and 100 to squared loss.

Evidence: `content/lessons/time-series/baseline-forecast.md:13`. The formulas are confirmed in [scikit-learn's metric reference](https://scikit-learn.org/stable/modules/model_evaluation.html#mean-absolute-error).

### CR-06 — Priority 2: one Python quiz presents invalid syntax as runnable code

`python-conditional-basic` asks what `if orders >= 10: print('target met') else: print('below target')` prints. Python does not accept that inline `else` form. Compiling the exact displayed string produces `SyntaxError`.

**Revision:** display a proper multiline `if/else` block, or clearly identify it as pseudocode and ask about the intended rule. The current “target met” answer describes the intention, not the shown program.

Evidence: `content/exercises/starter_exercises.json`, item `python-conditional-basic`.

### CR-07 — Priority 2: exact-string short answers reject valid equivalents

Fill-blank grading lowercases text but requires exact membership in a short list. For example:

- The 480/12 exercise accepts `40` but rejects mathematically equivalent `40.0`.
- The 120+180+300 exercise accepts `600` but rejects `600.0`.
- The memory recall item accepts “fresh conversation” and “new session” but rejects the equivalent “new conversation.”

**Revision:** use explicit numeric parsing, units and appropriate tolerance for numeric questions; use a finite, reviewed synonym set for factual phrases. Keep subjective explanations under recorded rubric review. Do not award semantic quality from broad keyword matching.

Evidence: `content/exercises/analytics_path.json`; `content/exercises/ai_masterclass.json`; `backend/services.py` fill-blank grading.

### CR-08 — Priority 2: the legacy SQL project points to a different dataset

`intermediate-sql-sales-brief` lists `starter-sales`, the six-row CSV, but its requirements and deliverables use the local SQL lab's `products` table and category query. That lab has a separate schema and values. No import/mapping step connects the CSV to those lab tables.

**Revision:** identify the toy SQL lab as the actual source and provide its schema, or supply a complete CSV import/schema route. Do not let the learner assume the 997 CSV result should match the unrelated lab's 498.5 order-value example.

Evidence: `content/projects/catalog.json:138`; `content/sql/retail_lab.sql`; `content/datasets/sales/starter_sales.csv`.

### CR-09 — Priority 2: “passed” can disagree with the certificate requirement

The legacy advanced-statistics assessment has a 70% passing score; the path certificate requires at least 80% for it. A learner can answer both required practical items and one of two other questions correctly: 3/4 = 75%, recorded as passed but still missing for the path certificate.

**Revision:** make the current-version threshold and learner explanation consistent, while preserving historical score/policy records. This is a mismatch in the learner's status messages, not evidence that the path certificate awards below 80%.

Evidence: `content/assessments/starter_assessments.json:617`; `backend/learning_paths.py`, `missing_checks` comparison.

### CR-10 — Priority 2: several explanations repeat the answer instead of teaching

All 24 AI core multiple-choice practice explanations and all ten Analytics-specific multiple-choice explanations reproduce the correct option text verbatim. Most wrong answers receive generic “not yet” feedback. That does little to diagnose whether the learner confused a denominator, source authority, context or a permission boundary.

**Revision:** explain why the answer follows from the supplied facts and why each plausible alternative fails. Include a repair or changed example. Preserve staged hints and avoid displaying an independent answer before an attempt. The newer case-specific feedback is a better model.

Evidence: `content/exercises/ai_masterclass.json`; `content/exercises/analytics_path.json`; `backend/services.py`.

### CR-11 — Priority 2: optional video is linked more precisely than it is chaptered

All ten Analytics-specific video assignments start at zero with no end boundary. The same full pandas or Excel project is reused for distinct setup, cleaning, formulas and merge lessons. Compatibility notes help, but the metadata does not deliver the focused chapter experience in the approved plan.

**Revision:** review actual relevant segments, record verified start/end times and assign a specific follow-up task. Keep Bro Code primary where appropriate; keep relevant spreadsheet/BI specialists for topics he does not cover. Watching must remain optional and independent of assessment.

Evidence: `content/videos/catalog.json`; `docs/VIDEO_COVERAGE.md`. Current oEmbed checks verify titles/creators only; this review has not watched all videos.

### CR-12 — Priority 3: AI readiness text is stale

The available AI path still says it “awaits its staged release,” although all modules are released.

**Revision:** update the readiness field to the current release state and remove ambiguous prepared-versus-released language.

Evidence: `content/paths/catalog.json:671`.

### CR-13 — Priority 3: starter dataset licence wording is ambiguous

The older dataset READMEs say “CC0-style educational use within the Academy.” That wording mixes a named public-data dedication with a narrower usage description, while the newer case packs state their exact scope explicitly.

**Revision:** record an exact chosen licence/version and covered files, with protected artwork/course/software exclusions. This is an editorial clarity finding, not a legal clearance opinion.

Evidence: `content/datasets/business/README.md` and the education/media/sales READMEs.

## Course-by-course disposition

| Course | Retain | Improve next |
|---|---|---|
| Data Analytics — 8 modules, 36 lessons | Grain/KPI explanations, shop investigation, SQL case, pandas cardinality checks, independent brief structure | Early coding bridge; raw-data statistics examples; actual chart/report examples; full DAX measures and clearer novice BI steps; stronger finals and feedback |
| AI Masterclass — 24 modules, 56 lessons including shared foundations | Prompt/context workshop, research verification, business alternatives, balanced service/product work, honest income arithmetic, creator-source limits, bounded technical examples | More complete worked conversations and starter fixtures for coding/Jarvis/API designs; changed technical exercises and diagrams; direct setup routes for the chosen product surface; deeper optional external labs |
| Data Science — 19 modules, 59 lessons | File/Python introductions, SQL teaching, evaluation/leakage principles, responsible project framing and portfolio templates | Fix foundations order; align math/ML promises with real instruction; add complete data-to-model and raw-text workflows; stronger statistical tasks and a genuinely more demanding advanced project |

The full per-module and per-lesson actions are in the two CSV files. “Retain” means preserve the useful core; it does not imply external teaching accreditation or proof of learner outcomes.

## Certificates and best practice

The three path awards remain distinct from the whole-Academy award. Path eligibility requires lessons, non-optional exercises, the path's assessments at 80%+, required projects and a capstone review tied to its artifact manifest. Whole-Academy eligibility also requires all three paths. Self-attested review is accurately labelled and issued evidence is frozen.

The three strongest new case projects are optional extensions. A certificate therefore does **not** prove that its holder completed those case projects. Preserve existing records and artwork. If a future curriculum requires stronger evidence, introduce a versioned requirement set and explicit bridging work rather than silently changing historical awards.

The guiding improvement is alignment: the task should reveal the skill the lesson promises. For example, choosing a definition of a pivot table does not demonstrate constructing and reconciling one. This follows [Carnegie Mellon's guidance on aligning objectives, teaching and assessment](https://www.cmu.edu/teaching/assessment/basics/alignment.html).

## Recommended repair order

1. Correct the MAE sentence, malformed conditional, short-answer equivalents, legacy SQL source label, threshold explanation and stale readiness text.
2. Rebuild final/checkpoint banks and meaningful coding tests; record the assessment-bank version and preserve past attempts.
3. Repair beginner sequencing and verify a blank learner can follow the stated order.
4. Finish the Analytics statistics/dashboard sequence to the shop/SQL standard, with a complete free-tool route.
5. Deepen AI practical/technical transfer tasks and Data Science's missing mathematical/model-building procedures, retaining external substantial practice.
6. Run a real beginner walkthrough and record what the person can do independently, where they needed help and which revisions followed.

No additional business or engineering course, paid AI dependency, heavy in-app training, certificate redesign or learner-record reset is needed to carry out these improvements.
