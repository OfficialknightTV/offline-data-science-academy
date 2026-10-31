# Academy deployment status

**Studio, the Analytics shop pilot and the shared SQL investigation are live. Verified 1 November 2026.**

- Website: https://offline-data-science-academy.muhammadokouya.workers.dev/#dashboard
- SQL investigation: https://offline-data-science-academy.muhammadokouya.workers.dev/#case/sql-join-v1
- Shop investigation: https://offline-data-science-academy.muhammadokouya.workers.dev/#case/shop-revenue-v1
- Local installation: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#dashboard
- Isolated synthetic preview: `python scripts/studio_preview.py --case-review` / http://127.0.0.1:8001/#dashboard
- UI version: `mbani-studio-amber-v1`. Content release: `applied-cases-1.1.0`.
- Worker version: `28d3fe99-9c44-4134-936f-b0269b54d945` at 100%.
- Deployment: `dea8de5f-7387-4c78-a75e-de6f487cddc6`.
- Application source: `c885a6d` on `academy/mbani-learning-experience`.
- Review: https://github.com/OfficialknightTV/offline-data-science-academy/pull/1

Fresh local/cloud backups preceded deployment. All 17 learner tables and workspace evidence were retained. The PC acquired ordinary navigation/course/reading-position changes while paused; the cloud still matched the old checkpoint. Those newer PC records were backed up and uploaded through the existing optimistic-concurrency sync. The subsequent SQL release retained both copies exactly; both snapshots match at revision 17, with six completed lessons and no issued learning certificates. Sync is resumed. Intermittent connection timeouts remain; the app retains local work and automatically retries. The matching readback is evidence of the successful transfer, not a guarantee of uninterrupted connectivity.

Live verification passed Python, SQL, the exact complete case-asset fingerprint, curriculum/learner equality, stale-upload rejection, unauthenticated-sync rejection and public creator verification. The existing Durable Object namespace and access policy are retained. Temporary staging was deleted. No synthetic learner/certificate was uploaded to the real profile.

The complete gate passed 222 tests, including 27 new numerical/failure/cache tests for SQL. The SQL unit passed 40 browser checks, separate raw-only reconciliation of all 249 order lines and 130 history records, and portable Python 3.14.5 / SQLite 3.50.4 reproduction. Its starter is 27,612 bytes. The new case passed 37 connected synthetic browser checks in both themes at 1440/1024/390/320px, 31 native Excel checks and an independent SQLite/Decimal reconciliation of all 733 raw rows and 495 accepted lines. Extracted reference reproduction works without the repository. The starter archive is 102,392 bytes; answer resources are separate. All 31 locked artwork/certificate document/rendering/verification/export hashes remain unchanged. One eligibility module deliberately excludes the new optional project, preserving the original 13 whole-Academy project requirements; migration tests compare all original requirements with a frozen fixture.

The initial pilot controlled browser canceled disk saves. In the SQL-release retest, both starter archives saved in the real browser with correct filenames and exact bytes matching the HTTP payload/CRC; the earlier record remains historical. Calc GUI, learner participation, independent human pedagogy review and an owner-login cloud UI journey were not executed. See `SQL_CASE_RELEASE.md`, `SQL_CASE_VALIDATION.json`, `sql-case-release-20261101.json`, `SHOP_PILOT_RELEASE.md`, `SHOP_PILOT_VALIDATION.json`, `SHOP_WORKBOOK_VALIDATION.json` and `shop-pilot-release-20261031.json` for evidence and limits. The earlier Studio's 95 browser assertions and design/performance evidence remain in `STUDIO_VALIDATION.md`.

The approved course-quality work continues in `MBANI_COURSE_QUALITY_PLAN.md`. The shop pilot and the SQL investigation are complete released units; further Analytics, AI and Data Science improvements are still pending.
