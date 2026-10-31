# Academy deployment status

**Studio and the original Analytics shop pilot are live. Verified 31 October 2026.**

- Website: https://offline-data-science-academy.muhammadokouya.workers.dev/#dashboard
- Shop investigation: https://offline-data-science-academy.muhammadokouya.workers.dev/#case/shop-revenue-v1
- Local installation: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#dashboard
- Isolated synthetic preview: `python scripts/studio_preview.py --case-review` / http://127.0.0.1:8001/#dashboard
- UI version: `mbani-studio-amber-v1`. Content release: `shop-pilot-1.0.0`.
- Worker version: `8f0eedc2-9df7-4c0a-a24f-f074205fc1df` at 100%.
- Deployment: `005b4982-1fdd-496f-88cc-dc928cc29c74`.
- Application source: `f66c23b` on `academy/mbani-learning-experience`.
- Review: https://github.com/OfficialknightTV/offline-data-science-academy/pull/1

Fresh local/cloud backups preceded deployment. All 17 learner tables and workspace evidence were retained. The PC acquired ordinary navigation/course/reading-position changes while paused; the cloud still matched the old checkpoint. Those newer PC records were backed up and uploaded through the existing optimistic-concurrency sync. Both snapshots match at revision 16, with six completed lessons and no issued learning certificates. Sync is resumed. Intermittent connection timeouts remain; the app retains local work and automatically retries. The matching readback is evidence of the successful transfer, not a guarantee of uninterrupted connectivity.

Live verification passed Python, SQL, the exact complete case-asset fingerprint, curriculum/learner equality, stale-upload rejection, unauthenticated-sync rejection and public creator verification. The existing Durable Object namespace and access policy are retained. Temporary staging was deleted. No synthetic learner/certificate was uploaded to the real profile.

The complete gate passed 195 tests. The new case passed 37 connected synthetic browser checks in both themes at 1440/1024/390/320px, 31 native Excel checks and an independent SQLite/Decimal reconciliation of all 733 raw rows and 495 accepted lines. Extracted reference reproduction works without the repository. The starter archive is 102,392 bytes; answer resources are separate. All 31 locked artwork/certificate document/rendering/verification/export hashes remain unchanged. One eligibility module deliberately excludes the new optional project, preserving the original 13 whole-Academy project requirements; migration tests compare all original requirements with a frozen fixture.

The Playwright-controlled browser canceled disk saves and reported `bundle.txt`; HTTP ZIP payloads, correct filename headers and CRC were verified separately. Calc GUI, learner participation, independent human pedagogy review and an owner-login cloud UI journey were not executed. See `SHOP_PILOT_RELEASE.md`, `SHOP_PILOT_VALIDATION.json`, `SHOP_WORKBOOK_VALIDATION.json` and `shop-pilot-release-20261031.json` for evidence and limits. The earlier Studio's 95 browser assertions and design/performance evidence remain in `STUDIO_VALIDATION.md`.

The approved course-quality work continues in `MBANI_COURSE_QUALITY_PLAN.md`. The shop pilot is the first complete released unit; broader Analytics, AI and Data Science improvements are still pending.
