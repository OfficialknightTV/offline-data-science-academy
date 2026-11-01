# Profile and cloud preview release

Local installations use a full local-owner profile without authentication. Both copies expose Profile through the header, More menu and Settings, with the existing display-name preference and per-course progress. The display name is a synced setting; immutable certificate records retain their issued identity. No account-registration flow or additional learner table is introduced.

Cloud visitors receive three course outlines, two selected introductory lesson samples per course (at most two reading sections each), and one temporary practice activity. The public projection contains no owner progress, Notes, evidence, full lesson bodies, assessment banks or private downloads. Public responses do not instantiate the learner Durable Object. Appearance changes in guest mode stay in the browser. Pending owner Notes, reading positions and video saves remain pending while in the guest preview.

The canonical hostname's /api Access application retains the existing single-email owner Allow policy and 168-hour session. The more specific /api/sync application retains its bypass rule, with the Worker enforcing the existing bearer token for only snapshot and health. Existing public certificate verification capabilities remain unchanged. The Worker rejects alternate hostnames, requires the exact authenticated owner identity on other private endpoints, and retains origin checks for writes. Identity verification is performed by the Cloudflare Access edge; this Worker identity-header check is not an independent JWT verifier.

Sign-in goes through /api/owner/login and returns to Profile. There is no password stored in the Academy. Sign-out uses Cloudflare's official Access logout, and the UI explains that other Access sessions in the same browser are also ended. The PC installation and device sync remain independent of browser sign-out.

## Validation

- 16 focused Python tests cover public projections, bounded sample sections, fail-closed configuration, path isolation, read-only public routes, exact owner identity, local full access, validated Unicode names, data preservation, private API denials, same-origin writes, device-token scope and alternate host denial.
- 84 browser checks (75 account/preview and 9 session/timer/keyboard edge checks) use disposable local and cloud fixtures. Cloud authentication in this fixture is explicitly mocked; it is not proof of provider SSO. They cover six samples, three outlines, guest private-page locks, no guest writes/playback, persisted names, full local access even with ?preview=1, sign-out rendering, queued video draft retention, and both themes at 1440, 1024, 390 and 320px.
- A separate read-only code audit identified the initial queued-video guest-write problem; it was fixed and the browser test includes its regression.
- 31 locked artwork/certificate/rendering assets retain their protected hashes. The older documented optional-project exemption in backend/certificates.py is unchanged by this account work. Existing course certificate requirements and the whole-Academy requirements remain separate.
- Added compressed CSS/JS/SVG since the pre-Studio baseline: 36,161 bytes, within the approved 100KB allowance.

Live edge checks, snapshot reconciliation and deployment identifiers are recorded after publishing in ACCOUNT_PREVIEW_VALIDATION.json. A successful synthetic sign-in is never reported as a real owner authentication.

## Rollback

Restore the previous owner Access application domain/destination from the ignored .academy-sync/access-owner-before-preview.json before reverting to a Worker without this frontdoor. Retain both learner snapshots. Do not recreate the Durable Object namespace or rotate the device credential as part of this UI rollback.
