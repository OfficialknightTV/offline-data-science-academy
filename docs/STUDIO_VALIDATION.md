# MBANI Learning Studio validation

Reviewed 31 October 2026. UI version: `mbani-studio-amber-v1`.

The warm amber Studio is implemented across the existing Academy. The connected Analytics preview includes Dashboard, Courses, the eight-module course overview, guided lessons, Practice and Project review. All three existing courses retain their canonical lesson IDs and shared completion records. The separate course-quality rewrite in `MBANI_COURSE_QUALITY_PLAN.md` remains a proposal; this release changes the workspace and reading interactions.

## Verified behaviour

- **PASS — complete release gate:** 147 regression tests; Windows installation/startup, content, educational structure, accessibility shell, health, JavaScript syntax and all 93 lesson-rendering checks. All 78 fenced code blocks remain intact.
- **PASS — 95 connected browser assertions:** fresh disposable learner, six connected screens at 1440/1024/390/320 CSS pixels in light/dark themes, single-pane reading, one lesson fetch, saved position/reload, unknown-section fallback, failed-save recovery, Notes keyboard focus and draft recovery, practice state, click-to-load video bookmarks, AI video suppression, separate file checks/submission/human review, cloud upload query handling and delayed-save/navigation races. The earlier shell review also passed 84 navigation/focus assertions.
- **PASS — content preservation:** every nonblank source line of all 93 lessons is retained by the section splitter, apart from the page title already rendered outside the section. Real H2 headings create sections; headings in matching code fences do not. Introductory prose, nested headings and references stay with their section. Original lesson bodies remain in the API.
- **PASS — evidence boundaries:** reading and Review create no completion or assessment attempt. Existing prerequisite/exercise checks and certificate requirements remain authoritative. Automatic project checks are labelled as file/structure checks, without a quality percentage. Human/self-attested review is a separate explicit record for an immutable submission.
- **PASS — preservation:** all 32 protected artwork, certificate rendering/issuance/verification sources, creator record and certificate exports match their pre-Studio SHA-256 hashes. No curriculum content, certificate rules, QR artwork or issued certificate record is changed.

`tests/test_reading_positions.py` covers section IDs/fences/collisions, all-lesson preservation, access gates, cursor no-ops, timestamps and snapshot round trips. `tests/browser/README.md` documents a disposable preview and repeatable connected checks. These checks refuse to mutate a server without the synthetic-fixture response marker.

## Lightweight operation and performance

- No runtime dependency, database table, web font, image library or icon CDN was added. Static Lucide SVG licence notices are in the sprite and `STUDIO_ICON_LICENSE.md`; the course motifs are original lightweight SVG.
- Additional compressed CSS/JavaScript/SVG: **26,347 bytes** versus the 100,000-byte budget. Even the total compressed size of all changed/new files in those categories is **71,208 bytes**.
- Same-machine, fresh Analytics learner, 1440px/light, five warm reloads: baseline median readiness **167.9ms**, Studio **199.0ms** (**+18.5%**, below the 20% investigation threshold). API requests remain six. Raw runs, API payload sizes and methodology are in `STUDIO_VALIDATION.json`.
- These local measurements include automation/frame scheduling and are not Cloudflare latency or Core Web Vitals measurements. Large certificate exports are still separate from normal app loading.
- Connected layout checks initiated no external requests. Player loading requires an explicit click; AI lessons have no player mount. No AI API calls, model downloads or installations were introduced.

## Accessibility checks and limits

Checks cover labelled controls/status messages, explicit feedback labels/icons, keyboard-visible focus, More/Notes dialog focus containment and Escape restoration, 44px controls, mobile content controls, 17px/1.7 lesson text, the preserved 19px large-text preference and bounded reading width. Code, expanded optional-video controls and horizontally scrollable dataset tables were checked at 320px in both themes.

The 720px reflow check simulates the CSS layout width of a 1440px window at 200% zoom. It is not an independent manual browser-zoom or screen-reader audit and does not establish whole-site WCAG conformance. Relevant reference: [WCAG 2.2](https://www.w3.org/TR/WCAG22/) criteria for colour, resize/reflow, keyboard, focus, target size, labels and status messages. Icon licensing was checked against the [Lucide licence](https://lucide.dev/license).

## Preview and delivery

The screenshots in `studio/` use synthetic learner activity. Production learner backups, deployment staging and detailed local logs are ignored by Git. The cloud learner UI uses the same bundled frontend checked locally; owner-login browser testing is recorded separately from device-authenticated runtime/sync verification.

Studio is live at the canonical site. The exact version and live preservation checks are recorded in `DEPLOYMENT_STATUS.md` and `studio-release-20261031.json`. Existing Cloudflare Access and public creator-verification policies are retained. The local/cloud rollout uses backups and a sync pause until both versions and records are verified.
