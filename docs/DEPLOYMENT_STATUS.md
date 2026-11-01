# Academy deployment status

**Course quality repairs, Profile, limited cloud preview, Studio and three original case units are live. Verified 1 November 2026.**

- [Cloud Profile](https://offline-data-science-academy.muhammadokouya.workers.dev/#account): visitors can preview three courses, six selected lesson samples and one temporary practice activity. Only the existing owner sign-in unlocks the private Academy.
- Local Profile: `START_ACADEMY.cmd` / http://127.0.0.1:8000/#account. Local access remains full without authentication. Profile, appearance preferences and separate course progress are available on both copies.
- Private case routes after owner sign-in: `#case/shop-revenue-v1`, `#case/sql-join-v1` and `#case/ai-evidence-v1`.
- Isolated synthetic preview: `python scripts/studio_preview.py --case-review` / http://127.0.0.1:8001/#dashboard.
- UI version: `mbani-studio-amber-v1`. Content release: `course-quality-2.0.0`.
- Application source: `93edece` on `academy/mbani-learning-experience`.
- Worker version: `0ec908ac-5fd7-40e9-805e-48eb518fc68c`, 100% traffic.
- Deployment: `8af70f62-41e7-4c54-b407-c1cd8d9728a1`.
- Source bundle SHA-256: `94898055f4a521c04dd3cf36ffc78f31811aa0c0772f58a554233227ed887b5e`.
- Curriculum hash: `e251a933bd62fb14c1632fc37299be2821cdcdebf377883baac81941474b5973`.
- [GitHub review](https://github.com/OfficialknightTV/offline-data-science-academy/pull/1).

## Access and preservation

Cloudflare Access now protects the canonical hostname's `/api` application with the existing single-owner email policy and 168-hour session. The more-specific device-sync bypass still requires the Worker's bearer credential; public certificate verification remains available. The public preview returns bounded content without opening learner storage. Tested guest requests, forged owner headers and path variants could not access private APIs. There is no signup or password store. Sign-out ends Access sessions in the same browser and does not affect PC access or device sync. Real owner SSO and logout end-to-end were not performed; the live login link reached the provider sign-in UI without requesting an OTP.

Paired local/cloud backups preceded the upgrade. Post-deployment comparison verified every row in all 17 learner tables and all workspace files unchanged, including six completed lessons and the original selected course. Both copies use the same curriculum and learner digest at cloud revision 19. Sync resumed and reported `synced` at 2026-11-01T07:13:43.184150+00:00. The existing Durable Object namespace was retained. Temporary staging was deleted and absence verified. No synthetic learner or certificate was uploaded to the real profile.

Intermittent network timeouts remain an operational limitation. A successful reconciliation establishes the recorded transfer; it does not guarantee uninterrupted connectivity. Local work remains available and the existing sync retries remain in place.

## Validation

The full repository gate passed 276 tests. The current repair release passed 29 isolated browser checks, 25 live HTTP edge assertions and 14 live guest-browser assertions. Earlier account/session/AI-case/roadmap browser results remain recorded in their release artifacts; they were not all repeated for this increment. All 28 deployed source modules were read back equal to the tested bundle. Cloud Python/SQL, curriculum/progress equality, stale-upload rejection, unauthenticated-sync rejection and public creator verification passed. New assessment history denies guest access.

All 31 locked artwork and certificate document/rendering/verification/export assets retain their protected hashes. The earlier optional-project eligibility exemption remains deliberate and preserves the original 13 whole-Academy project requirements. Course certificates remain separate from the whole-Academy award, and issued records retain their frozen identities and evidence. QR artwork is unchanged.

The previous Studio/account release recorded 36,161 added compressed CSS/JS/SVG bytes against its pre-Studio baseline, within the 100KB allowance. This repair adds another 148 normalized compressed bytes to app.js; CSS is unchanged. Five alternating samples per version after warm-up, using isolated copies of the same learner state, measured mean readiness -0.25% and decoded resource bytes +0.13%. This is a local comparison, not a cloud/network benchmark or accessibility-conformance claim. See COURSE_QUALITY_RELEASE.md and COURSE_QUALITY_VALIDATION.json for current evidence and limits.

## Released course-quality units

The latest `course-quality-2.0.0` increment implements the whole-corpus review: Bank 2 transfer assessments at 80%, changed-input function grading, private historical attempts/feedback, beginner sequencing, numerical/syntax/source corrections, expanded technical/dashboard examples, external lab fixtures, focused video metadata and clear starter-CSV licensing. Existing attempts are retained, current awards require current-bank evidence, and issued certificates remain frozen. Broader lesson expansion, a real beginner trial and independent human pedagogy review remain open.

- **Shop Revenue v1:** four original stages, 733 raw sales rows, 495 accepted lines, twelve bounded checks and an optional evidence project. Historical validation includes 37 browser checks, 31 native Excel checks and independent SQLite/Decimal reconciliation. Its 102,392-byte starter saved in the retested browser with exact payload and CRC checks. See SHOP_PILOT_RELEASE.md, SHOP_PILOT_VALIDATION.json and SHOP_WORKBOOK_VALIDATION.json.
- **Historical-price SQL investigation:** four changed variants, 249 order lines, 130 price-history records, eight bounded checks and an optional evidence project. Historical validation includes 40 browser checks, 27 focused tests, independent raw-only reconciliation and extracted reproduction on Python 3.14.5 / SQLite 3.50.4. Its 27,612-byte starter passed browser/payload/CRC checks. See SQL_CASE_RELEASE.md and SQL_CASE_VALIDATION.json.
- **AI source-review and offer workshop:** four changed variants, seven existing lesson extensions, ten bounded checks and a nine-artifact optional project covering both services and digital products. Twenty-five focused tests and separate raw-only calendar/Fraction derivation reconcile all 25 requested SKUs and four scenario pairs. The 38,673-byte starter passed browser/payload/CRC checks. See AI_CASE_RELEASE.md.

The roadmap repair remains included: module titles and progress occupy separate left-aligned lines with one chevron. It passed 65 focused assertions across all three courses, five widths and both themes. Cloud source readback confirms the repaired markup. See ROADMAP_LAYOUT_FIX.md and ROADMAP_LAYOUT_FIX.json. Earlier Studio validation remains in STUDIO_VALIDATION.md.

Calc GUI, a real owner-login journey, real learner feedback, independent human pedagogy certification, actual AI model runs, customer validation and income experiments are not claimed. The approved broader Analytics/AI/Data Science quality work remains in progress in MBANI_COURSE_QUALITY_PLAN.md; these three units do not establish a completed rewrite of every lesson.
