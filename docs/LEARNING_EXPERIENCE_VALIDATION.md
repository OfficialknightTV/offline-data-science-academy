# Verified release checks - 30 October 2026

- PASS: full release gate, including Windows installation/startup checks, content QA, educational structure screen, accessibility shell, clean-database health, JavaScript syntax, lesson renderer and **93 regression tests**.
- PASS: **39 browser checks** on an isolated learner database, with non-local requests blocked. Coverage includes dashboard, catalogue filters, course outline, embedded question feedback, saved completion, Python and SQL grading, draft/theme persistence, accessibility preferences, backup download and all principal routes.
- PASS: focused browser checks for true/false buttons, fill-in answers and Tab leaving the editor, with no runtime errors.
- PASS: narrow layouts at 390 x 844; desktop at 1440 x 1000; dashboard and catalogue have no horizontal overflow. Screenshots were visually inspected.
- PASS: real cloud snapshot hydrated against the updated curriculum with the same learner-state digest; real local/cloud progress retains **6 of 59 completed lessons**.
- PASS: live cloud Python/SQL, curriculum equality, learner digest equality, SQLite snapshot validation, stale-write rejection and unauthenticated-sync rejection.
- PASS: portable ZIP export restored to a temporary database/workspace with matching learner-state digest and evidence bytes.
- PASS: locked MBANI parent SVG has ten vector paths, zero raster images, zero font dependencies and zero external dependencies; master and app copies match the supplied source bytes.

The final regression suite took 277 seconds. New tests cover safe curriculum hydration, mismatch rejection despite equal progress, preference persistence/validation and backup recovery. Subsequent frontend refinements were checked with syntax, renderer and focused browser checks.

Cloudflare deployment: `ed011cac175f41d2842f21b961336eb2`. The protected app remains at https://offline-data-science-academy.muhammadokouya.workers.dev. Local startup remains `START_ACADEMY.cmd`. Source work is delivered on `academy/mbani-learning-experience`; main is preserved for review.

Browser QA is local with external requests blocked, not a physical network-disconnection test. The protected Cloudflare learner UI was not exercised through an owner login in the automated browser; the deployed Python/SQL/sync runtime was verified using the paired device credential. The local browser uses the same frontend bundle. A screen-reader audit, a clean-machine installation and substantive human curriculum review remain outstanding.

The ZIP download uses the synced-workspace limits; for a larger local workspace, use the existing `scripts/backup_learner_data.py` tool. Unsubmitted browser drafts do not sync. All demonstrations in the screenshots use isolated test progress.

The cloud bundler also verifies that locked SVG bytes, including original line endings, match the source. Git attributes disable artwork line-ending conversion and whitespace rewriting.
