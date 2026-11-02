# Profile and cloud preview release

**Live locally, on GitHub and on Cloudflare, verified 1 November 2026.** Application source is `774fbea`; the active Worker version is `24fb135e-2a06-4c01-b047-042c548c5948` at 100% traffic. The content release is `applied-cases-1.2.0`.

Local installations use a full local-owner profile without authentication. Both copies expose Profile through the header, More menu and Settings, with the existing display-name preference and per-course progress. The display name is a synced setting; immutable certificate records retain their issued identity. No account-registration flow or additional learner table is introduced.

Cloud visitors receive three course outlines, two selected introductory lesson samples per course (at most two reading sections each), and one temporary practice activity. The public projection contains no owner progress, Notes, evidence, full lesson bodies, assessment banks or private downloads. Preview and static-asset responses do not instantiate the learner Durable Object; existing public certificate verification can consult it. Appearance changes in guest mode stay in the browser. Pending owner Notes, reading positions and video saves remain pending while in the guest preview.

The canonical hostname's /api Access application retains the existing single-email owner Allow policy and 168-hour session. The more specific /api/sync application retains its bypass rule, with the Worker enforcing the existing bearer token for only snapshot and health. Existing public certificate verification capabilities remain unchanged. The Worker rejects alternate hostnames, requires the exact authenticated owner identity on other private endpoints, and retains origin checks for writes. Identity verification is performed by the Cloudflare Access edge; this Worker identity-header check is not an independent JWT verifier.

Sign-in goes through /api/owner/login and returns to Profile. There is no password stored in the Academy. Sign-out uses Cloudflare's official Access logout, and the UI explains that other Access sessions in the same browser are also ended. The PC installation and device sync remain independent of browser sign-out.

## Validation

- 16 focused Python tests cover public projections, bounded sample sections, fail-closed configuration, path isolation, read-only public routes, exact owner identity, local full access, validated Unicode names, data preservation, private API denials, same-origin writes, device-token scope and alternate host denial.
- 84 browser checks (75 account/preview and 9 session/timer/keyboard edge checks) use disposable local and cloud fixtures. Cloud authentication in this fixture is explicitly mocked; it is not proof of provider SSO. They cover six samples, three outlines, guest private-page locks, no guest writes/playback, persisted names, full local access even with ?preview=1, sign-out rendering, queued video draft retention, and both themes at 1440, 1024, 390 and 320px.
- A separate read-only code audit identified the initial queued-video guest-write problem; it was fixed and the browser test includes its regression.
- 31 locked artwork/certificate/rendering assets retain their protected hashes. The older documented optional-project exemption in backend/certificates.py is unchanged by this account work. Existing course certificate requirements and the whole-Academy requirements remain separate.
- Added compressed CSS/JS/SVG since the pre-Studio baseline: 36,161 bytes, within the approved 100KB allowance.

The full gate passed 263 tests. Live verification passed 24 HTTP edge checks and 14 guest-browser checks, including forged identity-header denials, the tested path variants, bounded samples, no guest writes/playback, mobile fit and public creator verification. The owner login link reached the actual Cloudflare Access sign-in UI. Real owner authentication and logout end-to-end were not performed and no OTP was requested; synthetic sign-in tests are not proof of provider SSO. The application reported no page runtime errors; expected guest HTTP 401 responses and a provider sign-in decorative-image CSP error appeared in the console.

Fresh paired backups and post-deployment reconciliation verified every row in all 17 learner tables and all workspace files unchanged, including six completed lessons and the original selected course. Local/cloud curriculum and learner digests match at cloud revision 18. Sync resumed and reported `synced` at 2026-11-01T01:10:35.338437+00:00. Cloud Python/SQL checks passed; stale uploads and unauthenticated sync were rejected. Temporary source staging was deleted and its absence verified. The existing Durable Object namespace was retained.

The isolated five-sample local loading comparison measured mean readiness of 214.66ms before and 227.70ms after (+6.07%), with decoded resource bytes +4.90%. Different synthetic progress makes this a local diagnostic rather than a cloud/network benchmark. Deployment identifiers, checks and measurement samples are recorded in ACCOUNT_PREVIEW_VALIDATION.json. Wider accessibility conformance and a real owner SSO journey are not claimed.

## Rollback

Restore the previous owner Access application domain/destination from the ignored .academy-sync/access-owner-before-preview.json before reverting to a Worker without this frontdoor. Retain both learner snapshots. Do not recreate the Durable Object namespace or rotate the device credential as part of this UI rollback.
