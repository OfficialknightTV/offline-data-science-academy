# Local and Cloudflare Academy

The existing Python backend, curriculum, and frontend are shared. The Windows
launcher still serves a local SQLite database. The online app uses a Python
Worker and one SQLite-backed Durable Object for the owner's learner state.
Its availability does not depend on the PC being switched on.

## Open either version

- PC: double-click `START_ACADEMY.cmd`, then open `http://127.0.0.1:8000`.
- Online: open <https://offline-data-science-academy.muhammadokouya.workers.dev>
  and sign in as `muhammadokouya@gmail.com` through Cloudflare Access.
- After installing an update, close and reopen the PC Academy so it loads the
  updated code and starts the sync loop.

## Progress sync and offline work

The running PC Academy checks the cloud every 15 seconds. It uploads PC-only
changes and downloads cloud-only changes. This includes progress, attempts,
notes, assessments, reviews, and files in `workspace/notebooks`,
`workspace/projects`, and `workspace/capstones`.

If both copies changed since the last successful sync, automatic replacement
stops. Open **Cloud sync** on the PC, inspect the two backups if needed, and
choose **Continue with PC progress** or **Continue with cloud progress**.
The other active copy is replaced only after that choice. Snapshot revision
checks reject a stale upload if another device writes during the request.
Append-only human review records cannot be removed or modified by snapshot sync;
a conflicting review history needs manual reconciliation.

Before downloading a cloud copy or resolving a conflict, local snapshots are
retained in `.academy-sync/backups`. Cloud replacements also retain prior
snapshots inside the owner's Durable Object. Existing backup/restore scripts
continue to work. Keep an independent backup before manual recovery.

The current device credential lives only in `.academy-sync/device.json`, which
is excluded from Git and the cloud bundle. It is an application sync credential,
not a Cloudflare account API token. The Worker stores only its SHA-256 digest.
The narrow `/api/sync` Access application delegates authentication to that
credential; other app pages require the owner's Cloudflare Access login.
Do not put the device file in GitHub, screenshots, or shared documents.

Copy the ignored device configuration privately when intentionally pairing
another trusted PC. The GitHub source alone does not contain that credential.
Rotating it requires generating a new local token and updating the Worker's
`SYNC_TOKEN_SHA256` binding, then re-pairing trusted PCs.

## Cloud-specific tools

Python practice uses a bounded interpreter for the same validated beginner
subset, without operating-system subprocesses. The local subprocess runner is
preserved. SQL practice still uses an isolated, read-only SQLite lab.

Jupyter runs on the PC. On the cloud Resources page, download the starter
notebook. Upload project and capstone evidence through their cloud pages,
then enter the uploaded filenames in the existing submission form. Existing
cloud evidence files are preserved; rename revised files before uploading.

Current bounds: 1 MB per evidence upload, 8 MB of synced learner workspace files,
5 MB per JSON snapshot, and a 32 MB uncompressed learner SQLite image. Large
datasets should stay outside the learner workspace. These application limits
can be changed deliberately with matching tests on both runtimes.

## Build, test, and deploy

From the repository root:

```powershell
python scripts\final_validation.py
cd cloudflare
npm install
npm run deploy
```

Wrangler 4.152.0 is pinned. CLI deployment requires authentication to the
configured Cloudflare account. `build.py` packages the existing backend and
authored resources; it never includes the local database, workspace, backups,
or device credential. The built-in Python SDK compatibility flag is explicit.
Runtime resources are materialized after startup because `/tmp` files are not
retained in Cloudflare's deployment snapshot.

Pushing to GitHub stores source changes. Deploy the Worker after code changes;
GitHub pushes are not currently connected to automatic Cloudflare deployments.
When changing curriculum or database schema, update and validate both runtimes
before resuming sync. A curriculum digest mismatch stops sync without replacing
either learner copy.

Production verification must cover owner login protection, rejection of an
unauthenticated sync request, cloud Python and SQL execution, a matching initial
progress snapshot, compare-and-swap conflict rejection, and recovery after a
Worker restart. Human educational and accessibility review requirements in
`RELEASE_VALIDATION.md` continue to apply.

Lesson video bookmarks and watched markers are stored in `video_progress` and
sync with the same learner snapshot. YouTube supplies the streaming media; the
Worker does not download or store video files and needs no YouTube API key.
The sync health response reports catalogue and saved-note counts for deployment
verification. See `VIDEO_SUPPORT.md` for offline behavior and source maintenance.

## Staged Analytics and AI upgrade (31 October 2026)

Analytics has an independently validated source candidate at commit `85b92f1`
(119 tests). The complete AI candidate has a separate isolated validation fixture;
its normal path status remains planned until the Analytics cloud release is verified.
The ignored `.academy-sync/upgrade-paused` marker prevents automatic and manual
snapshot exchange, including explicit local/cloud choices, during this upgrade.
Remove it only after comparing both versions and learner records.

Cloud publishing is currently blocked by the deployment connection. An authenticated
read still reaches the preceding cloud curriculum. No claim is made that the new
paths have been deployed. Existing Access policies and creator verification stay in
place. Restore the existing Cloudflare connection rather than creating a temporary
account or changing access to bypass this release hold.

The previously verified upload route uses Python modules through the authenticated
Workers API. The legacy configuration's PythonModule rule was rejected by stock
Wrangler 4.156.0 during a CLI check; that CLI was also unauthenticated. The npm deploy
sequence above is therefore not a verified current deployment route. Current
Cloudflare Python documentation describes pywrangler; migrating the existing working
runtime/toolchain has not been attempted as part of this curriculum change. Preserve
the existing module metadata and bindings when using the restored deployment route.
Reference: https://developers.cloudflare.com/workers/languages/python/
