"""Exercise the iOS transport with fresh private data and real Academy routes.

An isolated worker prevents mobile runtime configuration from leaking into the
desktop test suite. It rejects subprocess and socket use during requests.
"""
import base64
from contextlib import closing
import io
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import quote
import zipfile


ROOT = Path(__file__).resolve().parents[1]
WORKER = r'''
import sys
from unittest.mock import patch
sys.path.insert(0, sys.argv[1] + "/mobile/ios/python")
import academy_ios
with patch("subprocess.Popen", side_effect=AssertionError("iOS cannot spawn processes")):
    academy_ios.initialize(sys.argv[1], sys.argv[2])
    with patch("socket.socket", side_effect=AssertionError("iOS adapter must not open sockets")):
        print("READY", flush=True)
        for line in sys.stdin:
            print(academy_ios.dispatch_json(line), flush=True)
'''


class IOSRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="academy-ios-")
        self.data_root = Path(self.directory.name)
        self.start_worker()

    def start_worker(self):
        self.worker = subprocess.Popen([sys.executable, "-u", "-B", "-c", WORKER, str(ROOT), str(self.data_root)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8")
        line = self.worker.stdout.readline().strip()
        if line != "READY":
            self.worker.wait(timeout=15)
            self.fail("iOS runtime failed to initialize: " + self.worker.stderr.read())

    def stop_worker(self):
        self.worker.stdin.close()
        self.worker.wait(timeout=15)
        errors = self.worker.stderr.read()
        self.worker.stdout.close()
        self.worker.stderr.close()
        self.assertEqual(self.worker.returncode, 0, errors)

    def tearDown(self):
        try:
            if self.worker.poll() is None:
                self.stop_worker()
        finally:
            self.directory.cleanup()

    def envelope(self, value):
        self.worker.stdin.write(value + "\n")
        self.worker.stdin.flush()
        line = self.worker.stdout.readline()
        if not line:
            self.fail("iOS worker stopped while handling a request.")
        return json.loads(line)

    def request(self, path, method="GET", payload=None, raw_body=None):
        body = raw_body if raw_body is not None else (json.dumps(payload).encode() if payload is not None else b"")
        response = self.envelope(json.dumps({"path": path, "method": method,
            "bodyBase64": base64.b64encode(body).decode("ascii")}))
        response["bytes"] = base64.b64decode(response["bodyBase64"], validate=True)
        response["json"] = None
        if response["headers"].get("Content-Type", "").startswith("application/json"):
            response["json"] = json.loads(response["bytes"])
        self.assertEqual(int(response["headers"]["Content-Length"]), len(response["bytes"]))
        return response

    def unlock_python(self):
        for lesson in ("fnd-files-and-directories", "fnd-terminal", "py-install-and-run"):
            if lesson == "fnd-terminal":
                answer = self.request("/api/exercises/terminal-path-choice/submit", "POST", {"answer": "a"})
                self.assertTrue(answer["json"]["correct"])
            result = self.request("/api/lessons/" + lesson + "/complete", "POST", {})
            self.assertTrue(result["json"]["completed"], lesson)

    def test_bundled_curriculum_dashboard_and_runtime(self):
        dashboard = self.request("/api/dashboard")
        self.assertEqual(dashboard["status"], 200)
        self.assertGreater(dashboard["json"]["total_lessons"], 80)
        self.assertEqual(dashboard["json"]["completed_lessons"], 0)
        runtime = self.request("/api/runtime")["json"]
        self.assertEqual(runtime["mode"], "ios")
        self.assertTrue(runtime["capabilities"]["python_practice"])
        self.assertFalse(runtime["capabilities"]["desktop_labs"])

    def test_index_installs_fetch_bridge_before_existing_scripts(self):
        result = self.request("/")
        self.assertEqual(result["status"], 200)
        page = result["bytes"].decode()
        self.assertIn('data-runtime="ios"', page)
        self.assertLess(page.index('src="/academy-ios.js"'), page.index('src="theme.js'))
        asset = self.request("/assets/mbani-parent.svg")
        self.assertEqual(asset["status"], 200)
        self.assertIn(b"<svg", asset["bytes"])

    def test_progress_notes_and_settings_survive_runtime_restart(self):
        self.assertTrue(self.request("/api/lessons/fnd-files-and-directories/complete", "POST", {})["json"]["completed"])
        note = self.request("/api/notes", "POST", {"title": "Bus stop revision", "body": "Review the CSV totals offline.", "tags": ["revision"]})
        self.assertEqual(note["status"], 200)
        self.request("/api/settings", "POST", {"theme": "dark", "profile_name": "Mobile learner"})
        self.stop_worker()
        self.start_worker()
        self.assertEqual(self.request("/api/dashboard")["json"]["completed_lessons"], 1)
        self.assertEqual(self.request("/api/notes")["json"][0]["body"], "Review the CSV totals offline.")
        self.assertEqual(self.request("/api/settings")["json"]["theme"], "dark")
        profile = self.request("/api/account")["json"]
        self.assertEqual(profile["display_name"], "Mobile learner")
        self.assertEqual(profile["email"], "")

    def test_python_changed_input_grading_without_subprocess(self):
        self.unlock_python()
        result = self.request("/api/exercises/python-net-sales/submit", "POST",
            {"answer": "def solve(sales, refunds):\n    return sales - refunds"})
        self.assertEqual(result["status"], 200)
        self.assertTrue(result["json"]["correct"])
        wrong = self.request("/api/exercises/python-net-sales/submit", "POST", {"answer": "def solve(sales, refunds):\n    return 12070"})
        self.assertFalse(wrong["json"]["correct"])

    def test_python_loop_budget_and_import_restriction(self):
        self.unlock_python()
        loop = self.request("/api/exercises/python-net-sales/submit", "POST",
            {"answer": "def solve(sales, refunds):\n    for outer in range(1000):\n        for inner in range(1000):\n            sales = sales + 1\n    return sales - refunds"})
        self.assertFalse(loop["json"]["correct"])
        self.assertIn("limit", loop["json"]["feedback"].lower())
        imported = self.request("/api/exercises/python-net-sales/submit", "POST",
            {"answer": "import os\ndef solve(sales, refunds):\n    return sales - refunds"})
        self.assertFalse(imported["json"]["correct"])

    def test_sql_real_grading_without_network(self):
        result = self.request("/api/exercises/sql-stationery-products/submit", "POST",
            {"answer": "SELECT name, price FROM products WHERE category = 'Stationery' ORDER BY price"})
        self.assertEqual(result["status"], 200)
        self.assertTrue(result["json"]["correct"])
        self.assertGreater(len(result["json"]["output"]["rows"]), 0)

    def test_existing_prerequisites_and_certificate_rules_are_enforced(self):
        locked = self.request("/api/exercises/python-net-sales/submit", "POST", {"answer": "print(12070)"})
        self.assertEqual(locked["status"], 409)
        self.assertIn("py-install-and-run", locked["json"]["missing_prerequisites"])
        certificate = self.request("/api/certificates", "POST", {"scope_key": "course:data-science", "learner_name": "Mobile learner"})
        self.assertEqual(certificate["status"], 409)

    def test_binary_case_bundle_and_html_certificate_export(self):
        bundle = self.request("/api/external-labs/core-v1/bundle")
        self.assertEqual(bundle["status"], 200)
        self.assertIn("attachment", bundle["headers"]["Content-Disposition"])
        with zipfile.ZipFile(io.BytesIO(bundle["bytes"])) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn("MBANI-core-v1/START_HERE.md", archive.namelist())
        preview = self.request("/api/certificates/preview")
        self.assertEqual(preview["status"], 200)
        self.assertIn(b"<html", preview["bytes"])

    def test_private_backup_contains_saved_note_and_no_device_credentials(self):
        self.request("/api/notes", "POST", {"title": "Offline", "body": "Saved evidence"})
        backup = self.request("/api/backup")
        self.assertEqual(backup["status"], 200)
        with zipfile.ZipFile(io.BytesIO(backup["bytes"])) as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()
            self.assertFalse(any("device.json" in name or "token" in name for name in names))
            database_name = next(name for name in names if name.endswith("academy.db"))
            database = self.data_root / "backup-check.db"
            database.write_bytes(archive.read(database_name))
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute("SELECT body FROM notes").fetchone()[0], "Saved evidence")

    def test_notebook_templates_and_workspace_exports_work_without_jupyter(self):
        status = self.request("/api/jupyter/status")["json"]
        self.assertFalse(status["available"])
        self.assertTrue(status["can_export"])
        template = self.request("/api/notebook-template")
        self.assertEqual(template["headers"]["Content-Type"], "application/zip")
        self.assertIn("mbani-starter-notebook.zip", template["headers"]["Content-Disposition"])
        with zipfile.ZipFile(io.BytesIO(template["bytes"])) as archive:
            self.assertIsNone(archive.testzip())
            document = json.loads(archive.read("starter_sales_analysis.ipynb"))
            self.assertEqual(document["nbformat"], 4)
            self.assertEqual(archive.read("content/datasets/sales/starter_sales.csv"),
                (ROOT / "content/datasets/sales/starter_sales.csv").read_bytes())
            self.assertIn("content/datasets/sales/README.md", archive.namelist())
            self.assertIn("START_HERE.md", archive.namelist())
            extracted = self.data_root / "bundle-execution-check"
            archive.extractall(extracted)
        execution = subprocess.run([sys.executable, "-B", "-c", (
            "import json\n"
            "document=json.load(open('starter_sales_analysis.ipynb',encoding='utf-8'))\n"
            "namespace={}\n"
            "for cell in document['cells']:\n"
            "    if cell['cell_type']=='code':exec(''.join(cell['source']),namespace)\n"
            "assert len(namespace['sales'])>0\n"
            "assert len(namespace['revenue_by_region'])>0\n")],
            cwd=extracted, capture_output=True, text=True, timeout=15)
        self.assertEqual(execution.returncode, 0, execution.stderr)
        created = self.request("/api/jupyter/notebooks/starter-sales-analysis", "POST", {})
        self.assertEqual(created["status"], 200)
        self.assertEqual(created["json"]["download_filename"], "mbani-starter-notebook.zip")
        saved = self.request(created["json"]["download_url"])
        self.assertEqual(saved["bytes"], template["bytes"])
        raw = self.request(created["json"]["notebook_url"])
        self.assertEqual(json.loads(raw["bytes"]), document)
        edited = json.loads(raw["bytes"])
        edited["cells"][0]["source"].append("My preserved learner annotation.\n")
        (self.data_root / "workspace/notebooks/starter-sales-analysis.ipynb").write_text(json.dumps(edited), encoding="utf-8")
        saved = self.request(created["json"]["download_url"])
        with zipfile.ZipFile(io.BytesIO(saved["bytes"])) as archive:
            self.assertEqual(json.loads(archive.read("starter_sales_analysis.ipynb")), edited)
        duplicate = self.request("/api/jupyter/notebooks/starter-sales-analysis", "POST", {})
        self.assertEqual(duplicate["status"], 409)
        self.assertTrue(duplicate["json"]["recoverable"])
        self.assertEqual(duplicate["json"]["download_url"], created["json"]["download_url"])
        previous = self.request(duplicate["json"]["download_url"])
        with zipfile.ZipFile(io.BytesIO(previous["bytes"])) as archive:
            self.assertEqual(json.loads(archive.read("starter_sales_analysis.ipynb")), edited)

    def test_mobile_evidence_upload_preserves_existing_file(self):
        name = "projects/beginner-sales-analysis/mobile-report.txt"
        payload = {"path": name, "data": base64.b64encode(b"first analysis").decode()}
        saved = self.request("/api/workspace", "POST", payload)
        self.assertEqual(saved["status"], 201)
        payload["data"] = base64.b64encode(b"changed").decode()
        self.assertEqual(self.request("/api/workspace", "POST", payload)["status"], 409)
        exported = self.request("/api/workspace/export?path=" + quote(name, safe=""))
        self.assertEqual(exported["bytes"], b"first analysis")

    def test_evidence_traversal_is_rejected(self):
        for name in ("../secret", "/etc/passwd", "notebooks/../../database/academy.db", "database/academy.db", "projects/x\\secret", "projects/x:secret"):
            with self.subTest(name=name):
                result = self.request("/api/workspace", "POST", {"path": name, "data": "YQ=="})
                self.assertEqual(result["status"], 400)
                self.assertEqual(self.request("/api/workspace/export?path=" + quote(name, safe=""))["status"], 400)

    def test_unsafe_url_schemes_hosts_and_traversal_are_rejected(self):
        for path in ("https://example.com/api/dashboard", "//example.com/api/dashboard", "/../backend/config.py", "/%2e%2e/backend/config.py", "/%252e%252e/backend/config.py", "/assets\\..\\..\\secret", "/api/dashboard#fragment", "/api/%00dashboard"):
            with self.subTest(path=path):
                self.assertEqual(self.request(path)["status"], 400)

    def test_invalid_json_bodies_and_unsupported_methods(self):
        for text in ("{}", "[]", "not json", '{"path":"/api/dashboard","bodyBase64":"!"}'):
            with self.subTest(text=text):
                self.assertEqual(self.envelope(text)["status"], 400)
        self.assertEqual(self.request("/api/notes", "POST", raw_body=b"[1,2]")["status"], 400)
        self.assertEqual(self.request("/api/notes", "POST", raw_body=b"{")["status"], 400)
        self.assertEqual(self.request("/api/dashboard", "PATCH")["status"], 405)

    def test_desktop_launch_and_sync_never_spawn_processes(self):
        for path in ("/api/jupyter/launch", "/api/sync/run", "/api/tools/install", "/api/owner/login"):
            with self.subTest(path=path):
                result = self.request(path, "POST", {})
                self.assertEqual(result["status"], 409)
                self.assertTrue(result["json"]["desktop_required"])

    def test_mobile_evidence_size_limit(self):
        large = base64.b64encode(b"x" * 1_000_001).decode()
        self.assertEqual(self.request("/api/workspace", "POST", {"path": "projects/demo/report.txt", "data": large})["status"], 413)

    def test_aggregate_evidence_limit_rejects_new_files_and_keeps_backup_working(self):
        payload = base64.b64encode(b"e" * 1_000_000).decode("ascii")
        for number in range(8):
            result = self.request("/api/workspace", "POST", {"path": f"projects/quota/file-{number}.txt", "data": payload})
            self.assertEqual(result["status"], 201)
        rejected = self.request("/api/workspace", "POST", {"path": "projects/quota/excess.txt", "data": "YQ=="})
        self.assertEqual(rejected["status"], 413)
        self.assertIn("8 MB", rejected["json"]["error"])
        self.assertFalse((self.data_root / "workspace/projects/quota/excess.txt").exists())
        self.assertEqual(self.request("/api/jupyter/notebooks/starter-sales-analysis", "POST", {})["status"], 413)
        self.assertFalse((self.data_root / "workspace/notebooks").exists())
        backup = self.request("/api/backup")
        self.assertEqual(backup["status"], 200)
        with zipfile.ZipFile(io.BytesIO(backup["bytes"])) as archive:
            files = [name for name in archive.namelist() if name.startswith("workspace/")]
            self.assertEqual(len(files), 8)
            self.assertEqual(archive.read("workspace/projects/quota/file-0.txt"), b"e" * 1_000_000)

    def test_workspace_file_count_limit_preserves_current_files_and_backup(self):
        folder = self.data_root / "workspace/projects/count"
        folder.mkdir(parents=True)
        for number in range(2046):
            (folder / f"evidence-{number}.txt").write_bytes(b"")
        result = self.request("/api/workspace", "POST", {"path": "projects/count/excess.txt", "data": "YQ=="})
        self.assertEqual(result["status"], 413)
        self.assertIn("2,046", result["json"]["error"])
        self.assertEqual(len(list(folder.iterdir())), 2046)
        backup = self.request("/api/backup")
        self.assertEqual(backup["status"], 200)
        with zipfile.ZipFile(io.BytesIO(backup["bytes"])) as archive:
            self.assertEqual(len(archive.namelist()), 2048)

    def test_notebook_quota_preflight_keeps_existing_data_and_creates_no_partial_files(self):
        root = self.data_root / "workspace"
        csv = (ROOT / "content/datasets/sales/starter_sales.csv").read_bytes()
        csv_target = root / "notebooks/content/datasets/sales/starter_sales.csv"
        csv_target.parent.mkdir(parents=True)
        csv_target.write_bytes(csv)
        remaining = 8_000_000 - len(csv) - 10
        filler = root / "projects/quota"
        filler.mkdir(parents=True)
        number = 0
        while remaining:
            size = min(1_000_000, remaining)
            (filler / f"file-{number}.txt").write_bytes(b"e" * size)
            remaining -= size
            number += 1
        result = self.request("/api/jupyter/notebooks/starter-sales-analysis", "POST", {})
        self.assertEqual(result["status"], 413)
        self.assertEqual(csv_target.read_bytes(), csv)
        self.assertFalse((root / "notebooks/starter-sales-analysis.ipynb").exists())
        self.assertFalse(csv_target.with_name("README.md").exists())
        self.assertEqual(self.request("/api/backup")["status"], 200)

    def test_backup_restore_rejects_oversized_workspace_members_before_replacement(self):
        self.request("/api/notes", "POST", {"title": "Keep", "body": "Original device work"})
        valid = self.request("/api/backup")["bytes"]
        with zipfile.ZipFile(io.BytesIO(valid)) as archive:
            database = archive.read("academy.db")
            manifest = json.loads(archive.read("manifest.json"))
        # Aggregate, per-file and file-count limits all apply to imported backups.
        examples = [
            {"projects/oversize/report.txt": b"e" * 1_000_001},
            {**{f"projects/aggregate/{i}.txt": b"e" * 1_000_000 for i in range(8)}, "projects/aggregate/excess.txt": b"e"},
            {f"projects/count/{i}.txt": b"" for i in range(2047)},
        ]
        for files in examples:
            with self.subTest(files=len(files)):
                image = io.BytesIO()
                record = {**manifest, "workspace_files": [{"path": name, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
                    for name, body in files.items()]}
                with zipfile.ZipFile(image, "w", zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("academy.db", database)
                    archive.writestr("manifest.json", json.dumps(record))
                    for name, body in files.items():
                        archive.writestr("workspace/" + name, body)
                result = self.request("/api/backup/restore", "POST", {"confirm": True,
                    "data": base64.b64encode(image.getvalue()).decode("ascii")})
                self.assertEqual(result["status"], 413, result["json"])
                self.assertEqual(self.request("/api/notes")["json"][0]["body"], "Original device work")
                self.assertFalse((self.data_root / "recovery/academy-before-restore.zip").exists())
        self.assertEqual(self.request("/api/backup")["status"], 200)

    def test_confirmed_backup_restore_recovers_snapshot_and_keeps_safety_copy(self):
        self.request("/api/notes", "POST", {"title": "Original", "body": "Snapshot note"})
        name = "projects/beginner-sales-analysis/backup-evidence.txt"
        self.request("/api/workspace", "POST", {"path": name, "data": "b3JpZ2luYWw="})
        # Realistic backups exceed the small evidence-request limit. Use two
        # incompressible files to verify the separate restore transport budget.
        random_bytes = random.Random(42).randbytes(800_000)
        for number in (1, 2):
            saved = self.request("/api/workspace", "POST", {"path": f"projects/demo/evidence-{number}.bin",
                "data": base64.b64encode(random_bytes).decode("ascii")})
            self.assertEqual(saved["status"], 201)
        self.request("/api/lessons/fnd-files-and-directories/complete", "POST", {})
        snapshot = self.request("/api/backup")["bytes"]
        self.assertGreater(len(snapshot), 1_400_000)
        self.request("/api/notes", "POST", {"title": "Newer", "body": "Keep this safety copy"})
        self.request("/api/workspace", "POST", {"path": "projects/newer/safety.txt", "data": "bmV3ZXI="})
        payload = {"data": base64.b64encode(snapshot).decode("ascii")}
        self.assertEqual(self.request("/api/backup/restore", "POST", payload)["status"], 409)
        self.assertEqual(len(self.request("/api/notes")["json"]), 2)
        payload["confirm"] = True
        restored = self.request("/api/backup/restore", "POST", payload)
        self.assertEqual(restored["status"], 200, restored["json"])
        self.assertTrue(restored["json"]["restored"])
        self.assertEqual(len(self.request("/api/notes")["json"]), 1)
        self.assertEqual(self.request("/api/dashboard")["json"]["completed_lessons"], 1)
        self.assertEqual(self.request("/api/workspace/export?path=" + quote(name, safe=""))["bytes"], b"original")
        safety = self.data_root / "database" / restored["json"]["safety_copy"]
        with closing(sqlite3.connect(safety)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0], 2)
        workspace_safety = list(self.data_root.glob("academy.pre-restore-workspace-*.zip"))
        self.assertEqual(len(workspace_safety), 1)
        with zipfile.ZipFile(workspace_safety[0]) as archive:
            self.assertIn("projects/newer/safety.txt", archive.namelist())
        recovery = self.request(restored["json"]["recovery_url"])
        self.assertEqual(recovery["status"], 200)
        self.assertTrue(self.request("/api/runtime")["json"]["recovery_available"])
        with zipfile.ZipFile(io.BytesIO(recovery["bytes"])) as archive:
            self.assertIn("workspace/projects/newer/safety.txt", archive.namelist())
            previous_db = self.data_root / "recovery-check.db"
            previous_db.write_bytes(archive.read("academy.db"))
            with closing(sqlite3.connect(previous_db)) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0], 2)

    def test_invalid_backup_restore_preserves_current_records(self):
        self.assertEqual(self.request("/api/backup/recovery")["status"], 404)
        self.request("/api/notes", "POST", {"title": "Keep", "body": "Current work"})
        invalid = io.BytesIO()
        with zipfile.ZipFile(invalid, "w") as archive:
            archive.writestr("academy.db", b"invalid database")
            archive.writestr("../escaped.txt", b"unsafe")
            archive.writestr("manifest.json", "{}")
        for data in (b"not a zip", invalid.getvalue()):
            result = self.request("/api/backup/restore", "POST", {"confirm": True, "data": base64.b64encode(data).decode()})
            self.assertEqual(result["status"], 400)
        self.assertEqual(self.request("/api/notes")["json"][0]["body"], "Current work")
        self.assertFalse((self.data_root.parent / "escaped.txt").exists())


if __name__ == "__main__":
    unittest.main()
