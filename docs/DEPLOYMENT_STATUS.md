# Academy deployment status

**Studio is live and synced. Verified 31 October 2026.**

- Canonical website: https://offline-data-science-academy.muhammadokouya.workers.dev/#dashboard
- Local installation: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#dashboard
- Isolated synthetic preview: `python scripts/studio_preview.py` / http://127.0.0.1:8001/#dashboard
- UI version on both copies: `mbani-studio-amber-v1`.
- Cloudflare Worker version: `ece4b4d5-036a-4c11-ac97-00900f28be50` at 100%.
- Cloudflare deployment: `a290d4bc-95f0-4d0f-b08e-86e260696c2d`.
- Application source commit: `3cb8d3e` on `academy/mbani-learning-experience`.
- Source review: https://github.com/OfficialknightTV/offline-data-science-academy/pull/1

Fresh local/cloud backups were taken before release. All 17 learner tables and workspace evidence were compared with the backups and preserved. The learner still has six completed lessons and no issued learning certificates. Curriculum and learner digests match across both copies; sync is resumed at revision 14. The existing Durable Object namespace and access policy are retained. Temporary deployment staging has been deleted.

Live verification passed Python, SQL, guided sections/reading-position readiness, curriculum and learner equality, stale-upload rejection, unauthenticated-sync rejection and public creator verification. All 32 protected artwork/certificate source and export hashes match. No test learner or synthetic certificate was uploaded to the real cloud profile.

The release gate passed 147 regression tests. The disposable preview passed 95 connected browser assertions. See `STUDIO_VALIDATION.md`, `STUDIO_VALIDATION.json` and `studio-release-20261031.json` for evidence, measurements and the limits of the accessibility/browser checks. The deployed cloud bundle matches the frontend exercised locally; an owner-login cloud UI session was not automated.

The course-quality rewrite proposal remains in `MBANI_COURSE_QUALITY_PLAN.md`; this release implements the approved Studio workspace design.
