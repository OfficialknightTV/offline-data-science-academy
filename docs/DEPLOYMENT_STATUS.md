# Academy deployment status

**Core workflow milestone, course repairs, Profile, limited cloud preview and Studio are live. Verified 1 November 2026. Required human checks remain pending; manual accessibility review is deferred.**

- [Cloud Profile](https://offline-data-science-academy.muhammadokouya.workers.dev/#account): visitors can preview three courses, six selected lesson samples and one temporary practice activity. Only the existing owner sign-in unlocks the private Academy.
- Local Profile: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#account. Local access remains full without authentication. Profile, appearance preferences and separate course progress are available on both copies.
- Private case routes after owner sign-in: `#case/shop-revenue-v1`, `#case/sql-join-v1` and `#case/ai-evidence-v1`.
- Isolated synthetic preview: `python scripts/studio_preview.py --case-review` / http://127.0.0.1:8001/#dashboard.
- UI version: `mbani-studio-amber-v1`. Content release: `course-core-2.1.0`.
- Application source: `766bc1d` on `academy/mbani-learning-experience`.
- Worker version: `dbed672e-ecc4-474e-be34-b999efd33577`, 100% traffic.
- Deployment: `7d01e729-9adf-4f04-8bb6-8611c91bfe3c`.
- Source bundle SHA-256: `6b14c61ee2653cb7fd323f965beaa3f3d9e96dfbdea6fa095a13231073591d09`.
- Curriculum hash: `38afa7d4e4a048514226fd9c6118297df485b262a3fd5731800e803a41cf30a7`.
- [GitHub review](https://github.com/OfficialknightTV/offline-data-science-academy/pull/1).

## Access and preservation

Cloudflare Access now protects the canonical hostname's `/api` application with the existing single-owner email policy and 168-hour session. The more-specific device-sync bypass still requires the Worker's bearer credential; public certificate verification remains available. The public preview returns bounded content without opening learner storage. Tested guest requests, forged owner headers and path variants could not access private APIs. There is no signup or password store. Sign-out ends Access sessions in the same browser and does not affect PC access or device sync. Real owner SSO and logout end-to-end were not performed; the live login link reached the provider sign-in UI without requesting an OTP.

Paired local/cloud backups preceded the upgrade. Post-deployment comparison verified every row in all 17 learner tables and all workspace files unchanged, including six completed lessons and the original selected course. Both copies use the same curriculum and learner digest at cloud revision 20. Sync resumed and reported `synced` at 2026-11-01T12:19:31.944997+00:00. The existing Durable Object namespace was retained. Temporary staging was deleted and absence verified. No synthetic learner or certificate was uploaded to the real profile.

Intermittent network timeouts remain an operational limitation. A successful reconciliation establishes the recorded transfer; it does not guarantee uninterrupted connectivity. Local work remains available and the existing sync retries remain in place.

## Validation

The full repository gate passed 288 tests. This core milestone passed 41 isolated browser checks, 29 live HTTP assertions and 14 live guest-browser checks. All 29 deployed modules read back equal. The fresh Analytics route covered 36 lessons, 58 required practices and nine assessments using authored keys. Cold-folder practicals, actual artifact submissions, backup restore and server-reopen recovery passed. An unreviewed capstone remained ineligible and certificate issuance was blocked. Human beginner/pedagogy/owner-authentication/VS Code GUI checks remain pending; manual accessibility is deferred. See CORE_COMPLETION_STATUS.md and CORE_COMPLETION_VALIDATION.json for exact scope and limits.

All 31 locked artwork and certificate document/rendering/verification/export assets retain their protected hashes. The earlier optional-project eligibility exemption remains deliberate and preserves the original 13 whole-Academy project requirements. Course certificates remain separate from the whole-Academy award, and issued records retain their frozen identities and evidence. QR artwork is unchanged.

The preceding releases recorded 36,309 added compressed frontend bytes against the pre-Studio baseline. This milestone adds 480 bytes to app.js and 1,332 bytes in two new SVG diagrams; CSS is unchanged. The combined addition remains below the 100KB allowance. Five alternating same-state samples per version after warm-up measured local readiness -1.94% and decoded resource bytes +0.25%. This is not a cloud performance benchmark or accessibility-conformance claim. Exact evidence and limits are in CORE_COMPLETION_VALIDATION.json.

## Released course-quality units

The latest `course-core-2.1.0` increment implements the whole-corpus review: Bank 2 transfer assessments at 80%, changed-input function grading, private historical attempts/feedback, beginner sequencing, numerical/syntax/source corrections, expanded technical/dashboard examples, external lab fixtures, focused video metadata and clear starter-CSV licensing. Existing attempts are retained, current awards require current-bank evidence, and issued certificates remain frozen. Broader lesson expansion, a real beginner trial and independent human pedagogy review remain open.

- **Shop Revenue v1:** four original stages, 733 raw sales rows, 495 accepted lines, twelve bounded checks and an optional evidence project. Historical validation includes 37 browser checks, 31 native Excel checks and independent SQLite/Decimal reconciliation. Its 102,392-byte starter saved in the retested browser with exact payload and CRC checks. See SHOP_PILOT_RELEASE.md, SHOP_PILOT_VALIDATION.json and SHOP_WORKBOOK_VALIDATION.json.
- **Historical-price SQL investigation:** four changed variants, 249 order lines, 130 price-history records, eight bounded checks and an optional evidence project. Historical validation includes 40 browser checks, 27 focused tests, independent raw-only reconciliation and extracted reproduction on Python 3.14.5 / SQLite 3.50.4. Its 27,612-byte starter passed browser/payload/CRC checks. See SQL_CASE_RELEASE.md and SQL_CASE_VALIDATION.json.
- **AI source-review and offer workshop:** four changed variants, seven existing lesson extensions, ten bounded checks and a nine-artifact optional project covering both services and digital products. Twenty-five focused tests and separate raw-only calendar/Fraction derivation reconcile all 25 requested SKUs and four scenario pairs. The 38,673-byte starter passed browser/payload/CRC checks. See AI_CASE_RELEASE.md.

The roadmap repair remains included: module titles and progress occupy separate left-aligned lines with one chevron. It passed 65 focused assertions across all three courses, five widths and both themes. Cloud source readback confirms the repaired markup. See ROADMAP_LAYOUT_FIX.md and ROADMAP_LAYOUT_FIX.json. Earlier Studio validation remains in STUDIO_VALIDATION.md.

Calc GUI, a real owner-login journey, real learner feedback, independent human pedagogy certification, actual AI model runs, customer validation and income experiments are not claimed. The approved broader Analytics/AI/Data Science quality work remains in progress in MBANI_COURSE_QUALITY_PLAN.md; these three units do not establish a completed rewrite of every lesson.


The current core milestone adds the downloadable kit, complete source-to-output workflows, original local diagrams and twelve AI conversation cases. It removes keyword-based analytical-quality points while preserving historical rows and certificate requirements. START_FRESH_REVIEW.cmd and LOCAL_BEGINNER_WALKTHROUGH.md prepare an isolated actual-person trial. No real owner session was accessed, no OTP was requested/retrieved and no unrelated session was signed out. This is not a 100-percent verification claim.
