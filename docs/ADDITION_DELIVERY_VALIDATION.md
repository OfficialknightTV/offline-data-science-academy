# Analytics and AI addition: delivery validation

Recorded 31 October 2026 (Africa/Johannesburg). Both additions are deployed. Analytics was verified before the AI release. Local/cloud versions and learner records match, and sync has resumed.

## Current copies

| Copy | Verified state |
|---|---|
| Installed PC app | Running at http://127.0.0.1:8000; 93 released lessons. Data Science, Data Analytics and AI Masterclass are available. |
| Analytics source | Independently releasable commit `85b92f1694b9f0d6d3af054781ef9a27313a08e4`, pushed to the existing GitHub branch and read back. |
| AI source | Released source `9f30aee`: all 24 written modules, learner tools, practice, checkpoints, final and portfolio available. |
| Cloudflare | Authenticated readback confirms 93 lessons and all three paths. Python/SQL pass; source curriculum and learner digests match the PC copy. |
| Deployment connection | Reauthenticated successfully; both uploads completed through the existing account and Worker. |
| Sync | Upgrade pause removed after verification. PC reports `synced`; both learner copies retained and unchanged. |

GitHub source is on `academy/mbani-learning-experience` in pull request [#1](https://github.com/OfficialknightTV/offline-data-science-academy/pull/1). A push does not deploy this Worker automatically.

## Automated and browser evidence

| Check | Observed result |
|---|---|
| Exact Analytics source, full offline gate | 119 tests passed; content, education structure, accessibility shell, health, syntax and lesson renderer passed. |
| Complete released AI fixture, full offline gate | 130 tests passed in 166.383 seconds; every offline gate passed. The fixture exercised both AI level and path as released. |
| Released source, full offline gate | 130 tests passed in 211.869 seconds; every offline gate passed before AI upload. |
| Earlier planned AI release hold | Full default-state gate passed (127 tests at that stage, one positive issuance case skipped); subsequent 17 focused path/AI tests passed with the same deliberate skip. Positive issuance is covered in the complete fixture. |
| Analytics browser journeys | 10 checks passed, including path entry, shared progress, assessments, desktop and mobile. |
| AI browser journeys | 19 workshop/library checks, 12 lesson/context/certificate checks, five worksheet-record checks and one initial-request recovery check passed. |
| Total focused browser checks | 47 passed, using isolated learner databases. The deliberately failed API requests produced expected browser network errors and preserved recoverable drafts. |
| Public creator verification | Seven live HTTP checks passed: public page/record/HEAD, immutable digest, POST rejection, unknown/private record rejection and Access protection for private routes. |
| Latest small UI changes | Node syntax and focused draft/new-record browser checks passed after the full candidate gate. |

Log locations are ignored local QA artifacts under `.academy-sync/`: `analytics-standalone-gate.log`, `ai-final-candidate-gate.log`, `ai-production-release-gate.log`, `final-cloud-verification.log`, `final-release-verification.json`, `ai-planned-release-hold-tests.log`, `analytics-browser-qa*`, `ai-browser-qa.log`, `ai-browser-qa-2.log`, `ai-records-qa.log`, `ai-recovery-qa.log` and `public-certificate-check.json`. Synthetic submissions, completions and issued certificates exist only in test fixtures.

The checks cover fresh Analytics access without unrelated Science sequencing, AI introduction without technical prerequisites when released, advanced prerequisites, canonical shared progress, accessible recommendations, 80 percent thresholds, required calculation failures, incomplete evidence, recorded rubric manifests, repeated issuance, frozen evidence and historical records. AI-only lessons have no video assignments; shared videos and bookmarks remain available in Science/Analytics contexts and are suppressed in AI context. AI pages initiated no external AI calls, playback, installation or model download in the browser checks.

## Preservation

Before upgrades, local and cloud snapshots were saved outside Git in `.academy-sync/`. A final read-only comparison confirmed all 17 learner tables and the learner workspace are unchanged from the saved pre-AI local state; current cloud and local learner digests match despite different curriculum digests. The real learner retains six completed lessons and zero issued learning certificates. Test evidence has not been inserted into that profile.

The locked SVG master, frontend copy and supplied original have identical SHA-256:

`78b9d207ef1d5425bddf3ae41ac1c8d567c2b84827c9f9170d3e899a3e16879f`

Existing engineering prerequisites and the creator certificate record are unchanged. Existing creator verification remains reachable publicly while learner records remain protected.

## Certificate output

Four new design previews cover Data Science, Analytics, AI Masterclass and the three-path Academy. Each PDF is one vector page with embedded fonts and no raster images. Separate lossless 600 DPI PNGs measure 7016 by 4958 pixels. PDF sizes are approximately 137-140 KB; PNGs approximately 535-582 KB. Flat artwork compresses efficiently; the files are not padded to an arbitrary size. SHA-256, exact dimensions and font checks are recorded in [the export manifest](../output/pdf/path-certificate-export-manifest.json).

These are marked design previews, not issued qualifications. New issued records freeze requirements and evidence. Self-reviewed work is labelled self-attested, with no claim of independent professional certification. The public creator record is preserved separately. High-resolution exports are not bundled into the app.

## Measured limits

Five warm localhost dashboard reloads with fresh synthetic profiles gave a previous median of 126 ms (125-134) and candidate median of 112 ms (111-143). Initial API requests were 11 versus six, transferring 105261 versus 99719 bytes. These local observations include automation/frame scheduling; they are not Cloudflare latency or formal Core Web Vitals.

Seven published small Python calculation blocks and the fixed convolution arithmetic were checked. External scikit-learn and PyTorch package examples were not executed with those frameworks; no large training run, benchmark, customer sale or income outcome is claimed. Creator written companions/public descriptions and current official documentation were used with limitations recorded in the research register. Full playback of every supporting video and its chapter boundaries is not independently verified. Independent human pedagogy and clean-account installation review remain subject to the repository's existing release-review process.

## Completed cloud rollout

1. The existing Cloudflare connection was restored. Fresh backups confirmed matching learner records before either upload.
2. Analytics commit `85b92f1` was deployed and verified first, including its matching local release copy. Cloud version `e5f92843-658a-4a14-aad9-6c08744d43e7` was created at 02:38:41 UTC.
3. Both AI release flags were enabled. Released source `9f30aee` passed all offline gates, was pushed to GitHub, then deployed. The initial AI version `ee704e4e-c50f-4bf8-b9d0-84e696600914` was created at 02:44:39 UTC and initially served 100 percent of traffic.
4. Live checks confirmed 93 lessons and all three paths, Python and SQL execution, identical curriculum hash and learner digest, rejected stale upload and rejected unauthenticated sync. All seven creator/access HTTP checks passed again after AI deployment.
5. All 17 learner tables and workspace files matched the pre-rollout backup. The real learner still has six completed lessons and zero issued learning certificates. Locked SVG bytes and the existing Durable Object namespace were preserved.
6. Only after these comparisons, the upgrade pause was removed. The PC reported synced at 02:45:38 UTC; cloud revision was 10. The temporary private deployment-staging namespace was deleted. It adds no app dependency.

Matching curriculum SHA-256: `912f8d27ba0ec6c7772d2b699b06c324dff1290e76ad51c843f2608c2d6e5a2c`.

Live private learner pages retain owner authentication. The focused browser journeys used isolated local copies; a fresh human login and independent educational review are not represented as completed by these API checks. No new real learning certificate was issued during release verification. See [machine-readable release evidence](academy-release-20261031.json).

## Subsequent certificate update

The initial release above was followed by the separate course/Academy certificate
and vector QR update. Current certificate source is `c0b3ebe`, deployed as version
`cbf1562e-5991-46e8-a1c1-74880e97406a`. Curriculum and learner evidence remain
unchanged; sync is restored. See [the certificate release checks](CERTIFICATE_QR_UPDATE.md).
The earlier API, test and performance observations above retain their original scope.
