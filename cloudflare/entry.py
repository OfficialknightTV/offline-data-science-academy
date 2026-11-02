"""Owner-only Academy on Workers; durable snapshots survive isolate eviction."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import zlib

from workers import DurableObject, Response, WorkerEntrypoint
from resources import FILES
from backend import cloud_preview

ROOT = Path("/tmp/academy")
os.environ["ACADEMY_PROJECT_ROOT"] = str(ROOT)
def install_resources():
    # /tmp is deliberately excluded from the deployment's Python snapshot.
    # Materialize resources when the live Durable Object starts, after import.
    for name, body in FILES.items():
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name == "frontend/index.html":
            body = body.replace('<html lang=', '<html data-runtime="cloud" lang=', 1)
        path.write_text(body, encoding="utf-8")

from backend.app import initialise_database
from backend.config import DATABASE_PATH, LEARNER_WORKSPACE, CONTENT_DIR
from backend.cloud_snapshot import capture, restore, hydrate_saved, canonical, curriculum_digest, MAX_SNAPSHOT_BYTES
from backend.transport import InProcessHandler
from backend import services, portable_runner, jupyter, lesson_sections, case_packs

# Runtime selection happens once, never from learner input.
services.run_python = portable_runner.run
def bundled_content_hash():
    digest = hashlib.sha256()
    for name, body in sorted(FILES.items()):
        if name.startswith("content/"):
            digest.update(name[len("content/"):].encode())
            digest.update(b"\0")
            digest.update(body.encode("utf-8").replace(b"\r\n", b"\n"))
    return digest.hexdigest()


CONTENT_HASH = bundled_content_hash()


def reply(payload, status=200):
    return Response(json.dumps(payload), status=status,
        headers={"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"})


class AcademyLearner(DurableObject):
    def __init__(self, ctx, env):
        super().__init__(ctx, env)
        install_resources()
        self.sql = ctx.storage.sql
        self.sql.exec("CREATE TABLE IF NOT EXISTS academy_state (id INTEGER PRIMARY KEY, revision INTEGER NOT NULL, payload TEXT)")
        self.sql.exec("INSERT OR IGNORE INTO academy_state VALUES (1, 0, NULL)")
        self.sql.exec("CREATE TABLE IF NOT EXISTS academy_backups (revision INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        record = self.sql.exec("SELECT revision,COALESCE(payload, '') AS payload FROM academy_state WHERE id=1").one()
        self.revision = int(record.revision)
        self.initialized = bool(str(record.payload))
        if self.initialized:
            snapshot = json.loads(zlib.decompress(base64.b64decode(str(record.payload))))
            current = hydrate_saved(snapshot, DATABASE_PATH, LEARNER_WORKSPACE, CONTENT_HASH, initialise_database)
            if snapshot["content_hash"] != CONTENT_HASH or snapshot["digest"] != current["digest"]:
                self.sql.exec("INSERT OR IGNORE INTO academy_backups VALUES (?,?)", self.revision, str(record.payload))
                self._persist(current)
        else:
            connection = initialise_database(DATABASE_PATH)
            connection.close()
        self.digest = capture(DATABASE_PATH, LEARNER_WORKSPACE, CONTENT_HASH)["digest"]

    def _capture(self):
        return capture(DATABASE_PATH, LEARNER_WORKSPACE, CONTENT_HASH)

    def _persist(self, state):
        payload = base64.b64encode(zlib.compress(canonical(state))).decode("ascii")
        self.sql.exec("UPDATE academy_state SET revision=revision+1,payload=? WHERE id=1", payload)
        self.revision += 1
        self.digest = state["digest"]
        self.initialized = True

    def handle(self, path, method, body):
        previous = self._capture()
        try:
            # A JSON RPC envelope avoids SDK-dependent JS null/object coercion.
            return json.dumps(self._handle(path, method, body))
        except Exception:
            # Internal rollback restores the last durable state, including when
            # a newly inserted immutable record could not be persisted.
            restore(previous, DATABASE_PATH, LEARNER_WORKSPACE, CONTENT_HASH, trusted_bootstrap=True)
            raise

    def _handle(self, path, method, body):
        """All learner operations are synchronous between durable reads/writes."""
        parsed = urlparse(path)
        if parsed.path == "/api/sync/health":
            python_ok, python_output = portable_runner.run("values = [7, 11, 4]\nprint(sum(values))")
            sql_ok, sql_output = services.run_sql("SELECT COUNT(*) AS count FROM products")
            from backend.database import connect
            connection = connect(DATABASE_PATH)
            try:
                dashboard = services.dashboard(connection)
                reading_sample = lesson_sections.reading_position(connection, CONTENT_DIR, "fnd-files-and-directories")
                section_sample = len(lesson_sections._accessible_sections(connection, CONTENT_DIR, "fnd-files-and-directories"))
                from backend import lesson_videos, learning_paths
                videos = lesson_videos.validate_catalog(CONTENT_DIR, {row[0] for row in connection.execute("SELECT id FROM lessons")})
                video_support = {"lessons": len(videos["lessons"]), "sources": len(videos["resources"]),
                    "saved_notes": connection.execute("SELECT COUNT(*) FROM video_progress").fetchone()[0]}
                applied_cases = [{"id": p["id"], "version": p["version"], "asset_digest": hashlib.sha256(canonical(case_packs.detail(CONTENT_DIR, p["id"])["files"])).hexdigest()} for p in case_packs.catalog(CONTENT_DIR)]
                paths = [{"id":p["id"], "status":p["status"], "lessons":p["lessons_total"], "modules":len(p["modules"]), "video_enabled":p["video_enabled"]} for p in learning_paths.catalog(connection, CONTENT_DIR)["paths"]]
            finally:
                connection.close()
            return {"status": 200, "json": {"mode": "cloud", "revision": self.revision,
                "dashboard": dashboard, "video_support": video_support, "paths": paths, "case_packs": applied_cases, "content_release": case_packs.release(CONTENT_DIR),
                "ui_version": lesson_sections.UI_VERSION, "guided_reading": {"sections": section_sample, "position_ready": bool(reading_sample["section_id"])},
                "python_ok": python_ok, "python_output": python_output, "sql_ok": sql_ok, "sql_output": sql_output,
                "content_hash": CONTENT_HASH}}
        if parsed.path == "/api/sync/snapshot":
            if method == "GET":
                return {"status": 200, "json": {"revision": self.revision, "snapshot": self._capture() if self.initialized else None}}
            if method != "POST":
                return {"status": 405, "json": {"error": "Method not allowed."}}
            payload = json.loads(body)
            if payload.get("expected_revision") != self.revision:
                return {"status": 409, "json": {"error": "Cloud progress changed; retry without overwriting it.", "revision": self.revision}}
            if self.initialized:
                self.sql.exec("INSERT OR REPLACE INTO academy_backups VALUES (?,?)", self.revision,
                    base64.b64encode(zlib.compress(canonical(self._capture()))).decode("ascii"))
            restore(payload["snapshot"], DATABASE_PATH, LEARNER_WORKSPACE, CONTENT_HASH)
            state = self._capture()
            self._persist(state)
            return {"status": 200, "json": {"revision": self.revision, "digest": state["digest"]}}
        before = self._capture()["digest"]
        if parsed.path == "/api/runtime":
            return {"status": 200, "json": {"mode": "cloud", "ui_version": lesson_sections.UI_VERSION, "content_release": case_packs.release(CONTENT_DIR), "configured": True, "state": "cloud", "message": "Your online progress is saved on Cloudflare. Your PC syncs automatically while its Academy is running."}}
        if parsed.path == "/api/workspace" and method == "POST":
            payload = json.loads(body)
            name = payload.get("path", "")
            target = (LEARNER_WORKSPACE / name).resolve()
            if (LEARNER_WORKSPACE.resolve() not in target.parents or "\\" in name or ":" in name
                    or len(Path(name).parts) < 2 or Path(name).parts[0] not in {"projects", "capstones", "notebooks"}):
                return {"status": 400, "json": {"error": "Choose a file inside your learner workspace."}}
            data = base64.b64decode(payload["data"], validate=True)
            if len(data) > 1_000_000:
                return {"status": 413, "json": {"error": "Upload learner evidence files of 1 MB or less."}}
            if target.exists():
                return {"status": 409, "json": {"error": "This file exists. Rename your upload to preserve the original."}}
            preview = self._capture()
            preview["files"][name] = payload["data"]
            if len(canonical(preview)) > MAX_SNAPSHOT_BYTES - 64_000:
                return {"status": 413, "json": {"error": "This upload would exceed the synced workspace limit. Keep large files outside the Academy workspace."}}
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            result = {"status": 201, "json": {"path": name, "message": "Evidence file saved to your cloud workspace."}}
        elif parsed.path == "/api/workspace/file" and method == "GET":
            name = parse_qs(parsed.query).get("path", [""])[0]
            target = (LEARNER_WORKSPACE / name).resolve()
            if LEARNER_WORKSPACE.resolve() not in target.parents or not target.is_file():
                return {"status": 404, "json": {"error": "Workspace file not found."}}
            return {"status": 200, "data": base64.b64encode(target.read_bytes()).decode("ascii"),
                    "headers": {"Content-Type": "application/octet-stream", "Content-Disposition": 'attachment; filename="' + target.name.replace('"', '') + '"'}}
        elif parsed.path == "/api/jupyter/status":
            return {"status": 200, "json": {"available": False, "executable": None, "message": "Download a notebook template here, then run Jupyter on your PC. The cloud app cannot open a desktop command window."}}
        elif parsed.path == "/api/jupyter/launch":
            return {"status": 409, "json": {"error": "Run Jupyter on your PC. Notebook templates are available to download from Resources."}}
        elif parsed.path == "/api/notebook-template":
            return {"status": 200, "data": base64.b64encode((CONTENT_DIR / "notebooks/starter_sales_analysis.ipynb").read_bytes()).decode("ascii"),
                    "headers": {"Content-Type": "application/x-ipynb+json", "Content-Disposition": 'attachment; filename="starter-sales-analysis.ipynb"'}}
        else:
            handler = InProcessHandler(DATABASE_PATH, path, method, body.encode("utf-8"))
            result = {"status": handler.status, "data": base64.b64encode(handler.wfile.getvalue()).decode("ascii"), "headers": handler.response_headers}
        state = self._capture()
        if state["digest"] != before:
            self._persist(state)
        return result


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        parsed = urlparse(request.url)
        if parsed.hostname != cloud_preview.CLOUD_HOST:
            return reply({'error':'Use the canonical Academy hostname.'},403)
        public = cloud_preview.public_response(FILES,parsed.path,str(request.method))
        if public is not None:
            return Response(public['body'],status=public['status'],headers=public['headers'])
        if parsed.path.startswith("/verify/"):
            # The creator record and explicit certificate capability links expose
            # only their approved public fields. Learner APIs remain protected.
            if request.method not in {"GET", "HEAD"}:
                return reply({"error": "Method not allowed."}, 405)
            from backend.creator_record import public_response
            status, content_type, body = public_response(parsed.path, FILES)
            from backend import certificate_verification
            if certificate_verification.is_public_path(parsed.path):
                if parsed.path.split("/")[3] == "preview":
                    status, content_type, body = certificate_verification.public_response(None, parsed.path)
                else:
                    try:
                        stub = self.env.ACADEMY.getByName(str(self.env.OWNER_EMAIL).lower())
                        result = json.loads(str(await stub.handle(parsed.path, "GET", "")))
                        status = int(result["status"])
                        content_type = result["headers"]["Content-Type"]
                        body = base64.b64decode(result["data"]).decode("utf-8")
                    except Exception:
                        return reply({"error": "Certificate verification is temporarily unavailable."}, 503)
            return Response("" if request.method == "HEAD" else body, status=status, headers={
                "Content-Type": content_type, "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
        sync = parsed.path.startswith("/api/sync/")
        if sync:
            token = request.headers.get("Authorization") or ""
            expected = getattr(self.env, "SYNC_TOKEN_SHA256", "")
            digest = hashlib.sha256(token.removeprefix("Bearer ").encode()).hexdigest()
            if not expected or not token.startswith("Bearer ") or not hmac.compare_digest(digest, str(expected)):
                return reply({"error": "Sync authentication required."}, 401)
            if parsed.path not in {"/api/sync/snapshot", "/api/sync/health"}:
                return reply({"error": "Not found."}, 404)
        elif not cloud_preview.owner_identity(request.headers,self.env.OWNER_EMAIL):
            return reply({"error":"Owner sign-in is required for the full cloud workspace.","authentication_required":True},401)
        if parsed.path == '/api/account':
            if request.method != 'GET':return reply({'error':'Method not allowed.'},405)
            return reply(cloud_preview.owner_profile(self.env.OWNER_EMAIL))
        if parsed.path in {'/api','/api/owner/login'}:
            if request.method != 'GET':return reply({'error':'Method not allowed.'},405)
            return Response('',status=303,headers={'Location':'/#account','Cache-Control':'no-store','Referrer-Policy':'no-referrer'})
        if request.method in {"POST", "DELETE"} and not sync:
            origin = request.headers.get("Origin")
            if origin and origin != f"{parsed.scheme}://{parsed.netloc}":
                return reply({"error": "Request origin does not match the Academy."}, 403)
        if parsed.path == '/api/owner/logout':
            if request.method != 'POST':return reply({'error':'Method not allowed.'},405)
            return reply({'logout_url':'https://'+cloud_preview.CLOUD_HOST+'/cdn-cgi/access/logout'})
        length = request.headers.get("Content-Length")
        limit = MAX_SNAPSHOT_BYTES + 100_000 if sync else 1_500_000
        if length and (not length.isdigit() or int(length) > limit):
            return reply({"error": "Request is too large."}, 413)
        body = await request.text() if request.method in {"POST", "DELETE"} else ""
        if len(body.encode()) > limit:
            return reply({"error": "Request is too large."}, 413)
        try:
            stub = self.env.ACADEMY.getByName(str(self.env.OWNER_EMAIL).lower())
            result = json.loads(str(await stub.handle(parsed.path + ("?" + parsed.query if parsed.query else ""), request.method, body)))
            if "json" in result:
                return reply(result["json"], int(result["status"]))
            headers = dict(result.get("headers", {}))
            headers.update({"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin"})
            return Response(base64.b64decode(result["data"]), status=int(result["status"]), headers=headers)
        except (ValueError, KeyError, TypeError) as error:
            return reply({"error": str(error)}, 400)
        except Exception as error:
            print(json.dumps({"event": "academy_request_failed", "type": type(error).__name__}))
            if sync:
                return reply({"error": f"{type(error).__name__}: {str(error)[:1000]}"}, 500)
            return reply({"error": "The Academy could not complete this request. Your saved cloud progress is retained."}, 500)
