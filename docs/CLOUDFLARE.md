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

## Completed Analytics and AI upgrade (31 October 2026)

Analytics source `85b92f1` passed 119 tests and was deployed first as version
`e5f92843-658a-4a14-aad9-6c08744d43e7`. Its 8 modules and 36-lesson path were
verified against a matching local release copy and preserved learner records.
AI source `9f30aee` passed all offline gates with 130 tests and was then deployed
as version `ee704e4e-c50f-4bf8-b9d0-84e696600914`.

All three paths are now available. The two actual copies share curriculum hash
`912f8d27ba0ec6c7772d2b699b06c324dff1290e76ad51c843f2608c2d6e5a2c` and matching
learner digests. Python/SQL cloud checks, stale-upload rejection and unauthenticated
sync rejection passed. The existing Durable Object namespace, owner protection and
public creator verification were retained. Sync resumed after both copies matched.
See [delivery validation](ADDITION_DELIVERY_VALIDATION.md) for evidence and limits.

During future curriculum upgrades, the ignored `.academy-sync/upgrade-paused`
marker prevents automatic and manual snapshot exchange, including explicit
local/cloud choices. Back up both copies and remove it only after comparing their
versions and learner records.

The verified upload route used the authenticated Workers API with Python multipart
modules. To avoid a large connector argument, compressed source-only bundles were
staged in a temporary private KV namespace on the same account, checked against
SHA-256 before upload, then the namespace was deleted. It is not an app binding or
runtime dependency. No database, workspace, backup or device token was uploaded.

The legacy configuration's PythonModule rule was rejected by stock Wrangler 4.156.0
during a CLI check; that CLI was also unauthenticated. The npm deploy sequence above
is therefore not a verified current deployment route. Current Cloudflare Python
documentation describes pywrangler; migrating the working runtime/toolchain was not
part of this curriculum change. Preserve existing module metadata and bindings.
Reference: https://developers.cloudflare.com/workers/languages/python/

## Certificate QR verification

The existing `/verify/*` access policy also permits exact certificate capability
URLs. The Worker returns a minimal public summary only for a newly issued record
that explicitly freezes a verification URL. Private certificate APIs, evidence,
notes and learner routes retain owner protection. Preview links identify an
unissued design. Public GET/HEAD are read-only; other methods are rejected.
See `CERTIFICATE_QR_UPDATE.md` for checks and public-field limits.

The QR certificate update is live as version
`cbf1562e-5991-46e8-a1c1-74880e97406a`, superseding the initial AI deployment
without changing curriculum or learner state.
