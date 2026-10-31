# Academy deployment status

**Studio, the Analytics shop pilot and the shared SQL investigation are live. Verified 1 November 2026.**

- Website: https://offline-data-science-academy.muhammadokouya.workers.dev/#dashboard
- SQL investigation: https://offline-data-science-academy.muhammadokouya.workers.dev/#case/sql-join-v1
- Shop investigation: https://offline-data-science-academy.muhammadokouya.workers.dev/#case/shop-revenue-v1
- Local installation: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#dashboard
- Isolated synthetic preview: `python scripts/studio_preview.py --case-review` / http://127.0.0.1:8001/#dashboard
- UI version: `mbani-studio-amber-v1`. Content release: `applied-cases-1.1.0`.
- Worker version: `c48d6b11-b2e0-4926-8e29-e4e954a2ab62` at 100%.
- Deployment: `7701a930-b72a-4607-b7e3-0585d68648c0`.
- Application source: `05d188c` on `academy/mbani-learning-experience`.
- Review: https://github.com/OfficialknightTV/offline-data-science-academy/pull/1

Fresh local/cloud backups preceded deployment. All 17 learner tables and workspace evidence were retained. The PC acquired ordinary navigation/course/reading-position changes while paused; the cloud still matched the old checkpoint. Those newer PC records were backed up and uploaded through the existing optimistic-concurrency sync. The subsequent SQL release retained both copies exactly; both snapshots match at revision 17, with six completed lessons and no issued learning certificates. Sync is resumed. Intermittent connection timeouts remain; the app retains local work and automatically retries. The matching readback is evidence of the successful transfer, not a guarantee of uninterrupted connectivity.

Live verification passed Python, SQL, the exact complete case-asset fingerprint, curriculum/learner equality, stale-upload rejection, unauthenticated-sync rejection and public creator verification. The existing Durable Object namespace and access policy are retained. Temporary staging was deleted. No synthetic learner/certificate was uploaded to the real profile.

The complete gate passed 222 tests, including 27 new numerical/failure/cache tests for SQL. The SQL unit passed 40 browser checks, separate raw-only reconciliation of all 249 order lines and 130 history records, and portable Python 3.14.5 / SQLite 3.50.4 reproduction. Its starter is 27,612 bytes. The new case passed 37 connected synthetic browser checks in both themes at 1440/1024/390/320px, 31 native Excel checks and an independent SQLite/Decimal reconciliation of all 733 raw rows and 495 accepted lines. Extracted reference reproduction works without the repository. The starter archive is 102,392 bytes; answer resources are separate. All 31 locked artwork/certificate document/rendering/verification/export hashes remain unchanged. One eligibility module deliberately excludes the new optional project, preserving the original 13 whole-Academy project requirements; migration tests compare all original requirements with a frozen fixture.

The initial pilot controlled browser canceled disk saves. In the SQL-release retest, both starter archives saved in the real browser with correct filenames and exact bytes matching the HTTP payload/CRC; the earlier record remains historical. Calc GUI, learner participation, independent human pedagogy review and an owner-login cloud UI journey were not executed. See `SQL_CASE_RELEASE.md`, `SQL_CASE_VALIDATION.json`, `sql-case-release-20261101.json`, `SHOP_PILOT_RELEASE.md`, `SHOP_PILOT_VALIDATION.json`, `SHOP_WORKBOOK_VALIDATION.json` and `shop-pilot-release-20261031.json` for evidence and limits. The earlier Studio's 95 browser assertions and design/performance evidence remain in `STUDIO_VALIDATION.md`.

The approved course-quality work continues in `MBANI_COURSE_QUALITY_PLAN.md`. The shop pilot and the SQL investigation are complete released units; further Analytics, AI and Data Science improvements are still pending.

The roadmap header repair is live on this version: titles/progress use separate left-aligned lines and one native-state chevron. It passed 65 focused browser assertions across all three courses at 1920/1440/1024/390/320px in both themes, plus the full 222-test gate. Cloudflare source readback confirms the text column/cache marker and absence of the old duplicate indicator. Fresh backups and exact learner/workspace comparisons passed; sync is restored. See ROADMAP_LAYOUT_FIX.md and ROADMAP_LAYOUT_FIX.json.
