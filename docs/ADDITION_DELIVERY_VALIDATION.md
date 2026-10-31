# Analytics and AI addition: delivery validation

Recorded 31 October 2026 (Africa/Johannesburg). This records an implementation candidate and its observed deployment state. Cloud release is incomplete.

## Current copies

| Copy | Verified state |
|---|---|
| Installed PC app | Running at http://127.0.0.1:8000; 93 authored lessons, 69 released. Data Science and Analytics available. AI path and its canonical level remain planned. |
| Analytics source | Independently releasable commit `85b92f1694b9f0d6d3af054781ef9a27313a08e4`, pushed to the existing GitHub branch and read back. |
| AI source | All 24 written modules, learner tools, practice, checkpoints, final and portfolio authored. Release hold retained until Analytics cloud verification. |
| Cloudflare | Authenticated readback returns the preceding 59-lesson curriculum. Python calculation and SQL checks pass. The new paths are not deployed. |
| Deployment connection | Cloudflare connector returns `UNAUTHORIZED`: "This app connection requires reauthentication. Reconnect the app and try again." |
| Sync | Explicitly paused with the ignored `.academy-sync/upgrade-paused` marker. Both learner copies remain retained. |

GitHub source is on `academy/mbani-learning-experience` in pull request [#1](https://github.com/OfficialknightTV/offline-data-science-academy/pull/1). A push does not deploy this Worker automatically.

## Automated and browser evidence

| Check | Observed result |
|---|---|
| Exact Analytics source, full offline gate | 119 tests passed; content, education structure, accessibility shell, health, syntax and lesson renderer passed. |
| Complete released AI fixture, full offline gate | 130 tests passed in 166.383 seconds; every offline gate passed. Both AI level and path are released only inside this isolated fixture. |
| Planned AI release hold | Full default-state gate passed (127 tests at that stage, one positive issuance case skipped); subsequent 17 focused path/AI tests passed with the same deliberate skip. Positive issuance is covered in the complete fixture. |
| Analytics browser journeys | 10 checks passed, including path entry, shared progress, assessments, desktop and mobile. |
| AI browser journeys | 19 workshop/library checks, 12 lesson/context/certificate checks, five worksheet-record checks and one initial-request recovery check passed. |
| Total focused browser checks | 47 passed, using isolated learner databases. The deliberately failed API requests produced expected browser network errors and preserved recoverable drafts. |
| Public creator verification | Seven live HTTP checks passed: public page/record/HEAD, immutable digest, POST rejection, unknown/private record rejection and Access protection for private routes. |
| Latest small UI changes | Node syntax and focused draft/new-record browser checks passed after the full candidate gate. |

Log locations are ignored local QA artifacts under `.academy-sync/`: `analytics-standalone-gate.log`, `ai-final-candidate-gate.log`, `ai-planned-release-hold-tests.log`, `analytics-browser-qa*`, `ai-browser-qa.log`, `ai-browser-qa-2.log`, `ai-records-qa.log`, `ai-recovery-qa.log` and `public-certificate-check.json`. Synthetic submissions, completions and issued certificates exist only in test fixtures.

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

## Remaining cloud rollout

1. Reconnect the existing Cloudflare integration. Keep the current Worker, learner credential, Durable Object binding, Access policies and public creator route.
2. Back up both learner copies again. Use the exact Analytics source candidate for the first cloud release, and verify its curriculum hash, paths, access rules and learner state against the matching local release copy.
3. Keep sync paused throughout any period where the actual PC copy and cloud curriculum differ. The current authored AI tree has a different digest from Analytics-only source; Analytics cloud verification alone does not authorize removing the pause.
4. After Analytics verification, publish the complete AI candidate by releasing both its canonical curriculum level and path. Validate the same source locally and in the cloud, including all learner records and certificate policies.
5. Remove the pause only after the actual PC and cloud have matching curriculum versions and preserved learner digests; verify resumed sync. Record the cloud deployment version and live checks here.

No cloud upload, matching-version sync recovery or new live certificate issuance is claimed by this report.
