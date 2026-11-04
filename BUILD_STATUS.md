# Build status

Last updated: 2026-11-04

The Academy is being delivered incrementally. A phase marked complete has been tested; a planned curriculum title is not presented as completed lesson content.

Agent reviews are optional quality checks. Direct implementation and verification continue even when no agent capacity is available.

## Pending build

2026-11-04 iOS 2.4.1 build 4: the Home header now uses the approved metallic
MBANI wordmark exported at its original aspect ratio. The master artwork is
unchanged. Mac run `41886452375` ended before any build/test steps: GitHub
reported that it could not acquire a hosted runner after multiple attempts.
Retry run `41889217542` targets source `60ac90c` and is awaiting a runner.
Native validation remains pending; no build 4 IPA is claimed ready yet. The
required changelog check and release archive process are in place. Fifteen
superseded iOS artifacts/evidence folders were moved into
`outputs/ios/obsolete/before-build-3/`, retaining validated build 3 in the main
output folder. Nine completed download fragments were removed.

## Latest verified increment

2026-11-04 iOS brand restoration, 2.4.1 build 3: restored the existing Learning
Studio charcoal/card/silver/amber palette and Home composition in native UIKit,
retaining Liquid Glass navigation. The app starts in the branded Dark appearance
once and retains later explicit appearance choices. Hosted run `41802001326`
compiled source `0c3be0a` with Xcode 27.1, passed all four native simulator tests
and twenty staging/packaging checks, and verified one-page creator PDF sharing.
Actual Home/Courses/Practice/Workspace screenshots were visually inspected.
The saved unsigned ARM64 IPA is 21,524,595 bytes, SHA256
`ea592cb0f86c913dbf290768d1b6da5494ed84f5819419fc41a84c328c56e2af`.
All 70 native binaries, 427 resource hashes and 31 protected source files were
verified; website/PC/backend sources remain unchanged. Apple signing and physical
iPhone checks remain pending. See `docs/IOS_NATIVE_VALIDATION.json`.

2026-11-04 native iPhone interface, 2.4.1 build 2: Home, Courses, lesson reading,
Practice, Workspace, Notes, Settings and catalogue navigation now use UIKit;
lesson text uses TextKit. The iOS-only UI uses Xcode 27.1/iPhoneOS 27.1 SDK
controls. The full four-test native suite passed on iPhone 17 in run
`41776825577` at `17ae8a1`; the final selected-answer contrast fix passed its
focused practice regression and visual review in run `41777860108` at `86f4002`.
Twenty Mac packaging checks, 39 Windows Python checks (three POSIX skips) and
20 JavaScript bridge checks passed. Native section-position/Notes persistence,
SQL/choice grading, portrait/landscape layout and one-page PDF sharing were
exercised. The final unsigned ARM64 IPA is saved under `outputs/ios/` and its
SHA256 is `bc6939d60ac3d9976ce9ac111e8ca053e948696c4d59968165e8391f989c0914`.
All 70 native binaries, 427 bundled resource hashes and 31 protected source
hashes were verified. Website/PC/backend source is unchanged. YouTube opens
separately with manual viewing records; documents and some advanced tool forms
still use explicit web views. Apple signing and physical-device checks remain
pending. See `docs/IOS_NATIVE_VALIDATION.json` and `docs/IOS_NATIVE_INTERFACE.md`.

2026-11-04 iPhone device packaging: hosted Mac run `41754069331` built source
`9149c299a017fe2c5367bbd75d8aed5e29128816` with Xcode 16.4 and the iPhoneOS
18.5 SDK. All 20 staging/IPA packaging tests passed. The resulting Release ARM64
IPA targets iOS 16+, contains 3,533 bundle entries and passed Mach-O platform,
archive and permission checks. Its size is 21,307,569 bytes; SHA256 is
`387809b496c1eaf9c26ab725cf90a5eb142a68198556605842c84c63202558f7`.
It is explicitly unsigned: no Apple provisioning profile or device installation
is claimed. All 31 protected artwork/certificate source hashes remain unchanged.
The download is saved under `outputs/ios/`; its hosted ZIP and IPA hashes,
all 70 native binaries and 427 bundled resource hashes were verified locally.
See `docs/IOS_IPA_VALIDATION.json` and `mobile/ios/README.md` for the repeatable
device build and signing boundary.

2026-11-02 iOS preparation: native iPhone/iPad project, bundled Python runtime,
socket-free shared backend, mobile file exports, backup restore/recovery and
MBANI app assets are saved under `mobile/ios`. All 50portable component checks,
seven additional isolated phone-size browser checks and both native simulator
smokes passed. Hosted Mac run `41408857434` compiled source `ad3b524`, tested
navigation/reopen and native PDF sharing, and verified/rendered the exported
one-page portrait creator certificate. Notebook bundles now include their CSV
and provenance; import/generation/restore quotas keep accepted evidence within
backup limits. The original simulator artifact finished downloading and its
SHA256 matches GitHub. All 31locked artwork/certificate source hashes remain
unchanged. Physical-device signing and checks remain pending; no installable
signed IPA is claimed. See `mobile/ios/README.md` and
`docs/IOS_PREPARATION_VALIDATION.json` for evidence and limits.

2026-10-30 video support: all 59 lessons now have focused video cards backed by
33 source videos, with Bro Code preferred for matching programming/data topics.
Creator identities and titles were confirmed through YouTube oEmbed; chapter
lists and the original StatQuest index informed the mappings. Cards include
compatibility guidance and an original practice prompt. Click-to-load embedding,
manual/automatic bookmarks, optional watched markers and offline browser save
recovery work without an API key. Schema 18 includes viewing notes in existing
backups and sync. The full offline gate passed 110 tests; twenty-two browser
assertions passed across all 59 lesson cards. Actual muted Bro Code playback
advanced and saved its position, which survived reload. Cloudflare deployment
`728bc463aab140dabaaad8e5e07af8bf` contains this implementation. All previously
saved learner rows and workspace files were unchanged by the migration, with six
real completed lessons retained and no synthetic viewing notes in the real DB.
See `docs/VIDEO_SUPPORT.md`, `docs/VIDEO_COVERAGE.md` and
`docs/VIDEO_VALIDATION.md` for scope and evidence.

2026-10-30 certificates: course and whole-Academy completion gates, immutable
evidence records, private print/JSON downloads, and an explicitly published
MBANI creator record for Merveille Okouya Mbani. The creator certificate records
Codex assistance and twelve inspected creations with no project links. Its QR
was independently decoded and the public registry verified without login;
private learner APIs still redirect to owner authentication. The full offline
gate passed 104 tests and thirteen focused certificate browser checks passed on
an isolated fixture database. Schema 17 and Cloudflare deployment
`b96aeaa2a29b4ca6b25a91335db528ab` preserved all six real completed lessons;
local/cloud learner-state digests match. Print masters are one-page vector PDFs
with embedded fonts, plus visually inspected 600 DPI PNGs. See
`docs/CERTIFICATES.md` and `docs/CERTIFICATE_VALIDATION.md`.

2026-10-30 MBANI learning experience: dedicated dashboard, searchable/filterable course cards and outlines, lesson navigation and inline checks, coding laboratory filters, accessible saved appearance/reading preferences, portable backup export and locked MBANI-only vector master. Five foundation lessons were expanded and five optional practice checks added. Current coverage is 19 levels, 59 lessons, 105 exercises, 9 datasets and 11 projects. The full gate passed 93 tests; 39 browser checks plus focused true/false, fill-in and keyboard-exit checks passed. The Cloudflare curriculum upgrade preserved all six real completed lessons and the learner-state digest. Work is delivered on `academy/mbani-learning-experience`; historical increments below retain their original scope and dates. See `docs/LEARNING_EXPERIENCE_REPORT.md` and `docs/LEARNING_EXPERIENCE_VALIDATION.md` for evidence and remaining limits.

2026-09-13 Portfolio & Career foundations increment: Level 18 now contains honest evidence inventory, inspectable local README/case-study, and review/interview-evidence lessons, with eight exercises and a prerequisite-gated practical checkpoint. The content distinguishes local artifacts and self-attestation from external approval, credentials, client work, publishing permission, or employability. An independent lifecycle audit corrected the beginner directory map, made Jupyter start in a visible local command window with a real Ctrl+C close path, and added `py -3` launcher fallback. The strengthened full offline release gate passed: 79 regression tests plus documentation, Windows installation, content, educational, accessibility, health, frontend, and lesson-rendering checks.

2026-09-13 Professional Data Science foundations increment: Level 17 now contains decision-ready problem framing, evidence-readiness/decision briefs, and ethical-review/communication lessons, with six exercises and a prerequisite-gated practical checkpoint. The content preserves distinctions between descriptive evidence, interpretation, recommendations, authorization, and ethical review. Full offline validation passed with 78 regression tests and all automated release gates.

2026-09-12 MLOps foundations increment: Level 16 now contains release-contract/monitoring and rollback/incident lessons, with four exercises and a prerequisite-gated practical checkpoint. The content distinguishes classroom records from real release, deployment, telemetry, approval, or rollback actions. Full offline validation passed with 77 regression tests and all automated release gates.

2026-09-12 Data Engineering foundations increment: Level 15 now contains data contracts/row validation, stage reconciliation, and provenance/rerun lessons, with six exercises and a prerequisite-gated practical checkpoint. The content explicitly keeps numeric checks, lineage manifests, and count reconciliation separate from claims about source rights, timing, semantic correctness, or production reliability. Full offline validation passed with 76 regression tests and all automated release gates.

2026-09-12 AI & Modern ML foundations increment: Level 14 now contains embeddings/retrieval boundaries, transparent pipeline/citation handling, and retrieval evaluation/safety lessons, with six exercises and a prerequisite-gated practical checkpoint. The release-level availability test now selects a currently planned level dynamically, avoiding stale assumptions as curriculum levels are released. Full offline validation passed with 75 regression tests and all automated release gates.

2026-09-12 Deep Learning foundations increment: Level 13 now contains neural-unit arithmetic, activation/output boundaries, and loss/validation/overfitting lessons, with six exercises and a prerequisite-gated practical checkpoint. The content explicitly distinguishes a classroom hard threshold from a differentiable training activation and keeps model outputs separate from action claims. Full offline release validation passed: 74 regression tests and all documentation, installation, content, educational, accessibility, health, frontend, and lesson-rendering gates.

2026-09-12 NLP foundations increment: Level 12 now contains text representation, transparent token routing, and error-analysis lessons, with six exercises and a prerequisite-gated practical checkpoint. Exercises deliberately use supplied pre-tokenized data within the constrained runner and state their privacy, language, timing, and human-review limits. Full offline release validation passed after this increment: 73 regression tests plus documentation, Windows install, content, educational, accessibility, health, frontend, and lesson-rendering gates.

2026-09-12 release verification: the complete offline release gate passed with 72 regression tests after the ML Engineering checkpoint workflow was added. The gate covered learner documentation, Windows installation verification, content and educational-content QA, static accessibility QA, Academy health, frontend syntax, lesson rendering, and the regression suite. Browser-level acceptance, clean-machine learner acceptance, human educational review, and broader curriculum completion remain open.

ML Engineering comparison increment: three lessons and five graded exercises now cover feature contracts, repeatable preparation, and experiment comparisons. Latest content QA reports 36 lessons and 58 exercises. All three ML Engineering Python reference calculations and Academy health passed. The comparison exercise uses fresh inputs and a separate population-coverage question. A practical assessment checkpoint and full regression rerun for this curriculum increment remain outstanding.

ML Engineering initial path now contains feature contracts and repeatable pipelines, with three graded exercises covering numerical contract checks, frozen preparation application, and rerun diagnosis. Current content QA: 35 lessons, 56 exercises. Both Python reference solutions execute successfully through the constrained runner; Academy health passes. This is initial coverage; model comparison, tuning, full pipelines, and broader curriculum remain unfinished.

2026-09-12 lesson display: replaced regex-wide formatting with block-first rendering so SQL, PowerShell, and Python fences preserve source and blank lines. Numbered instructions and bullets now use list elements; inline code and raw HTML are escaped. The release gate now runs the renderer regression script. Checks passed across all 33 lesson bodies and their 24 fenced code blocks, plus explicit formatting cases, frontend syntax, and static accessibility checks. Visual browser acceptance remains unverified.

2026-09-10 practice increment: added training-only imputation code practice and an independent all-missing-feature policy question to the reproducible-evaluation lesson. Current content QA reports 33 lessons and 53 exercises. The new reference program passed the constrained runner with `8.0`, `8.0`, `80`; Academy health passed. Output matching remains bounded calculation evidence, not proof of a general leak-free pipeline.

2026-09-10 verification: all automated offline release gates passed with 71 regression tests after the backup changes. The reproducible-evaluation lesson now includes training-only missing-value preparation, a worked executable example, failure diagnosis, and independent practice. Its example returned the documented `4.0`, `4.0`, `100` output through the constrained runner, and the educational content screen passed after the lesson edit. Browser and human acceptance gates remain open.

2026-09-10 learner-data increment: backup format 5 includes capstone workspace evidence and hashes. Restore recovers capstone snapshots and preserves current capstones when loading formats 1–4. Damaged capstone payloads and duplicate archive paths are rejected before replacement. Safety-copy timestamps include microseconds to avoid routine same-second overwrites. Three targeted restore regressions passed; a full release rerun for this increment remains pending.

The next SQL increment adds three lessons after joins (missing values, CTEs, window functions), the applied-ML increment adds three lessons, three exercises, and a practical checkpoint, and the first time-series increment adds two lessons, three exercises, and a practical checkpoint for order-aware baselines. Released coverage is now 33 lessons, 51 exercises, and five assessments. Reference solutions run against the existing disposable retail database or constrained Python runner. Human-review recording now verifies current artifact size, hash, and path containment for both projects and capstones; missing or changed evidence requires resubmission. A Windows `START_ACADEMY.cmd` launcher provides a visible server window and manual browser address.

### Previous statistics increment

The released content now contains 25 lessons, 39 exercises, and two assessments. The statistics addition covers distributions, approximate confidence intervals, and hypothesis/experiment reasoning, with five exercises and a gated checkpoint. Independent review corrected misleading dataset links, changed checkpoint calculation inputs, and restricted arithmetic evidence to descriptive-rate calculation rather than experiment design. This is an introductory inference cluster; advanced statistics coverage remains incomplete.

Notebook template creation now refuses to overwrite learner work. Desktop navigation retains visible keyboard focus styling and route announcements; dataset tables have scrolling containers. Source checks do not establish browser or assistive-technology acceptance. The full offline gate passed 60 tests before the final statistics review corrections; post-review verification is recorded separately below.

Post-review verification: the regression suite now contains 69 tests; content QA reports 33 lessons, 51 exercises, 10 actual exercise/dataset links, nine datasets, and 11 projects. The new ML and time-series calculations pass the constrained runner and the educational content screen; fresh checkpoint and time-order tests validate their authored outputs.

| Phase | Status | Current scope |
| --- | --- | --- |
| 1 - Foundation | COMPLETE | Local app, SQLite migrations, dashboard, starter lessons, persistent progress, beginner learner operations documentation, Windows installation verifier, and integrity-checked snapshot backup/restore with safety copies. |
| 2 - Curriculum Engine | IN PROGRESS | All 19 levels now have an authored, prerequisite-linked local path (56 lessons and 98 exercises), including initial foundations in advanced ML, AI, data engineering, MLOps, professional practice, and portfolio evidence. Authored content validates IDs, links, files, prerequisites, and cycles. Breadth, depth, and human educational review remain incremental. |
| 3 - Python Learning Environment | IN PROGRESS | Constrained beginner Python practice has isolated temporary workspaces plus AST, source, loop, output, and timeout limits; OS-level isolation and broader environments remain pending. |
| 4 - SQL Environment | IN PROGRESS | Phase 4A creates a disposable local SQLite lab per attempt, permits only read-only SELECT/WITH queries, limits query work/results, and never opens the Academy database. |
| 5 - Exercise Engine | IN PROGRESS | Structured exercise validation, multiple choice, true/false, fill-in, constrained Python, and isolated SQL practice exist with hints, grading, attempts, and feedback. |
| 6 - Quiz & Assessment Engine | IN PROGRESS | Local assessment catalog, answer-hiding delivery, prerequisite gates, a single persisted in-progress attempt, server-enforced time limits, immutable attempt version snapshots, per-question results, pass thresholds, and isolated practical Python/SQL checks with practical mastery evidence are implemented; review controls and broader practical assessment coverage remain pending. |
| 7 - Dataset System | IN PROGRESS | A local validated dataset catalog, schema/data dictionary metadata, license/source labels, README, CSV preview, and nine graded dataset-linked exercises now cover every shipped dataset; broader datasets and richer notebook workflows remain pending. |
| 8 - Jupyter Integration | IN PROGRESS | Local Jupyter availability detection, learner Resources access, explicit local launch, and a learner-copyable sales-analysis notebook whose two code cells execute against the six-row synthetic dataset are implemented; broader notebook authoring and environment coverage remain pending. |
| 9 - Project Engine | IN PROGRESS | Validated local project catalog, learner checklist/reflection persistence, learner submission UI, visible rubric guidance, immutable evidence-backed artifact submissions with hashes, conservative structural checks, and append-only self-attested human-review records tied to an exact submission manifest are implemented. These records do not certify analysis; substantive review practice and graduated project tiers remain pending. |
| 10 - Mastery Engine | IN PROGRESS | Immutable weighted exercise/assessment evidence, derived skill bands, weak-area detection, API, and learner progress view are implemented. Strong status requires two distinct independent successful tasks plus a later successful review; qualification gates across the curriculum and project rubric evidence remain pending. |
| 11 - Adaptive Learning | IN PROGRESS | Explainable next-lesson and weak-skill practice recommendations plus persisted spaced-review scheduling are implemented; the Progress view now surfaces due review skills with a direct practice path, and health checks protect that route. Recovery paths and difficulty adjustment remain pending. |
| 12 - Notes & Search | IN PROGRESS | Local note/tag persistence and SQLite full-text search across lessons, exercises, projects, datasets, and notes are implemented; the learner Notes screen now filters by tag and attachment type. Deeper search polish remains pending. |
| 13 - Offline AI Tutor | DEFERRED | Ollama has been removed from this installation. The Academy provides built-in lessons, progressive hints, practice feedback, notes, and recommendations without an AI-model dependency. |
| 14 - Advanced Curriculum Content | IN PROGRESS | The released offline ML path now includes problem framing, baseline/model choice, leakage-aware splits, confusion-matrix thresholds, reproducible evaluation, and an initial time-series baseline path, with executable majority-baseline, accuracy, frozen-rule, metric, and time-aware practice plus safety boundaries. Broader local model training, richer practice, and validated evaluation workflows remain pending. |
| 15 - Beginner Projects | IN PROGRESS | Guided local sales, student-performance, and movie-catalog projects now have documented synthetic datasets, evidence-backed artifact submissions, and an authored 0-3 human-review rubric; broader exercise linkage and substantive reviewer availability remain pending. |
| 16 - Intermediate Projects | COMPLETE | Seven independent, prerequisite-gated local projects are available: SQL sales plus customer churn, segmentation, fraud-review triage, marketing analysis, sales-forecast baseline, and credit-risk review. Each has synthetic local data, evidence artifact requirements, a learner checklist, and explicit safety boundaries for high-impact domains. |
| 17 - Advanced Projects | IN PROGRESS | A professional decision-ready analysis project with reproducible-analysis and stakeholder-brief artifacts is available, with the same authored human-review rubric and immutable review-record path; substantive reviewer availability remains pending. |
| 18 - Capstone System | IN PROGRESS | Two structured, prerequisite-gated portfolio capstones (decision-ready analysis and SQL decision brief) have learner-facing local routes for requirements, gates, evidence submission, distinct-file integrity checks, and append-only human-review records tied to the exact submission manifest. Presentation assessment and substantive reviewer availability remain pending. |
| 19 - Professional / Career Track | IN PROGRESS | A prerequisite-linked Portfolio & Career lesson path, local GitHub/README/case-study templates, interview prompts, and case practice are available. Learners can save career-practice responses as tagged local evidence notes. Completion records and self-attested review remain bounded local evidence; substantive portfolio review remains pending. |
| 20 - Quality Assurance | IN PROGRESS | Offline content QA checks structured content, local Markdown links, released prerequisite paths, project cycles, exercise dataset references, and authored human-review rubrics. An educational content screen now checks every released lesson for explanatory structure, procedural guidance, and a self-check cue. The clean-database health gate verifies learner catalogs, career content, capstones, the capstone frontend route, assessment start/submit, project gating, and capstone gating. An offline accessibility gate checks document language, responsive metadata, navigation names, mobile-menu semantics, and keyboard focus styling; the current suite contains 69 regression tests. Browser-level and full human educational review remain pending. |
| 21 - Final Polish | IN PROGRESS | Desktop sidebar navigation, keyboard focus styling, due-review visibility, and a frontend offline/server-unavailable error state are implemented; broader desktop-browser polish and visual review remain pending. |
| 22 - Final Validation | IN PROGRESS | `scripts/final_validation.py` now runs the learner documentation gate, Windows installation verifier, content QA, accessibility QA, Academy health, frontend syntax, and the full regression suite as one offline release gate. `docs/RELEASE_VALIDATION.md` records what that evidence proves and the remaining clean-Windows, browser, educational, and human-rubric review requirements. |

## Next implementation order

**Current release evidence:** The six Phase 16 domain briefs, two capstone routes, authored 0-3 human-review rubrics with immutable local review records, timed/versioned assessment lifecycle, released ML foundations path, expanded career practice, clean-database HTTP learner smoke check, content QA, health check, and live-route checks are implemented and verified. The Academy is still not a complete course: curriculum breadth, notebook execution validation, substantive reviewer availability, browser-level accessibility/polish review, and final release validation remain open.

1. Expand and release the next curriculum modules with executable practice, especially advanced statistics, SQL, and ML.
2. Build substantive review practice and notebook execution validation without overstating review records as certification.
3. Complete accessibility, polish, offline simulation, and final release validation with honest status updates.

## Product context

The full product scope, system boundaries, learner context, data ownership, curriculum context, and delivery sequence are documented in [docs/FULL_BUILD_BLUEPRINT.md](docs/FULL_BUILD_BLUEPRINT.md).
