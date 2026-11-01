"""Local HTTP server for the offline academy."""
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from backend.config import CONTENT_DIR, DATABASE_PATH, FRONTEND_DIR, HOST, PORT
from backend.content_loader import seed_assessments, seed_capstones, seed_curriculum, seed_exercises, seed_projects, validate_capstones, validate_career_content, validate_datasets
from backend.database import connect, migrate
from backend import services
from backend import jupyter
from backend import certificates
from backend import lesson_videos
from backend import learning_paths
from backend import ai_content
from backend import case_packs, external_labs


def initialise_database(database_path: Path = DATABASE_PATH):
    validate_datasets(CONTENT_DIR)
    validate_career_content(CONTENT_DIR)
    validate_capstones(CONTENT_DIR)
    ai_content.validate(CONTENT_DIR)
    case_packs.validate(CONTENT_DIR)
    connection = connect(database_path)
    migrate(connection)
    seed_curriculum(connection, CONTENT_DIR)
    seed_exercises(connection, CONTENT_DIR)
    seed_assessments(connection, CONTENT_DIR)
    seed_projects(connection, CONTENT_DIR)
    seed_capstones(connection, CONTENT_DIR)
    certificates.policy(connection, CONTENT_DIR)
    learning_paths.validate(connection, CONTENT_DIR)
    lesson_videos.validate_catalog(CONTENT_DIR, {row[0] for row in connection.execute("SELECT id FROM lessons")})
    services.rebuild_search_index(connection, CONTENT_DIR)
    return connection


class AcademyHandler(BaseHTTPRequestHandler):
    database_path = DATABASE_PATH
    max_json_body_bytes = 10_000

    def log_message(self, format: str, *args: object) -> None:
        return

    def send_json(self, data: object, status: int = HTTPStatus.OK) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def serve_verification(self, path, head=False):
        from backend.creator_record import public_response
        from backend import certificate_verification
        status, content_type, body = public_response(path)
        if certificate_verification.is_public_path(path):
            connection = connect(self.database_path)
            try:
                status, content_type, body = certificate_verification.public_response(connection, path)
            finally:
                connection.close()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; img-src data:; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        if not head:
            self.wfile.write(body.encode("utf-8"))

    def do_HEAD(self):
        path = urlparse(self.path).path
        if path.startswith("/verify/"):
            return self.serve_verification(path, head=True)
        return self.send_json({"error": "Method not allowed."}, 405)

    def do_GET(self) -> None:
        parsed = urlparse(self.path); path = parsed.path; params = parse_qs(parsed.query)
        if path == "/api/external-labs/core-v1/bundle":
            try:
                data = external_labs.bundle(CONTENT_DIR, params.get("solutions", ["0"])[0] == "1")
            except (OSError, ValueError):
                return self.send_json({"error": "Practice kit is unavailable."}, HTTPStatus.SERVICE_UNAVAILABLE)
            self.send_document(data, "application/zip", "MBANI-core-v1" + ("-with-answers" if params.get("solutions", ["0"])[0] == "1" else "-starter") + ".zip")
            return
        if path == "/api/case-packs":
            return self.send_json(case_packs.listing(CONTENT_DIR, params.get("path", [None])[0]))
        if path.startswith("/api/case-packs/"):
            parts = path.strip("/").split("/")
            try:
                item = case_packs.detail(CONTENT_DIR, parts[2]) if len(parts) in {3, 4} else None
            except (OSError, ValueError, KeyError) as error:
                return self.send_json({"error": "Case resources are temporarily unavailable."}, HTTPStatus.SERVICE_UNAVAILABLE)
            if item is None:
                return self.send_json({"error": "Case pack not found."}, HTTPStatus.NOT_FOUND)
            if len(parts) == 3:
                return self.send_json(item)
            if parts[3] != "bundle":
                return self.send_json({"error": "Not found."}, HTTPStatus.NOT_FOUND)
            try:
                data = case_packs.bundle(CONTENT_DIR, parts[2], params.get("solutions", ["0"])[0] == "1")
            except ValueError as error:
                return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", 'attachment; filename="' + parts[2] + ('-answers' if params.get("solutions", ["0"])[0] == "1" else '-starter') + '.zip"')
            self.end_headers()
            self.wfile.write(data)
            return
        if path.startswith("/verify/"):
            return self.serve_verification(path)
        if path == "/api/creator-certificate":
            from backend.creator_record import document
            return self.send_document(document().encode("utf-8"), "text/html; charset=utf-8")
        if path == "/api/creator-record":
            from backend.creator_record import registered
            return self.send_document(json.dumps(registered(), ensure_ascii=False, indent=2).encode("utf-8"), "application/json; charset=utf-8", "MBANI_Creator_Record.json")
        if path == '/api/account':
            from backend.cloud_preview import owner_profile
            return self.send_json(owner_profile('muhammadokouya@gmail.com',mode='local'))
        if path == "/api/runtime":
            manager = getattr(self.server, "sync_manager", None)
            from backend.lesson_sections import UI_VERSION
            info = manager.status() if manager else {"mode": "local", "configured": False,
                "state": "local", "message": "Progress is saved on this PC. Cloud sync has not been configured."}
            return self.send_json({**info, "ui_version": UI_VERSION, "content_release": case_packs.release(CONTENT_DIR)})
        connection = connect(self.database_path)
        try:
            if path == "/api/paths":
                return self.send_json(learning_paths.catalog(connection, CONTENT_DIR))
            if path.startswith("/api/paths/"):
                try: return self.send_json(learning_paths.status(connection, CONTENT_DIR, path.rsplit("/", 1)[1]))
                except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.NOT_FOUND)
            if path.startswith("/api/lessons/") and path.endswith("/reading-position"):
                if len(path.strip("/").split("/")) != 4:
                    return self.send_json({"error": "Reading position route not found."}, HTTPStatus.NOT_FOUND)
                from backend import lesson_sections
                try: return self.send_json(lesson_sections.reading_position(connection, CONTENT_DIR, path.split("/")[3]))
                except LookupError as error: return self.send_json({"error": str(error)}, HTTPStatus.NOT_FOUND)
                except PermissionError as error: return self.send_json({"error": str(error)}, HTTPStatus.FORBIDDEN)
            if path.startswith("/api/lessons/") and path.endswith("/videos"):
                if len(path.strip("/").split("/")) != 4:
                    return self.send_json({"error": "Video reference route not found."}, HTTPStatus.NOT_FOUND)
                lesson_id = path.split("/")[3]
                try: return self.send_json(lesson_videos.for_lesson(connection, CONTENT_DIR, lesson_id, params.get("path", [None])[0]))
                except LookupError as error: return self.send_json({"error": str(error)}, HTTPStatus.NOT_FOUND)
                except PermissionError as error: return self.send_json({"error": str(error)}, HTTPStatus.FORBIDDEN)
                except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            if path == "/api/certificates":
                return self.send_json(certificates.catalog(connection, CONTENT_DIR))
            if path == "/api/certificates/preview":
                from backend.certificate_document import render
                kind = params.get("kind", ["course"])[0]
                if kind not in {"course", "path", "academy"}:
                    return self.send_json({"error": "Unknown certificate type."}, HTTPStatus.BAD_REQUEST)
                title = None
                if kind == "path":
                    try: title = learning_paths.get_definition(CONTENT_DIR, params.get("path", ["data-analytics"])[0])["title"]
                    except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
                return self.send_document(render(kind=kind, title=title).encode("utf-8"), "text/html; charset=utf-8")
            if path == "/api/ai-library":
                library_path = CONTENT_DIR / "ai/library.json"
                return self.send_json(json.loads(library_path.read_text(encoding="utf-8")) if library_path.is_file() else {"available":False})
            if path.startswith("/api/certificates/"):
                parts = path.strip("/").split("/")
                try: record = certificates.read(connection, parts[2])
                except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.CONFLICT)
                if record is None:
                    return self.send_json({"error": "Certificate record not found."}, HTTPStatus.NOT_FOUND)
                if len(parts) == 4 and parts[3] == "print":
                    from backend.certificate_document import render
                    return self.send_document(render(record).encode("utf-8"), "text/html; charset=utf-8")
                if len(parts) == 4 and parts[3] == "record":
                    return self.send_document(json.dumps(record, ensure_ascii=False, indent=2).encode("utf-8"), "application/json; charset=utf-8", record["certificate"]["id"] + ".json")
                if len(parts) == 3:
                    return self.send_json(record)
                return self.send_json({"error": "Not found."}, HTTPStatus.NOT_FOUND)
            if path == "/api/settings":
                return self.send_json(services.appearance_settings(connection))
            if path == "/api/activity": return self.send_json(services.learning_activity(connection))
            if path == "/api/backup":
                from backend.backup_export import export_backup
                from backend.config import LEARNER_WORKSPACE
                try: body = export_backup(self.database_path, LEARNER_WORKSPACE)
                except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.CONFLICT)
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", 'attachment; filename="mbani-academy-backup.zip"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/storage":
                from backend.config import LEARNER_WORKSPACE
                files = [p for p in LEARNER_WORKSPACE.rglob("*") if p.is_file() and not p.is_symlink()] if LEARNER_WORKSPACE.exists() else []
                return self.send_json({"database_bytes": self.database_path.stat().st_size, "workspace_files": len(files),
                    "workspace_bytes": sum(p.stat().st_size for p in files), "notes": connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0]})
            if path == "/api/dashboard":
                result = services.dashboard(connection)
                if "path" in params:
                    try: selected = learning_paths.status(connection, CONTENT_DIR, params["path"][0])
                    except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
                    result.update({"path": selected, "total_lessons":selected["lessons_total"], "completed_lessons":selected["lessons_completed"], "progress_percent":selected["progress_percent"], "current_lesson":selected["next_lesson"]})
                return self.send_json(result)
            if path == "/api/mastery": return self.send_json(services.mastery_summary(connection))
            if path == "/api/recommendations": return self.send_json(services.recommendations(connection))
            if path == "/api/reviews/due": return self.send_json(services.due_reviews(connection))
            if path == "/api/jupyter/status": return self.send_json(jupyter.status())
            if path == "/api/lessons":
                result = services.list_lessons(connection)
                if "path" in params:
                    try: ids = learning_paths.lesson_ids(learning_paths.get_definition(CONTENT_DIR, params["path"][0]))
                    except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
                    by_id = {item["id"]:item for item in result}; result = [by_id[item] for item in ids]
                return self.send_json(result)
            if path in {"/api/exercises", "/api/assessments"}:
                result = services.list_exercises(connection) if path == "/api/exercises" else services.list_assessments(connection)
                if "path" in params:
                    try: selected = learning_paths.get_definition(CONTENT_DIR, params["path"][0])
                    except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
                    if path == "/api/exercises":
                        ids = set(learning_paths.lesson_ids(selected))
                        result = [i for i in result if i["lesson_id"] in ids or (i["lesson_id"] is None and selected.get("require_standalone_practice"))]
                    else:
                        by_id = {i["id"]:i for i in result}
                        result = [by_id[i] for i in learning_paths.assessment_ids(selected)]
                return self.send_json(result)
            if path == "/api/datasets": return self.send_json(services.list_datasets(CONTENT_DIR))
            if path == "/api/career": return self.send_json(services.career_content(CONTENT_DIR))
            if path == "/api/capstones": return self.send_json(services.list_capstones(connection))
            if path == "/api/projects": return self.send_json(services.list_projects(connection))
            if path == "/api/notes": return self.send_json(services.list_notes(connection))
            if path.startswith("/api/projects/") and "/submissions/" in path and path.endswith("/reviews"):
                parts = path.split("/")
                try: reviews = services.list_human_reviews(connection, "project", parts[3], int(parts[5]))
                except (ValueError, IndexError): return self.send_json({"error":"Invalid project review route."}, HTTPStatus.BAD_REQUEST)
                return self.send_json(reviews)
            if path.startswith("/api/capstones/") and "/submissions/" in path and path.endswith("/reviews"):
                parts = path.split("/")
                try: reviews = services.list_human_reviews(connection, "capstone", parts[3], int(parts[5]))
                except (ValueError, IndexError): return self.send_json({"error":"Invalid capstone review route."}, HTTPStatus.BAD_REQUEST)
            if path == "/api/search":
                try: return self.send_json(services.search(connection, params.get("q", [""])[0], params.get("kind", [None])[0]))
                except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            if path.startswith("/api/projects/"):
                project = services.get_project(connection, path.rsplit("/", 1)[1])
                return self.send_json(project or {"error":"Project not found"}, HTTPStatus.OK if project else HTTPStatus.NOT_FOUND)
            if path.startswith("/api/capstones/"):
                capstone = services.get_capstone(connection, path.rsplit("/", 1)[1])
                return self.send_json(capstone or {"error":"Capstone not found"}, HTTPStatus.OK if capstone else HTTPStatus.NOT_FOUND)
            if path.startswith("/api/datasets/"):
                dataset = services.get_dataset(CONTENT_DIR, path.rsplit("/", 1)[1])
                return self.send_json(dataset or {"error":"Dataset not found"}, HTTPStatus.OK if dataset else HTTPStatus.NOT_FOUND)
            if path.startswith("/api/assessments/") and path.endswith("/history"):
                parts = path.strip("/").split("/")
                if len(parts) != 4:
                    return self.send_json({"error":"History not found."}, HTTPStatus.NOT_FOUND)
                return self.send_json(services.assessment_history(connection, parts[2]))
            if path.startswith("/api/assessments/"):
                assessment = services.get_assessment(connection, path.rsplit("/", 1)[1])
                return self.send_json(assessment or {"error":"Assessment not found"}, HTTPStatus.OK if assessment else HTTPStatus.NOT_FOUND)
            if path.endswith("/solution") and path.startswith("/api/exercises/"):
                exercise = services.get_exercise(connection, path.split("/")[-2], include_solution=True)
                if not exercise:
                    return self.send_json({"error":"Exercise not found"}, HTTPStatus.NOT_FOUND)
                if not services.can_reveal_solution(connection, exercise["id"]):
                    return self.send_json({"error":"Try the exercise at least twice before revealing its solution."}, HTTPStatus.FORBIDDEN)
                return self.send_json({"solution": exercise["solution"], "explanation": exercise["explanation"]})
            if path.endswith("/history") and path.startswith("/api/exercises/"):
                exercise_id = path.split("/")[-2]
                rows = connection.execute("SELECT correct,feedback,attempted_at FROM exercise_attempts WHERE exercise_id=? ORDER BY id DESC LIMIT 5", (exercise_id,)).fetchall()
                return self.send_json([dict(row) for row in rows])
            if path.startswith("/api/exercises/"):
                exercise = services.get_exercise(connection, path.rsplit("/", 1)[1])
                return self.send_json(exercise or {"error": "Exercise not found"}, HTTPStatus.OK if exercise else HTTPStatus.NOT_FOUND)
            if path.startswith("/api/lessons/"):
                lesson = services.get_lesson(connection, CONTENT_DIR, path.rsplit("/", 1)[1])
                return self.send_json(lesson or {"error": "Lesson not found"}, HTTPStatus.OK if lesson else HTTPStatus.NOT_FOUND)
        finally:
            connection.close()
        self.serve_static("index.html" if path == "/" else path.lstrip("/"))

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/verify/"):
            return self.send_json({"error": "Method not allowed."}, HTTPStatus.METHOD_NOT_ALLOWED)
        if path.startswith("/api/lessons/") and path.endswith("/reading-position"):
            if len(path.strip("/").split("/")) != 4:
                return self.send_json({"error": "Reading position route not found."}, HTTPStatus.NOT_FOUND)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2048:
                    raise ValueError("The reading position request is empty or too large.")
                payload = json.loads(self.rfile.read(length))
            except (ValueError, TypeError) as error:
                return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            from backend import lesson_sections
            connection = connect(self.database_path)
            try: return self.send_json(lesson_sections.save_reading_position(connection, CONTENT_DIR, path.split("/")[3], payload))
            except LookupError as error: return self.send_json({"error": str(error)}, HTTPStatus.NOT_FOUND)
            except PermissionError as error: return self.send_json({"error": str(error)}, HTTPStatus.FORBIDDEN)
            except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
        if path.startswith("/api/lessons/") and path.endswith("/videos/progress"):
            try:
                if len(path.strip("/").split("/")) != 5:
                    raise ValueError("Invalid video progress route.")
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2048:
                    raise ValueError("The video progress request is empty or too large.")
                payload = json.loads(self.rfile.read(length))
            except (ValueError, TypeError) as error:
                return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try: return self.send_json(lesson_videos.save_progress(connection, CONTENT_DIR, path.split("/")[3], payload))
            except LookupError as error: return self.send_json({"error": str(error)}, HTTPStatus.NOT_FOUND)
            except PermissionError as error: return self.send_json({"error": str(error)}, HTTPStatus.FORBIDDEN)
            except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
        if path == "/api/certificates":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2048:
                    raise ValueError("Certificate request is too large or empty.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict) or set(payload) != {"scope_key", "learner_name"}:
                    raise ValueError("Enter a learner name and choose a certificate.")
            except (ValueError, TypeError) as error:
                return self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try: result = certificates.issue(connection, CONTENT_DIR, payload["scope_key"], payload["learner_name"])
            except ValueError as error: return self.send_json({"error": str(error)}, HTTPStatus.CONFLICT)
            finally: connection.close()
            return self.send_json(result)
        if path == "/api/settings":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1024:
                    raise ValueError()
                payload = json.loads(self.rfile.read(length))
                allowed = {"theme": {"light", "dark", "system"}, "reading_size": {"standard", "large"}, "motion": {"system", "reduce"}, "learning_path": learning_paths.PATH_IDS}
                if not isinstance(payload, dict) or not payload or any(key != 'profile_name' and (key not in allowed or value not in allowed[key]) for key,value in payload.items()):
                    raise ValueError()
                if 'profile_name' in payload:
                    value=payload['profile_name']
                    if not isinstance(value,str) or not 1<=len(value.strip())<=120 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError()
                    payload['profile_name']=value.strip()
            except (ValueError, AttributeError, TypeError):
                return self.send_json({"error":"Choose valid preferences and a display name of 1-120 characters."},HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try:
                for key,value in payload.items():
                    connection.execute("INSERT INTO settings(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ("appearance" if key == "theme" else key, value))
                connection.commit()
                result = services.appearance_settings(connection)
            finally:
                connection.close()
            return self.send_json(result)
        if path == "/api/sync/run":
            manager = getattr(self.server, "sync_manager", None)
            if manager is None:
                return self.send_json({"error": "Cloud sync is not configured."}, HTTPStatus.CONFLICT)
            origin = self.headers.get("Origin")
            if origin and origin not in {f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"}:
                return self.send_json({"error": "Sync must be started from this Academy."}, HTTPStatus.FORBIDDEN)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 <= length <= 1_000:
                    raise ValueError("Sync request is too large.")
                payload = json.loads(self.rfile.read(length) or b"{}")
                choice = payload.get("choice")
                if choice not in {None, "local", "cloud"}:
                    raise ValueError("Choose the PC copy or cloud copy.")
            except (ValueError, TypeError):
                return self.send_json({"error": "Invalid sync request."}, HTTPStatus.BAD_REQUEST)
            import threading
            threading.Thread(target=manager.sync_once, args=(choice,), daemon=True).start()
            return self.send_json({"message": "Sync requested. The status below updates automatically."}, HTTPStatus.ACCEPTED)
        if path.endswith("/complete") and path.startswith("/api/lessons/"):
            lesson_id = path.split("/")[-2]
            connection = connect(self.database_path)
            try: completed = services.complete_lesson(connection, lesson_id)
            finally: connection.close()
            return self.send_json({"completed": completed}, HTTPStatus.OK if completed else HTTPStatus.NOT_FOUND)
        if path.endswith("/submit") and path.startswith("/api/exercises/"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Exercise submission is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try:
                exercise = services.get_exercise(connection, path.split("/")[-2])
                if exercise and exercise.get("locked"):
                    return self.send_json({"error": exercise["message"], "missing_prerequisites": exercise["missing_prerequisites"]}, HTTPStatus.CONFLICT)
                result = services.submit_exercise(connection, path.split("/")[-2], str(payload.get("answer", "")), enforce_access=True)
            finally: connection.close()
            return self.send_json(result or {"error":"Exercise not found"}, HTTPStatus.OK if result else HTTPStatus.NOT_FOUND)
        if path.endswith("/submit") and path.startswith("/api/assessments/"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Assessment submission is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try:
                assessment = services.get_assessment(connection, path.split("/")[-2])
                if assessment and assessment.get("locked"):
                    return self.send_json({"error": assessment["message"], "missing_prerequisites": assessment["missing_prerequisites"]}, HTTPStatus.CONFLICT)
                attempt_id = payload.get("attempt_id")
                result = services.submit_assessment(connection, path.split("/")[-2], payload.get("answers", {}), attempt_id)
            except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result or {"error":"Assessment not found"}, HTTPStatus.OK if result else HTTPStatus.NOT_FOUND)
        if path.endswith("/start") and path.startswith("/api/assessments/"):
            connection = connect(self.database_path)
            try:
                result = services.start_assessment_attempt(connection, path.split("/")[-2])
            except ValueError as error:
                return self.send_json({"error": str(error)}, HTTPStatus.CONFLICT)
            finally:
                connection.close()
            return self.send_json(result or {"error":"Assessment not found"}, HTTPStatus.OK if result else HTTPStatus.NOT_FOUND)
        if path.endswith("/progress") and path.startswith("/api/projects/"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Project update is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try: result = services.update_project_progress(connection, path.split("/")[-2], payload.get("checklist", {}), str(payload.get("submission_notes", "")), bool(payload.get("complete", False)))
            except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result or {"error":"Project not found"}, HTTPStatus.OK if result else HTTPStatus.NOT_FOUND)
        if path.startswith("/api/projects/") and "/submissions/" in path and path.endswith("/reviews"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Human review is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            parts = path.split("/")
            connection = connect(self.database_path)
            try:
                result = services.submit_human_review(connection, "project", parts[3], int(parts[5]),
                    str(payload.get("reviewer_name", "")), str(payload.get("reviewer_role", "")),
                    payload.get("self_attested"), str(payload.get("decision", "")),
                    payload.get("rubric", []), str(payload.get("notes", "")))
            except (ValueError, IndexError) as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result, HTTPStatus.CREATED)
        if path.startswith("/api/capstones/") and "/submissions/" in path and path.endswith("/reviews"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Human review is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            parts = path.split("/")
            connection = connect(self.database_path)
            try:
                result = services.submit_human_review(connection, "capstone", parts[3], int(parts[5]),
                    str(payload.get("reviewer_name", "")), str(payload.get("reviewer_role", "")),
                    payload.get("self_attested"), str(payload.get("decision", "")),
                    payload.get("rubric", []), str(payload.get("notes", "")))
            except (ValueError, IndexError) as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result, HTTPStatus.CREATED)
        if path.endswith("/submit") and path.startswith("/api/projects/"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Project submission is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try: result = services.submit_project(connection, path.split("/")[-2], payload.get("artifact_paths", []), str(payload.get("reflection", "")))
            except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result or {"error":"Project not found"}, HTTPStatus.OK if result else HTTPStatus.NOT_FOUND)
        if path.endswith("/submit") and path.startswith("/api/capstones/"):
            try: length = int(self.headers.get("Content-Length", "0"))
            except ValueError: return self.send_json({"error":"Invalid request length"}, HTTPStatus.BAD_REQUEST)
            if length < 0 or length > self.max_json_body_bytes:
                return self.send_json({"error":"Capstone submission is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try: result = services.submit_capstone(connection, path.split("/")[-2], payload.get("artifact_paths", []), str(payload.get("reflection", "")))
            except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result or {"error":"Capstone not found"}, HTTPStatus.OK if result else HTTPStatus.NOT_FOUND)
        if path.startswith("/api/jupyter/notebooks/"):
            try: created = jupyter.generate_notebook(path.rsplit("/", 1)[1])
            except jupyter.NotebookAlreadyExistsError as error:
                return self.send_json({"error":str(error), "recoverable": True}, HTTPStatus.CONFLICT)
            except ValueError as error: return self.send_json({"error":str(error)}, HTTPStatus.NOT_FOUND)
            return self.send_json({"created": str(created), "message":"Notebook template created locally. Open it with Jupyter when available."})
        if path == "/api/jupyter/launch":
            try: result = jupyter.launch()
            except RuntimeError as error: return self.send_json({"error": str(error)}, HTTPStatus.CONFLICT)
            return self.send_json(result)
        if path == "/api/notes" or path.startswith("/api/notes/"):
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > 90_000:
                return self.send_json({"error":"Note is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            try: payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError: return self.send_json({"error":"Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            if not isinstance(payload, dict) or not isinstance(payload.get("body", ""), str) or len(payload.get("body", "")) > 20_000:
                return self.send_json({"error":"Use a JSON note with a body no longer than 20,000 characters."}, HTTPStatus.BAD_REQUEST)
            try: note_id = int(path.rsplit("/", 1)[1]) if path.startswith("/api/notes/") else None
            except ValueError: return self.send_json({"error":"Invalid note id"}, HTTPStatus.BAD_REQUEST)
            connection = connect(self.database_path)
            try: result = services.save_note(connection, CONTENT_DIR, note_id, str(payload.get("title", "")), str(payload.get("body", "")), str(payload.get("target_type", "general")), str(payload.get("target_id", "")), payload.get("tags", []))
            except (ValueError, TypeError) as error: return self.send_json({"error":str(error)}, HTTPStatus.BAD_REQUEST)
            finally: connection.close()
            return self.send_json(result)
        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if not path.startswith("/api/notes/"):
            return self.send_json({"error":"Not found"}, HTTPStatus.NOT_FOUND)
        try: note_id = int(path.rsplit("/", 1)[1])
        except ValueError: return self.send_json({"error":"Invalid note id"}, HTTPStatus.BAD_REQUEST)
        connection = connect(self.database_path)
        try: deleted = services.delete_note(connection, CONTENT_DIR, note_id)
        finally: connection.close()
        return self.send_json({"deleted": deleted}, HTTPStatus.OK if deleted else HTTPStatus.NOT_FOUND)

    def serve_static(self, relative_path: str) -> None:
        target = (FRONTEND_DIR / relative_path).resolve()
        if FRONTEND_DIR.resolve() not in target.parents and target != FRONTEND_DIR.resolve():
            self.send_error(HTTPStatus.FORBIDDEN); return
        if not target.is_file(): self.send_error(HTTPStatus.NOT_FOUND); return
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mimetypes.guess_type(str(target))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)

    def send_document(self, body, content_type, filename=None):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-store")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)


def create_server(port: int = PORT, database_path: Path = DATABASE_PATH) -> ThreadingHTTPServer:
    connection = initialise_database(database_path)
    connection.close()
    handler = type("ConfiguredAcademyHandler", (AcademyHandler,), {"database_path": database_path})
    server = ThreadingHTTPServer((HOST, port), handler)
    from backend.config import PROJECT_ROOT, LEARNER_WORKSPACE
    sync_directory = PROJECT_ROOT / ".academy-sync"
    if database_path == DATABASE_PATH and (sync_directory / "device.json").is_file():
        from backend.cloud_sync import SyncManager
        manager = SyncManager(database_path, LEARNER_WORKSPACE, CONTENT_DIR, sync_directory)
        server.sync_manager = manager
        original_handle = handler.handle
        def locked_handle(instance):
            with manager.lock:
                return original_handle(instance)
        handler.handle = locked_handle
        manager.start()
    return server


if __name__ == "__main__":
    server = create_server()
    print(f"Offline Data Science Academy running at http://{HOST}:{PORT}")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
