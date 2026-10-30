# MBANI Data Academy implementation report

Build date: 30 October 2026. Branch: `academy/mbani-learning-experience`.

## Existing system and decisions

The app retains its standard-library Python HTTP backend, SQLite learner database, static JavaScript frontend, 19 curriculum levels, assessment engine, local Python safe runner, isolated SQL lab, evidence workspaces, notes, spaced reviews and backup/restore tools. Cloudflare reuses those services through a Python Worker and an owner-specific Durable Object. Learner records and device credentials remain outside Git.

The dashboard already supported continuation and recommendations. This release extends those services rather than creating a second progress model. Six real completed lessons were present before the update. Browser QA uses a separate database on port 8001.

## Reference analysis

The review used Programming Hub's [official website](https://programminghub.io/), [Android listing](https://play.google.com/store/apps/details?id=com.freeit.java) and [iOS listing](https://apps.apple.com/us/app/programming-hub-learn-coding/id1049691226). Published course discovery, short interactive lessons, code examples and compiler practice suggest a useful progression from discovery to explanation, practice and feedback. These are public descriptions; the native Android/iOS applications and their animation behavior were not tested.

Adopted patterns include a prominent resume action, discoverable course cards, visible completion, checks beside explanations, direct access to practice and clear feedback. The desktop sidebar, daily study plan, evidence-based mastery and monochrome MBANI design are original implementations. No proprietary code, course content or artwork was copied. Certificates and subscriptions are excluded.

## Implemented experience

- Dashboard: continue learning, curriculum completion, daily learn/recall/apply plan, recommendations, current courses, persisted recent activity, exercises solved, submitted projects and qualified mastery count.
- Catalogue: 19 course cards with descriptions, completion bars, search, stage/progress filters and prerequisite-aware course outlines. Stage grouping is a navigation aid, not accreditation.
- Lessons: all existing content retained; five foundation lessons have additional worked scenarios and checks. Direct practice links, embedded multiple-choice checks, an interactive path illustration, course overview and previous/next navigation are available.
- Coding laboratory: Python, SQL and knowledge-task filters; existing grading, output, hints, selected-answer feedback, recent attempts and effort-gated worked solutions. Unsubmitted answers are cached in the current browser; submitted attempts sync.
- Projects, assessments and portfolio: existing timed checkpoints, evidence submissions, milestones, rubric and append-only human review flows remain accessible through the sidebar and learning views.
- Settings: system/light/dark appearance, larger lesson text, reduced motion, storage/notes summary, portable ZIP download, CLI restore instructions and cloud sync controls. Preferences live in SQLite and participate in sync.
- Brand: the supplied MBANI-only wordmark and approved icon are preserved unchanged. `brand/MBANI_PARENT_MASTER.svg` has ten outlined vector paths and no font, raster or external dependency. Hash manifests lock its identity.

Content totals: 19 levels, 59 lessons, 105 exercises, 9 datasets and 11 projects. Five new foundation checks are explicitly optional, preserving established completion records and existing gates.

## State protection

Local database/workspace and cloud snapshots were backed up before changing versions. Cloud startup now hydrates its saved learner snapshot before reseeding the current curriculum; the previous durable payload is retained before an upgrade is persisted. Devices reject differing curriculum versions even when learner digests match. Network snapshots still require matching schemas, validated paths, integrity/digest checks and preservation of existing human reviews.

Core learning on the installed PC requires no external API, CDN, font, subscription or account. Optional sync never blocks local reading or grading. Cloudflare use requires a connection; the online site is not a fully offline browser runtime. Jupyter remains an optional PC tool. Cloud Python intentionally supports a bounded beginner subset rather than arbitrary packages.

## Repeatable validation

Run `python scripts/final_validation.py` for the existing release gates. New tests cover curriculum upgrades preserving learner state, version mismatch rejection, validated/synced preferences, and portable backup recovery. Also run `node --check` for `frontend/experience.js`, `frontend/theme.js` and `frontend/cloud.js`.

For browser QA, start an isolated `create_server(8001, Path('.academy-sync/browser-validation.db'))` with a fresh test database. Open it in Playwright CLI and run `scripts/browser_validation.js` using `run-code --filename`. It checks catalogue filters, inline questions, completion, local Python/SQL grading, cached drafts/themes, reading preferences, downloads and principal routes at desktop/mobile sizes while blocking external requests. Never run this QA against the real learner database.

Screenshots in `docs/previews/` show isolated demonstration state, not the owner's learning record. Final verified results are recorded in `docs/LEARNING_EXPERIENCE_VALIDATION.md`.

## Installation and recovery

Keep the checkout on the development branch. With Python installed, run `START_ACADEMY.cmd` or `python -m backend.app`, then open `http://127.0.0.1:8000`. Stop with Ctrl+C and restart after updates. Use Appearance above the workspace; Settings includes backup download. For restore, close the app, run `python scripts/restore_learner_data.py "C:/path/to/backup.zip"`, then restart. The restore tool validates the archive and preserves current data before replacement. See `docs/LEARNER_ACCESS.md` and `docs/CLOUDFLARE.md` for complete instructions.

## Remaining limits and recommendations

- Tests verify structure, behavior and data preservation, not teaching quality or professional competence. All 19 levels are represented, but some contain only one or two lessons. Advanced depth should grow through reviewed practical material.
- Foundation explanations were expanded in this release. Interactive illustrations are concentrated in the first lesson. Add topic-specific diagrams and independent projects after learner feedback.
- Keyboard focus, labels, neutral contrast tokens and narrow layouts were checked; a formal screen-reader and WCAG audit remains outstanding.
- Browser QA blocks external requests while allowing localhost; it does not physically disconnect Windows networking. Installing optional Jupyter/packages may require connectivity.
- Sync compares whole snapshots and retains conflicts; it does not merge simultaneous assessment work. Both copies must use the same curriculum version.
- Device pairing remains owner-specific. No additional learner account system was introduced.
