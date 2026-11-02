# Data Analytics release - 31 October 2026

Data Analytics has eight modules and 36 canonical lessons. Ten new lessons fill spreadsheet, pandas, dashboard and decision-brief gaps; the remaining lessons reuse existing foundations, SQL, statistics, Python and cleaning material. Analytics does not require unrelated machine-learning, Git or engineering work. Existing lesson IDs remain stable. Engineering prerequisites are unchanged.

Each new lesson includes objectives, a worked example, mistakes, independent written practice and references. The supplied sales CSV reconciles to revenue 997 and 14 units. Module checkpoints (eight) and the 16-question final require 80%. A guided sales project precedes an independent capstone with cleaned CSV, calculations, dashboard specification and decision brief. Structural submission checks are separate from a recorded human rubric review; self-review is labelled.

The path selector, dashboard and roadmap use the selected path. Shared lesson progress is stored once. GET /api/paths and GET /api/paths/{id} expose requirements and evidence. Dashboard and lesson lists accept ?path=. Selection uses existing synced settings. There are no new database tables or runtime dependencies.

Bro Code supplies the principal Python, pandas, NumPy, SQL and Matplotlib support. Spreadsheet and Power BI walkthroughs use Alex The Analyst and Kevin Stratvert respectively. All videos remain optional and click-to-load. Creator/title metadata for the two additions was checked against YouTube oEmbed; full playback and exact chapter coverage were not independently reviewed. Written teaching and external-tool instructions cover the required outcomes. Watching grants no assessment credit.

New path awards freeze curriculum digest, requirement IDs, 80% threshold, learner name and recorded evidence. New whole-Academy awards require all three paths; AI Masterclass remains planned and ineligible at this release. Previously issued completion and creator records remain immutable. Existing subject-course awards remain available.

## Verification

An isolated upgrade preserved all learner rows across 17 learner tables and one workspace file from the pre-release snapshot. Ten fresh-learner browser checks covered roadmap navigation, path persistence, progress, click-to-load video privacy, incomplete certificate gates and phone layouts. Eight focused path tests cover canonical shared completion, validation, 80% threshold, current rubric review, idempotent issuance, frozen evidence and worked CSV totals. The full repository gate is required before deployment; see the associated validation log and final release record for the final result.

Sync is suspended during the upgrade. Local and remote snapshots must be backed up and their learner records compared before resuming sync with matching content hashes. No test evidence is written into the real learner database.

## Primary teaching references

- https://pandas.pydata.org/docs/getting_started/intro_tutorials/02_read_write.html
- https://pandas.pydata.org/docs/user_guide/groupby.html
- https://pandas.pydata.org/docs/user_guide/merging.html
- https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-getting-started
- https://www.youtube.com/watch?v=opJgMj1IUrc
- https://www.youtube.com/watch?v=VaOhNqNtGGE

Heavy spreadsheet, Python and BI tasks run in the learner's chosen external tool. The Academy itself uses written teaching, bounded existing exercises and small evidence files. No paid subscription is needed for core learning.

## Release gate result

All offline gates passed, including 118 regression tests (227 seconds). Ten browser checks passed. Two one-page vector path certificate previews were exported. Cloud publication is pending restoration of the Cloudflare deployment connection; a live readback still showed the preceding curriculum. Automatic sync is explicitly paused with the ignored upgrade marker. This is a verified local release candidate; cloud delivery remains outstanding.
