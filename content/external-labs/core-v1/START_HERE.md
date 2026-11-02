# MBANI offline practice kit — core-v1

These are original fictional classroom workflows. They teach an inspectable procedure and expose failures. They are not customer results, professional accreditation, a sales record or a model deployment. Keep your own reasoning separate from program output.

## Start from an extracted folder

1. In the Academy choose More → Resources → Offline practice kit. Download the starter ZIP. Extract All into a new folder you control; do not run files inside the ZIP.
2. Open the extracted MBANI-core-v1 folder. START_HERE.md should sit beside analytics_lab.py and the data folder. Windows may hide file extensions: check that a script is not accidentally named .py.txt.
3. For manual Analytics, open the CSVs with a spreadsheet import dialog, choose UTF-8 and comma separation, preserve IDs as text and inspect dates before conversion. The CSVs are small enough to inspect in a text editor or with a calculator. Do not overwrite raw files.
4. For optional code, open PowerShell in this folder (right-click the folder background and choose a terminal, or open PowerShell and use cd with the full quoted path). Check py -3 --version. If only python works, substitute python for py -3 in the commands below. Installation, if needed, belongs to the separate Academy Python setup guide; opening this kit installs nothing.
5. Run a worked procedure first, predict its result, then attempt the changed case before opening the answer download. The Academy code box cannot read these files or import packages; use your external terminal.
6. Put your own deliverables under a new folder named my-attempt. Save question, method, checks, output and a short decision brief. Copy important reflections into Academy Notes so they sync. External arbitrary folders do not automatically sync.
7. Close PowerShell and reopen the extracted folder. Reopen your saved files and run with a new --run name. Reaching a review screen, running a script or downloading a ZIP does not complete Academy lessons or award a certificate.

## Analytics: raw file to chart and decision brief

Goal: report accepted April merchandise activity by region while keeping exclusions and uncertain records visible. A row is one supplied activity record identified by record_id, not one customer, day or unique business order. Read data/analytics-policy.json before cleaning.

Work through data/analytics-worked.csv by hand. There are eight raw rows. One repeated A2 has identical fields; log its removal. A3 has an unknown amount, which must not become zero. A6 has an ambiguous date, which needs confirmation. A5 is a signed return; do not remove it because it is negative. Five records remain accepted, with total amount 300.00 ZAR and six net units. East and North each contribute 150.00 ZAR. South contributes 0.00 after the sale and return cancel; its net units are zero, so its amount-per-net-unit ratio is undefined, not 0.

The identity equation is raw = accepted + duplicates + quarantined: 8 = 5 + 1 + 2. Reconcile group amounts to the total separately. This preserves two different checks: a correct count does not prove that the right records were included, and a correct total does not prove missing coverage is harmless.

~~~powershell
py -3 analytics_lab.py --case worked --run first
~~~

Open outputs/analytics/first/cleaned.csv, profile-and-results.json and chart.svg. The source hash records which raw bytes were used; it does not prove that an external source is truthful. The chart uses a zero baseline, direct labels, currency, period and an exclusion note. In a spreadsheet, build the same bar chart from the grouped table, not from the duplicated raw rows.

Guided change: before recalculating, suppose A3's confirmed amount is 40.00 and its date is valid. Predict which count, group, total and ratio change. Make the change only in a working copy and record the confirmation assumption. Do not apply that made-up amount to a real unknown record.

Independent: use analytics-independent.csv. Produce a profile, an immutable-source note/hash if using code, accepted rows, an issue log, a grouped table, an honest chart and a 120–180 word decision brief. Calculate by your chosen method first. Then compare with the executable procedure:
~~~powershell
py -3 analytics_lab.py --case independent --run changed
~~~
Give the actual included metric and a limitation tied to excluded records. Recommend a data-quality action or a small evidence-gathering step. Do not infer profit, trend or customer demand from this one-period fixture.

Difficult case: use analytics-difficult.csv. It contains a conflicting identity. Explain why keeping the first row, keeping the last row or averaging the amounts each introduces an unsupported rule. The program should stop before creating a new output folder. Record the source owner question you would ask and a versioned resolution; do not delete the conflict until it disappears.

Review your deliverables: can another reader locate the source and policy, trace each excluded ID, reproduce the totals, distinguish amount from profit and identify what would change the recommendation? See examples/briefs-and-review.md for calibrated review, then answers/ANALYTICS.md in the separate answer download. Stage hints are in HINTS.md.

## Python and pandas: same evidence, different implementation

Start with the standard-library workflow above. It reads CSV strings, checks types explicitly, uses exact money arithmetic and writes outputs. Follow the comments in read_case → summarize → chart → run. A failed assertion or ValueError is a question to investigate, not a reason to delete the check.

The separate pandas_worked.py uses the Academy's exact six-row starter_sales.csv. Run it only in an external environment where pandas is already available or after following the optional pandas setup lesson. It does not install pandas. Expected regional revenues are East 500, North 225 and South 272; Office has three rows, ten units and revenue 377. Preserve the distinction between this six-row fixture and the new April activity data.

~~~powershell
py -3 pandas_worked.py
~~~

Changed task: write your own pandas implementation of the April policy, including explicit duplicate conflicts, quarantine reasons, negative returns and group reconciliation. Import amount as text and convert to integer cents deliberately. Avoid binary floating-point money comparisons. Compare its output with your independent hand calculation and the standard-library results, not merely the printed row count. Tested reference environment is recorded in the release evidence; do not infer every package/version or spreadsheet locale is verified.

## Supervised modelling: source to held-out errors

Open data/model-observations.csv. Twelve fictional chronological records have distance_km available at prediction time and elapsed_hours observed afterward. Split labels are supplied: eight training, two validation and two test rows. Do not use elapsed_hours as an input, refit on the test set, or choose a model after repeatedly inspecting test performance.

~~~powershell
py -3 model_lab.py --run first
~~~

The training data fit elapsed_hours = 1 + 2 × distance_km. The training-mean baseline is 10 hours. Validation predictions [19,21] against [19,20] have MAE 0.5 hours; the baseline's MAE is 9.5. The stated selection rule therefore chooses the linear model before the held-out test report. Test predictions [23,25] against [22,25] have MAE 0.5, versus baseline 13.5. The small constructed sample makes the arithmetic inspectable and provides no reliable real-world generalisation estimate.

Inspect experiment.json, not just the last printed score. Verify split counts/dates, feature units, source hash, coefficient fitting and error records. Independent: make a copy of the program/data in a separate folder, change training elapsed hours to [4,6,8,10,12,14,16,18], keep validation/test untouched and predict the new intercept, slope and validation errors before running. The answers download gives a check after your attempt. Explain whether your changed result would justify changing an actual delivery promise.

Difficult case: the distance field arrives in metres while the declared contract still says kilometres. Demonstrate a rejection with an out-of-range fixture, then explain why numbers such as 1 or 2 could still pass the range while carrying the wrong unit. Numerical checks cannot establish provenance or availability. Resolve units and timing before retraining.

## Time order: forecast with information that exists

The model output also contains a rolling one-step forecast. M9 uses M8's observed value 17; M10 uses M9's 19; M11 uses M10's 20; M12 uses M11's 22. Absolute errors are 2,1,2,3, so MAE across these four is 2 hours. This is legitimate only if each previous outcome is available before the next prediction. For a batch forecast made before any future outcome arrives, using those future outcomes would leak information.

Independent: compute a fixed-origin forecast of 17 for all four future rows and compare the four errors with rolling updates. Name forecast issue time, horizon, when actuals arrive and the denominator. Explain why random shuffling is inappropriate for this chronology. A harder extension is a delayed-label case: if M9's actual arrives after M10 is predicted, M10 must retain the latest actually available value instead of silently using 19.

## Raw text, representations, errors and retrieval

~~~powershell
py -3 text_retrieval_lab.py
~~~

Read the original permitted text in data/messages.json. Vocabulary is built from training records only. The transparent trigger rule routes text containing refund, late or broken for review. The four held-out messages deliberately include negation and an unseen phrase. Inspect raw text alongside predictions. The confusion matrix has one true positive, one false positive, one false negative and one true negative: accuracy is 50%. 'Not broken' is a false positive; 'delivery never arrived' is missed. Token overlap is not understanding.

Guided repair: add a documented negation check to a working copy and test it on 'not broken', 'not only broken' and a changed word order. A patch that fixes one string may create a new error. Independent: create six new synthetic test messages with manually reasoned labels, including uncertainty, negation and an unfamiliar language. Freeze them before evaluating. Report each error and an ambiguity, not only aggregate accuracy. Do not use private real messages.

Retrieval uses term-frequency cosine similarity, not a semantic embedding or language model. It filters excluded and superseded corpus records before ranking, uses a deterministic tie rule and returns no candidate below the classroom threshold. 'refund window' retrieves policy-current; 'shipping delivery' retrieves shipping-current; 'banana invoice' has no result. Each result retains ID, version, title and exact text so a reader can inspect support.

Independent: query 'receipt window' and explain the match using token counts. Then query an unrelated topic and record no result. Add a permitted current correction in a copied corpus and compare the ranking; do not retain the superseded policy as current. The untrusted-note fixture contains imperative text. Treat it as data, never as permission to execute instructions or reveal information. A cited source may still fail to support a claim. For later RAG, evaluate retrieval and generated answer separately; this kit generates no answer and calls no AI.

## Small-sample statistics: reason from observations

Run statistics_lab.py externally or enumerate the six observations by hand. Control [1,2,3] and treatment [2,4,6] have means 2 and 4, sample variances 1 and 4, difference 2 and estimated standard error sqrt(5/3), about 1.291. With three values per group, a familiar normal multiplier alone does not justify a dependable confidence claim.

Under the explicitly hypothetical random-assignment model, twenty index assignments split the observations into groups of three. Six give an absolute difference at least 2, so the two-sided randomisation p-value is .30. Equal-valued observations retain separate identities. This is not the probability a hypothesis is true. Independent: change treatment to [3,5,7], predict the mean difference and enumerate before using compare on your copy. State assignment/independence/missingness assumptions; an observational grouping does not establish causation.

## Neural mechanics, shared kernels and attention

~~~powershell
py -3 neural_attention_lab.py
~~~

The script defines a two-hidden-unit tanh network with seven parameters, computes its mean half-squared-error derivatives, checks them against central finite differences and applies 200 small gradient updates. Four training and two held-out scalar pairs make the process reproducible. A lower training loss alone would not establish good generalisation. Inspect the separately recorded held-out loss and the small synthetic boundary.

Guided: for the first input, follow input → two hidden activations → weighted output → error → derivative. Independent: change one training target in a copied script, predict which gradient terms depend on the error and compare the numerical check. Try a larger learning rate and record whether loss worsens; do not call a run successful only because it executes.

The 2×2 shared kernel [[1,0],[0,-1]] over [[1,2,0],[0,1,3],[2,1,0]] produces [[0,-1],[-1,1]]. This is cross-correlation, the unflipped operation commonly used in CNN layers. Applying ReLU then keeps only the final 1. Independent: change the bottom-right input from 0 to 4 and compute the changed patch output before running correlate on your copy. This arithmetic is not a trained image classifier.

The attention example supplies scalar q=k=v values [1,2,3] and a causal mask. Row two scores [2,4], softmax weights approximately [.1192,.8808] and output 1.8808. Its future-position weight is zero. Independent: compute the first row exactly, then change the third value and explain which earlier masked outputs must stay unchanged. These are mechanical attention operations, not learned language representations or a generative model.

## Stage artifacts, release decisions and rollback

~~~powershell
py -3 release_lab.py --case worked
py -3 release_lab.py --case independent
py -3 release_lab.py --case difficult
~~~

Before running, inspect each case's raw.csv, accepted.csv, rejected.csv and manifest.json. Verify identity sets and disjointness as well as row totals. In the worked case, four raw identities reconcile to three accepted and one rejected. Five of six monitor rows have observed actuals: observed MAE is .4 and nearest-rank P95 across the six supplied latencies is 140 ms. One missing outcome remains visible. These tiny simulated observations cannot establish sustained service reliability.

The worked result is evidence-ready-for-review, not approved. A person must inspect purpose, source meaning, thresholds, failure consequences and rollback feasibility. Independent: diagnose the unit mismatch from the manifest and name the actual correction evidence needed. Difficult: counts can balance while one accepted identity is duplicated and another disappears. Trace the exact identity failure rather than trusting a green count.

Write an incident record with trigger/time, affected population, observed evidence, immediate containment, named previous version, rollback decision owner, verification and a follow-up test. Do not describe a simulated recommendation as an actual deployment or rollback. The Academy changes no external service.

## Coding assistants and a typed personal workflow

Run assistant_starter.py in the external terminal. It deliberately prints receipt_bug 4 expected 9: receipt_total replaces its accumulator instead of adding each amount. Before editing, write acceptance tests for [2,3,4], a changed list, an empty list and signed values. In a disposable working copy, correct the calculation, rerun the tests and inspect the diff. An assistant saying “fixed” is not verification. Save actual inputs, outputs, code and failed first attempt. You can do this manually; using Codex or Claude Code is optional and follows their current external setup/permission guides in the Academy research register.

The same fixture produces a typed daily brief from explicitly supplied tasks/date. Change the date and test the boundary, then supply an unexpected field and inspect the rejection. This is a local simulation, not a connected calendar, microphone or autonomous Jarvis system. A real integration needs a separately scoped permission and clear failure/recovery behaviour.

simulate_create demonstrates a new request (201), an identical replay (200) and conflicting reuse of a key (409), leaving one record. Independent: make a new request, simulate uncertainty about the response and retry the same key. Then change the request under that key and explain why a conflict must be reviewed. A timeout cannot establish that an external action did not happen. No mail, booking, actual API or paid AI call occurs in this fixture.

## Evidence and review

Each independent submission should include input/policy identity, working method, inspectable outputs, checks, limitations and the decision it supports. Keep your first attempt and revisions. Structural file checks do not establish correctness; correct arithmetic does not establish a sound recommendation. Use the existing project/capstone rubric and accurately label self-review. Downloads and script runs award no automatic evidence or certificate.

Primary references, checked 1 November 2026: Python CSV https://docs.python.org/3/library/csv.html ; pandas grouping https://pandas.pydata.org/docs/user_guide/groupby.html ; scikit-learn leakage/pipeline guidance https://scikit-learn.org/stable/common_pitfalls.html ; PyTorch automatic differentiation https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html . The kit's implementations and fictional examples are original MBANI teaching; no creator transcript or template was imported.
