"""Socket-free Academy adapter for the bundled iPhone/iPad application.

The native shell calls only ``initialize`` and ``dispatch_json``. Learner code
never reaches Python's embedding API: the normal course grader uses the bounded
portable runner, and every request uses the existing Academy route dispatcher.
"""
import base64
import binascii
import io
import json
import mimetypes
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import quote, unquote, urlsplit
import zipfile

MAX_BODY_BYTES = 1_400_000
MAX_BACKUP_BYTES = 12 * 1024 * 1024
MAX_ENVELOPE_CHARS = 24 * 1024 * 1024
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
MAX_EVIDENCE_BYTES = 1_000_000
# Leave two archive entries for academy.db and manifest.json when restoring.
MAX_WORKSPACE_FILES = 2046
_roots = None


class WorkspaceLimitError(ValueError):
    pass


def initialize(resource_root, data_root):
    """Seed bundled lessons, retaining learner records in Application Support.

    Call once on the native Python queue before handling any web requests. App
    resources are read-only; only the separate data root receives learner files.
    A process cannot switch workspaces or resource bundles after initialization.
    """
    global _roots
    resource = Path(resource_root).resolve()
    data = Path(data_root).resolve()
    roots = (resource, data)
    if _roots is not None:
        if _roots != roots:
            raise RuntimeError("The Academy runtime has already been initialized.")
        return {"ready": True, "mode": "ios"}
    if resource == data or resource in data.parents or data in resource.parents:
        raise ValueError("Keep the app bundle and learner storage separate.")
    if not all((resource / name).is_dir() for name in ("backend", "frontend", "content")):
        raise ValueError("The bundled Academy resources are incomplete.")
    config = sys.modules.get("backend.config")
    if config is not None and (config.APP_ROOT.resolve(), config.DATA_ROOT.resolve()) != roots:
        raise RuntimeError("Initialize the iOS adapter before importing the Academy backend.")
    os.environ["ACADEMY_PROJECT_ROOT"] = str(resource)
    os.environ["ACADEMY_APP_ROOT"] = str(resource)
    os.environ["ACADEMY_DATA_ROOT"] = str(data)
    sys.dont_write_bytecode = True
    if str(resource) not in sys.path:
        sys.path.insert(0, str(resource))
    from backend import portable_runner, services
    from backend.app import initialise_database
    services.run_python = portable_runner.run
    database = data / "database" / "academy.db"
    connection = initialise_database(database)
    connection.close()
    (data / "workspace").mkdir(parents=True, exist_ok=True)
    _roots = roots
    return {"ready": True, "mode": "ios"}


def _reply(status, body, headers=None):
    if not isinstance(body, bytes):
        body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8", **(headers or {})}
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", **(headers or {})}
    headers["Content-Length"] = str(len(body))
    return {"status": status, "headers": headers, "bodyBase64": base64.b64encode(body).decode("ascii")}


def _workspace_path(name):
    """Only explicit learner evidence folders can be uploaded or exported."""
    if not isinstance(name, str) or not name or len(name) > 500:
        raise ValueError("Choose a learner evidence file.")
    if any(ord(char) < 32 for char in name) or "\\" in name or ":" in name:
        raise ValueError("Choose a file inside your learner workspace.")
    path = Path(name)
    if path.is_absolute() or any(part in {".", ".."} for part in name.split("/")):
        raise ValueError("Choose a file inside your learner workspace.")
    if len(path.parts) < 2 or path.parts[0] not in {"projects", "capstones", "notebooks"}:
        raise ValueError("Choose a project, capstone or notebook evidence file.")
    root = (_roots[1] / "workspace").resolve()
    target = (root / path).resolve()
    if root not in target.parents:
        raise ValueError("Choose a file inside your learner workspace.")
    return target


def _document(data, content_type, filename):
    if len(data) > MAX_RESPONSE_BYTES:
        return _reply(413, {"error": "This export exceeds the mobile size limit. Export smaller evidence files separately."})
    return _reply(200, data, {"Content-Type": content_type,
        "Content-Disposition": 'attachment; filename="' + filename.replace('"', "_") + '"'})


def _workspace_inventory(workspace):
    """Check mobile imports against the shared backup workspace byte budget.

    Inspect sizes before reading or adding file bodies. This also prevents a
    backup accepted by the mobile restore UI from stranding later exports.
    """
    from backend.cloud_snapshot import MAX_WORKSPACE_BYTES
    root = workspace.resolve()
    files = {}
    total = 0
    if workspace.exists():
        for path in workspace.rglob("*"):
            if not path.is_file():
                continue
            if path.is_symlink() or root not in path.resolve().parents:
                raise ValueError("A saved evidence path leaves the learner workspace.")
            if path.relative_to(workspace).parts[0] not in {"notebooks", "projects", "capstones"}:
                continue
            size = path.stat().st_size
            if size > MAX_EVIDENCE_BYTES:
                raise WorkspaceLimitError("A saved evidence file exceeds 1 MB. Existing work was kept; use smaller evidence files.")
            files[path.resolve()] = size
            total += size
            if total > MAX_WORKSPACE_BYTES:
                raise WorkspaceLimitError("The learner workspace exceeds its 8 MB backup limit. Existing work was kept.")
            if len(files) > MAX_WORKSPACE_FILES:
                raise WorkspaceLimitError("The learner workspace exceeds its 2,046-file backup limit. Existing work was kept.")
    return files, total


def _check_workspace_additions(workspace, additions):
    """Reserve a whole operation before any new learner files are written."""
    from backend.cloud_snapshot import MAX_WORKSPACE_BYTES
    files, total = _workspace_inventory(workspace)
    root = workspace.resolve()
    for target, body in additions:
        target = target.resolve()
        if root not in target.parents:
            raise ValueError("Choose a file inside the learner workspace.")
        if len(body) > MAX_EVIDENCE_BYTES:
            raise WorkspaceLimitError("Choose evidence files of 1 MB or less. Existing work was kept.")
        if target not in files:
            files[target] = len(body)
            total += len(body)
    if total > MAX_WORKSPACE_BYTES:
        raise WorkspaceLimitError("This would exceed the 8 MB learner workspace limit needed for backups. Existing work was kept.")
    if len(files) > MAX_WORKSPACE_FILES:
        raise WorkspaceLimitError("This would exceed the 2,046-file learner workspace limit needed for backups. Existing work was kept.")


def _notebook_files(template_id, saved=False):
    from backend.config import CONTENT_DIR
    from backend import jupyter
    if template_id != "starter-sales-analysis":
        raise ValueError("Notebook template not found.")
    if saved:
        sources = {
            "starter_sales_analysis.ipynb": _workspace_path("notebooks/starter-sales-analysis.ipynb"),
            "content/datasets/sales/starter_sales.csv": _workspace_path("notebooks/content/datasets/sales/starter_sales.csv"),
            "content/datasets/sales/README.md": _workspace_path("notebooks/content/datasets/sales/README.md"),
        }
    else:
        sources = {"starter_sales_analysis.ipynb": jupyter.TEMPLATES[template_id],
            "content/datasets/sales/starter_sales.csv": CONTENT_DIR / "datasets/sales/starter_sales.csv",
            "content/datasets/sales/README.md": CONTENT_DIR / "datasets/sales/README.md"}
    if any(not path.is_file() for path in sources.values()):
        raise ValueError("The notebook or its starter data is missing. Existing learner files were kept.")
    return {name: path.read_bytes() for name, path in sources.items()}


def _notebook_bundle(files):
    """Keep the notebook and its relative CSV/provenance paths together."""
    files = {**files, "START_HERE.md": (
        "# MBANI starter notebook\n\n"
        "Extract the complete ZIP to one folder. On a computer with Jupyter, open "
        "starter_sales_analysis.ipynb from that folder. Keep content/datasets/sales/ "
        "beside the notebook: its first code cell reads starter_sales.csv there.\n\n"
        "The dataset source and provenance note are in content/datasets/sales/README.md. "
        "Keep a separate copy before editing your analysis.\n").encode("utf-8")}
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, body)
    return output.getvalue()


def _handle(path, method, body):
    from backend.config import CONTENT_DIR, DATABASE_PATH, LEARNER_WORKSPACE
    from backend import case_packs, jupyter, services
    from backend.database import connect
    from backend.transport import InProcessHandler
    from urllib.parse import parse_qs

    parsed = urlsplit(path)
    route = parsed.path
    if route == "/api/runtime" and method == "GET":
        from backend.lesson_sections import UI_VERSION
        return _reply(200, {"mode": "ios", "configured": False, "state": "local",
            "message": "Progress is saved on this iPhone or iPad. Export a backup from Settings to keep another copy.",
            "ui_version": UI_VERSION, "content_release": case_packs.release(CONTENT_DIR),
            "recovery_available": (_roots[1] / "recovery" / "academy-before-restore.zip").is_file(),
            "capabilities": {"offline_lessons": True, "python_practice": True, "sql_practice": True,
                "local_progress": True, "notes": True, "certificates": True, "file_export": True,
                "backup_import": True, "desktop_labs": False, "cloud_sync": False}})
    if route == "/api/account" and method == "GET":
        connection = connect(DATABASE_PATH)
        try:
            name = services.appearance_settings(connection)["profile_name"]
        finally:
            connection.close()
        return _reply(200, {"role": "owner", "mode": "local", "access": "full",
            "authenticated": False, "display_name": name or "Academy learner", "email": "",
            "identity_source": "ios-local-installation", "signup_enabled": False})
    if route in {"/api/jupyter/status", "/api/notebooks/status"} and method == "GET":
        return _reply(200, {"available": False, "executable": None, "source": "ios",
            "message": "Python and SQL practice run in the Academy. Export notebook templates and advanced lab files to use Jupyter on a computer.",
            "download_url": "/api/notebook-template", "can_export": True})
    if route.startswith(("/api/sync/", "/api/owner/", "/api/dependencies", "/api/tools/")) or route in {
            "/api/jupyter/launch", "/api/notebooks/launch"}:
        return _reply(409, {"error": "This action needs the desktop Academy. Your iPhone/iPad progress remains saved locally.",
            "mode": "ios", "desktop_required": True})
    if route == "/api/notebook-template" and method == "GET":
        return _document(_notebook_bundle(_notebook_files("starter-sales-analysis")),
            "application/zip", "mbani-starter-notebook.zip")
    if route == "/api/notebook-bundle" and method == "GET":
        try:
            template = parse_qs(parsed.query).get("template", ["starter-sales-analysis"])[0]
            files = _notebook_files(template, saved=True)
        except ValueError as error:
            return _reply(409, {"error": str(error)})
        return _document(_notebook_bundle(files), "application/zip", "mbani-starter-notebook.zip")
    if route == "/api/backup/recovery" and method == "GET":
        recovery = _roots[1] / "recovery" / "academy-before-restore.zip"
        if not recovery.is_file():
            return _reply(404, {"error": "No previous restore copy has been saved on this device."})
        return _document(recovery.read_bytes(), "application/zip", "mbani-academy-before-restore.zip")
    if route == "/api/backup/restore" and method == "POST":
        # Restore is explicit, validates before replacement, and retains the CLI's
        # database/workspace safety copies. It does not merge learner records.
        try:
            payload = json.loads(body)
            if payload.get("confirm") is not True:
                return _reply(409, {"error": "Confirm that this backup will replace the active learner progress. A safety copy will be kept."})
            archive_data = base64.b64decode(payload.get("data", ""), validate=True)
            if len(archive_data) > MAX_BACKUP_BYTES:
                return _reply(413, {"error": "Choose an Academy backup ZIP of 12 MiB or less."})
            with zipfile.ZipFile(io.BytesIO(archive_data)) as bundle:
                members = bundle.infolist()
                if len(members) > MAX_WORKSPACE_FILES + 2:
                    raise WorkspaceLimitError("This backup exceeds the 2,046-file learner workspace limit. Your current progress was kept.")
                if (sum(item.file_size for item in members) > 100 * 1024 * 1024
                        or any(item.file_size > 100 * 1024 * 1024 for item in members)):
                    raise ValueError("This backup expands beyond the mobile restore size limit.")
                if any("\\" in item.filename or ":" in item.filename or item.filename.startswith("/")
                        or ".." in item.filename.split("/") or item.is_dir() for item in members):
                    raise ValueError("This backup contains an unsafe archive path.")
                # Exercise migrations and content compatibility on a copy first.
                # The active database is untouched if this candidate is invalid.
                with tempfile.TemporaryDirectory(prefix="academy-ios-restore-") as staging:
                    temporary = Path(staging)
                    candidate = temporary / "candidate.db"
                    archive = temporary / "restore.zip"
                    archive.write_bytes(archive_data)
                    from scripts.restore_learner_data import restore_backup
                    from backend.app import initialise_database
                    restore_backup(archive, candidate, temporary / "workspace")
                    _workspace_inventory(temporary / "workspace")
                    connection = initialise_database(candidate)
                    connection.close()
                    # Preserve a complete, directly importable copy for Files /
                    # share access, in addition to the desktop CLI safety files.
                    from backend.backup_export import export_backup
                    recovery_data = export_backup(DATABASE_PATH, LEARNER_WORKSPACE)
                    recovery = _roots[1] / "recovery" / "academy-before-restore.zip"
                    recovery.parent.mkdir(parents=True, exist_ok=True)
                    staged_recovery = recovery.with_suffix(".zip.tmp")
                    staged_recovery.write_bytes(recovery_data)
                    os.replace(staged_recovery, recovery)
                    previous = restore_backup(archive, DATABASE_PATH, LEARNER_WORKSPACE)
                    connection = initialise_database(DATABASE_PATH)
                    connection.close()
            return _reply(200, {"message": "Backup restored. Your previous progress and evidence are kept in a safety copy on this device.",
                "restored": True, "safety_copy": previous.name if previous else None,
                "recovery_url": "/api/backup/recovery"})
        except WorkspaceLimitError as error:
            return _reply(413, {"error": str(error)})
        except (ValueError, TypeError, AttributeError, binascii.Error, zipfile.BadZipFile, KeyError):
            return _reply(400, {"error": "This file is not a compatible Academy backup. Your current progress has been kept."})
    if route.startswith("/api/jupyter/notebooks/") and method == "POST":
        template = route.rsplit("/", 1)[1]
        try:
            files = _notebook_files(template)
            destination = LEARNER_WORKSPACE / "notebooks" / (template + ".ipynb")
            if destination.exists():
                raise jupyter.NotebookAlreadyExistsError()
            additions = [(destination, files["starter_sales_analysis.ipynb"])]
            for name in ("content/datasets/sales/starter_sales.csv", "content/datasets/sales/README.md"):
                target = LEARNER_WORKSPACE / "notebooks" / name
                if target.exists():
                    if not target.is_file() or target.read_bytes() != files[name]:
                        raise jupyter.NotebookAlreadyExistsError()
                else:
                    additions.append((target, files[name]))
            _check_workspace_additions(LEARNER_WORKSPACE, additions)
            created = jupyter.generate_notebook(template)
        except WorkspaceLimitError as error:
            return _reply(413, {"error": str(error), "recoverable": True})
        except jupyter.NotebookAlreadyExistsError:
            response = {"error": "This notebook or its starter data already exists. Your saved copy was kept; export it to continue on a computer.", "recoverable": True}
            try:
                _notebook_files(template, saved=True)
                response.update({"download_url": "/api/notebook-bundle?template=" + quote(template, safe=""),
                    "download_filename": "mbani-starter-notebook.zip"})
            except ValueError:
                pass
            return _reply(409, response)
        except ValueError as error:
            return _reply(404, {"error": str(error)})
        name = created.relative_to(LEARNER_WORKSPACE).as_posix()
        return _reply(200, {"created": name,
            "download_url": "/api/notebook-bundle?template=" + quote(template, safe=""),
            "download_filename": "mbani-starter-notebook.zip",
            "notebook_url": "/api/workspace/export?path=" + quote(name, safe=""),
            "message": "Notebook saved. Export the ZIP with its CSV and source note, then extract it on a computer to use Jupyter."})
    if route == "/api/workspace" and method == "POST":
        try:
            payload = json.loads(body)
            target = _workspace_path(payload.get("path"))
            data = base64.b64decode(payload.get("data", ""), validate=True)
        except (ValueError, TypeError, AttributeError, binascii.Error):
            return _reply(400, {"error": "Choose a valid learner evidence path and base64 file content."})
        if len(data) > MAX_EVIDENCE_BYTES:
            return _reply(413, {"error": "Choose evidence files of 1 MB or less."})
        if target.exists():
            return _reply(409, {"error": "This evidence file exists. Rename the new file to preserve the original."})
        try:
            _check_workspace_additions(LEARNER_WORKSPACE, [(target, data)])
        except WorkspaceLimitError as error:
            return _reply(413, {"error": str(error)})
        except ValueError:
            return _reply(409, {"error": "A saved evidence path cannot be safely extended. Existing files were kept."})
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("xb") as destination:
                destination.write(data)
        except FileExistsError:
            return _reply(409, {"error": "This evidence file exists. Rename the new file to preserve the original."})
        return _reply(201, {"message": "Evidence saved on this device.", "path": payload["path"]})
    if route == "/api/workspace/export" and method == "GET":
        try:
            target = _workspace_path(parse_qs(parsed.query).get("path", [None])[0])
        except ValueError as error:
            return _reply(400, {"error": str(error)})
        if not target.is_file():
            return _reply(404, {"error": "Evidence file not found."})
        if target.stat().st_size > MAX_RESPONSE_BYTES:
            return _reply(413, {"error": "This file exceeds the mobile export size limit."})
        return _document(target.read_bytes(), mimetypes.guess_type(target.name)[0] or "application/octet-stream", target.name)
    handler = InProcessHandler(DATABASE_PATH, path, method, body)
    data = handler.wfile.getvalue()
    headers = dict(handler.response_headers)
    if method == "GET" and route in {"/", "/index.html"} and handler.status == 200:
        page = data.decode("utf-8").replace('<html lang=', '<html data-runtime="ios" lang=', 1)
        page = page.replace("<head>", '<head><script src="/academy-ios.js"></script>', 1)
        data = page.encode("utf-8")
    if len(data) > MAX_RESPONSE_BYTES:
        return _reply(413, {"error": "This export exceeds the mobile size limit. Export smaller evidence files separately."})
    return _reply(handler.status, data, headers)


def dispatch_json(request_json):
    """JSON in/out is the only interface exposed to the trusted app webview.

    ``path`` is a root-relative app URL; ``method`` supports GET, HEAD, POST,
    DELETE; ``bodyBase64`` carries exact request bytes. Native code serializes
    calls on its Python queue and independently verifies the webview origin.
    """
    if _roots is None:
        return json.dumps(_reply(503, {"error": "The Academy is still opening. Please retry."}))
    try:
        if not isinstance(request_json, str) or len(request_json) > MAX_ENVELOPE_CHARS:
            return json.dumps(_reply(413, {"error": "Request exceeds the mobile size limit."}))
        request = json.loads(request_json)
        if not isinstance(request, dict):
            raise ValueError()
        path = request.get("path", "")
        method = request.get("method", "GET")
        encoded = request.get("bodyBase64", "")
        if not isinstance(path, str) or not isinstance(method, str) or not isinstance(encoded, str):
            raise ValueError()
        parsed = urlsplit(path)
        decoded_path = unquote(unquote(parsed.path))
        if (not path.startswith("/") or path.startswith("//") or len(path) > 4096
                or parsed.scheme or parsed.netloc or parsed.fragment or "\\" in decoded_path
                or any(ord(char) < 32 for char in unquote(path))
                or any(part in {".", ".."} for part in decoded_path.split("/"))):
            return json.dumps(_reply(400, {"error": "Use a local Academy URL."}))
        if method not in {"GET", "HEAD", "POST", "DELETE"}:
            return json.dumps(_reply(405, {"error": "Method not allowed."}))
        body = base64.b64decode(encoded, validate=True)
        body_limit = (MAX_BACKUP_BYTES * 4 // 3 + 1024) if parsed.path == "/api/backup/restore" else MAX_BODY_BYTES
        if len(body) > body_limit:
            return json.dumps(_reply(413, {"error": "Request exceeds the mobile size limit."}))
        if method in {"GET", "HEAD"} and body:
            raise ValueError()
        if body and method == "POST":
            value = json.loads(body)
            if not isinstance(value, dict):
                raise ValueError()
        return json.dumps(_handle(path, method, body), ensure_ascii=False)
    except (ValueError, TypeError, AttributeError, binascii.Error, UnicodeError):
        return json.dumps(_reply(400, {"error": "Invalid Academy request."}))
    except Exception:
        # A learner-facing response must not reveal sandbox paths or private data.
        return json.dumps(_reply(500, {"error": "The Academy could not complete this request. Your saved work is kept on this device."}))
