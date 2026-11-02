# Shop pilot: outcomes, evidence and migration

Status: original teaching authored for the approved questions-and-spreadsheets pilot. A separate programmatic derivation confirmed all four candidate answer sets with zero divergences across 733 raw rows and 495 accepted monetary lines. Integration, spreadsheet execution and release verification are recorded by the release owner. No learner participation or independent human pedagogy review is claimed here.

## Learner and decision boundary

The primary learner can open a CSV and perform addition, but may not yet distinguish a transaction line from an order, an export copy from a duplicate sale, or an unknown amount from zero. The fictional shop pack is local classroom data. Its March/April comparison is a diagnostic investigation of recorded activity, not an audited financial statement, evidence of customer demand or a real business recommendation.

Use the four source additions below inside the existing lessons. Do not register duplicate lesson IDs. New headings begin with `Shop` to preserve existing guided-reader heading IDs. Keep the six-row starter file and its original calculations as preparation, then increase the task's uncertainty and required evidence.

## Outcome and evidence map

| Observable outcome | Existing lesson ID receiving the addition | Taught procedure | Matching learner evidence | Check and limit |
|---|---|---|---|---|
| Define decision, period, grain, numerator and denominator | `analytics-decision-contract` | Write a contract for signed March/April recorded merchandise activity; distinguish export row, transaction line and order | `analysis_contract.md`, including a claim that the files cannot support | An authored rubric examines the reasoning; presence or keywords alone do not establish a valid contract |
| Import without destroying identifiers, missingness or dates | `analytics-spreadsheet-cleaning` | Preserve CSV bytes; import identifiers/dates as text; verify delimiter, field count and decimal interpretation | Raw source reference/checksums, workbook import checks and a saved working copy | File/checksum and typed fixture checks are bounded; the reviewer inspects the actual import and retained leading zeros |
| Diagnose and classify messy records reproducibly | `analytics-spreadsheet-cleaning` | Compare duplicate business-key payloads, apply explicit date hints, keep unresolved ambiguity, validate return relationships | Working table plus row-level decision log with source IDs and reason codes | Row partitions and supplied expected values can be checked automatically; arbitrary assumptions need substantive review |
| Join a product lookup without silently choosing a conflicting price | `analytics-spreadsheet-formulas` | Build a documented canonical lookup, count key matches, use exact VLOOKUP or INDEX/MATCH, retain error states | Workbook/query formulas plus unmatched/conflicting key list | Numeric fixtures detect wrong matches and fan-out; they do not prove general spreadsheet competence |
| Derive a missing amount only when its inputs are supported | `analytics-spreadsheet-formulas` | Document explicit transaction-price precedence; use eligible catalogue fallback; multiply quantity by supported price; sign returns once | Price/amount origin columns and hand checks of a sale, return and unresolved row | Supplied arithmetic and status checks are objective; treatment outside the supplied policy is reviewed explicitly |
| Reconcile record counts and monthly measures | `analytics-spreadsheet-formulas` | Raw rows = duplicate copies + quarantined + outside-window + included; monthly net = gross sales minus return amounts | Checks sheet, monthly summary and reconciled counts/totals | Exact pack expectations are appropriate bounded checks, with an independently implemented answer-key comparison |
| Transfer the workflow to changed data and a difficult failure | All four existing lessons | Work guided data, then independent data; diagnose the difficult variant without copying the worked values | A changed independent workbook/query/notebook, decision log and brief; failure diagnosis and repair | A different input version and explicit artifact review assess transfer; a passed quiz alone is insufficient |
| State what is known, uncertain and needed next | `analytics-decision-brief` | Trace each factual statement to a checked output; separate observation, interpretation and action | `decision_brief.md`, limitations, reproduction instructions and review of the exact submission | Recorded self-review is labelled as self-review; no automatic certification of analytical quality or real commercial outcomes |
| Recall and repair later | All four existing lessons | Return after another lesson/session, predict a result before reopening the solution, then inspect and correct an error | Notes with first prediction, discrepancy and revised method | Recall is practice, not a new claim of mastery or an assessment attempt started by reading |

“Taught and checked” applies only to a procedure with authored instruction and a passing executable fixture or completed artifact-review record. Written reasoning remains **taught with review required** until someone records a review of that actual work. Free-tool menu instructions remain **documentation reviewed** until executed in that tool. Do not turn these labels into invented learner success rates.

## Keep, deepen and add decisions

| Existing material | Decision | Reason and pilot treatment |
|---|---|---|
| Six-row `starter_sales.csv`, totals 997 revenue / 14 units | Keep | Useful for manual arithmetic. Keep the original synthetic-sample boundaries and existing exercise answers |
| Decision contract and region comparison | Deepen within existing ID | Add a time comparison with uncertain records, signed returns, three grains and an explicit reporting boundary |
| Raw/Working/Checks/Summary sheet model | Keep and apply | Use a row-level audit trail and immutable raw files rather than repeating general advice |
| TRIM/UPPER, relative/absolute references and SUMIF | Keep | Prerequisites for the investigation. Add supported-price and signed-amount reasoning |
| Spreadsheet lookups | Add targeted teaching within existing formula lesson | The earlier lesson did not demonstrate a lookup. Add key-cardinality checks, exact-match forms, fixed ranges, duplicate/unmatched-key diagnosis and a checked hand example |
| Decision brief format | Keep and deepen | Trace included totals and exclusions, distinguish data-quality repair from a business claim, and show strong/borderline/inadequate reasoning |
| Existing course checkpoints, capstones and certificates | Preserve | The pilot is an optional applied extension. Do not silently change existing completion requirements or award professional/tool competence from its bounded checks |
| Bro Code and existing supporting video assignments | Preserve | Optional support stays limited to Science/Analytics. New written instructions are usable offline without watching a video |
| Statistical inference, BI modelling, technical ML and other AI/Data Science cases | Pending later units | Do not describe the pilot as completing these coverage gaps. Apply the standard only after the pilot's gates pass |

## Four teaching additions

- `shop-question-and-source.md`: frame the investigation, diagnostic, grain/metric contract and source map.
- `shop-cleaning-and-reconciliation.md`: external import, source preservation, decision policy, row conservation and difficult date/return cases.
- `shop-lookups-and-kpis.md`: canonical product lookup, a worked exact match, supported amount derivation, signed totals and count reconciliation.
- `shop-independent-investigation.md`: independent delivery, flawed briefs, rubric anchors, reproducibility and later recall.

Each supplies an explanation, worked decisions, guided task, changed independent task, difficult taught failure, staged hints, feedback/repair, recall and primary references. The pack's raw data, full policy, worked outputs, solutions and candidate answer key live under `content/case-packs/shop-revenue-v1/`; their final filenames and checked metrics are maintained there instead of being copied into every lesson.

## Migration and preservation

1. Keep every existing canonical lesson ID, body heading/link and completion record. Append applied sections rather than replacing the starter examples or renaming old H2 headings.
2. Add case exercises/project as an **optional applied extension** with a separate evidence-review record. Existing achievements and the current 80 percent assessment policy remain intact. Opening a case, reading a section, downloading a file or reaching Review must not complete anything.
3. Do not rewrite issued certificate payloads, verification URLs, QR codes, the creator record or finished exports. A later change to mandatory graduation requirements requires its own versioned policy and bridging guidance; this pilot does not introduce one.
4. Keep published raw files stable. A corrected input or policy receives a new case-pack version and a correction note; do not silently change the answer key under a submitted artifact.
5. Preserve worksheet evidence separately from bounded in-app answers. A “file present”, keyword, numerical fixture or self-attested review is labelled accurately and must not be presented as independent proof of professional ability.

## Pilot teaching and technical exit gates

- Every map row has original teaching, a usable task and proportionate evidence/review criteria.
- Worked/guided/independent/difficult raw inputs have dictionaries, provenance/licence, checksums, explicit policies and bounded sizes.
- A separately implemented calculation checks the candidate answer key, row dispositions, monthly totals and important edge cases.
- Workbook formulas and recalculated outputs are checked in the named available tool. Record tool/version, which import/formula actions were exercised and which were not. LibreOffice Calc is free; its documented route must not be called GUI-tested unless it was actually run.
- The complete independent package can be produced offline with the chosen local tools installed. The Academy installs nothing and needs no AI API, subscription or real financial/client data.
- Focused browser checks use isolated learner records, and the full release gate passes. Local/cloud backups, curriculum-version equality, learner preservation and sync status are verified before a complete unit is published.
- Author review and executable checks are distinguished from independent pedagogy review or feedback from a real learner. Do not invent either.

Primary design reference for aligning instruction with evidence: Carnegie Mellon, [Alignment](https://www.cmu.edu/teaching/assessment/basics/alignment.html). The interface standard remains the finished Studio, not a redesign.
