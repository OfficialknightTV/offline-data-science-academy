# Video support validation — 2026-10-30

## Scope

59 authored lessons have one focused reference each, using 33 source videos.
Creator identity/title readback is recorded in `VIDEO_SOURCE_CHECKS.json` and the
mapping in `VIDEO_COVERAGE.md`. This establishes source metadata and topic fit,
not an end-to-end viewing review of every video or complete coverage of every
lesson objective. The cards state where a video supplies broader context.

## Passed checks

- Full offline release gate: **110 regression tests** plus documentation, Windows
  installation, content, educational-content screen, accessibility shell,
  startup, JavaScript syntax and lesson-rendering checks.
- Six new tests cover exact catalogue coverage, unsafe/broken references and
  chapter ranges, prerequisite access, request validation, idempotent viewing
  records, absence of completion/mastery side effects, and snapshot restore.
- Seventeen browser assertions passed against the isolated
  `.academy-sync/video-preview.db`. They cover creator credit, no YouTube
  requests before Watch, placement inside the lesson before practice, timestamp
  validation, bookmark and watched persistence, offline controls, browser save
  queue/reconnect, unchanged certificate/completion counts, all 59 cards, SQL
  dialect notes and phone layout.
- Five additional browser assertions passed after the final player refinements:
  a blocked SDK offers retry, the external link survives, manual bookmarking
  still saves, leaving removes the player, and rapid navigation retains only the
  latest lesson enhancements. Total: **22 browser assertions**.
- Rapid lesson navigation is serialized, with stale-route checks before
  enhancements. It no longer mixes pending quick checks or video cards between
  lesson pages.
- Live Bro Code player API connected. Muted playback advanced from 361 seconds
  to approximately 372 seconds in the variables segment; automatic save recorded
  372. Reload restored `6:12`, and the external YouTube link used `t=372` without
  preloading another player. The test used the fixture DB, never the real learner.
- Desktop, phone and actual playback screenshots were inspected. The player
  retains its visible controls, starts with autoplay disabled and uses an origin
  referrer. API-load and player-connect timeouts retain the external link and
  manual bookmark controls. Final JavaScript syntax checks passed after these
  fallback refinements.

## Deployment and preservation

Cloudflare deployment: `728bc463aab140dabaaad8e5e07af8bf`.

Pre-upgrade local and cloud snapshots matched at cloud revision 4 and were saved
under the ignored `.academy-sync/` folder before the update. The local migration
to schema 18 preserved every prior learner row and workspace file exactly,
retained six completed lessons, and added an empty `video_progress` table. All
synthetic viewing notes and completed-lesson fixtures remained in the isolated
preview database.

Live `cloudflare/verify.py` readback passed at cloud revision **5**: 59 video
lessons, 33 sources and zero real saved viewing notes; Python returned 22, SQL
passed, curriculum and local/cloud learner digests matched, the recovered
snapshot passed integrity checks, stale writes returned 409 and unauthenticated
sync returned 401. The installed PC copy also reported `synced` after restart.

## Limits

YouTube loaded slowly during the browser checks; the player eventually connected
and actual playback/saving passed. Regional restrictions, creator settings,
connection speed and future removals can still affect playback. All 33 sources
passed metadata checks; only the selected Bro Code embed was exercised through
actual streaming in this pass. Formal screen-reader acceptance and a separate
physical-phone playback check remain unverified. Viewing notes are self-reported
study support and do not alter certificate eligibility.
