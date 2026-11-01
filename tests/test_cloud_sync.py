"""Sync loss prevention, portable execution, and shared route behavior."""
import base64
import ast
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

from backend.app import initialise_database
from backend.cloud_snapshot import capture, curriculum_digest, inspect, restore, hydrate_saved
from backend.cloud_sync import SyncManager
from backend.config import CONTENT_DIR
from backend.portable_runner import run
from backend.transport import InProcessHandler


class CloudSyncTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.database = self.root / "academy.db"
        self.workspace = self.root / "workspace"
        connection = initialise_database(self.database)
        connection.close()
        self.content_hash = curriculum_digest(CONTENT_DIR)

    def tearDown(self):
        self.temporary.cleanup()

    def note(self, title):
        handler = InProcessHandler(self.database, "/api/notes", "POST", json.dumps({"title": title, "body": "Evidence", "tags": []}).encode())
        self.assertEqual(handler.status, 200)

    def snapshot(self):
        return capture(self.database, self.workspace, self.content_hash)

    def manager(self):
        directory = self.root / ".academy-sync"
        directory.mkdir()
        (directory / "device.json").write_text(json.dumps({"url": "https://academy.invalid", "token": "test-only-device-token"}))
        return SyncManager(self.database, self.workspace, CONTENT_DIR, directory)

    def test_snapshot_roundtrip_restores_notes_and_binary_workspace(self):
        self.note("before")
        path = self.workspace / "projects/example/evidence.csv"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"name,value\r\none,2\r\n")
        original = self.snapshot()
        self.note("after")
        path.write_bytes(b"changed")
        restore(original, self.database, self.workspace, self.content_hash)
        self.assertEqual(self.snapshot()["digest"], original["digest"])
        self.assertEqual(path.read_bytes(), b"name,value\r\none,2\r\n")

    def test_curriculum_upgrade_hydrates_saved_learner_before_reseeding(self):
        self.note("Retain this learner note")
        connection = sqlite3.connect(self.database)
        connection.execute("INSERT INTO settings VALUES ('appearance','dark')")
        connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) VALUES ('fnd-files-and-directories','2026-10-01')")
        connection.execute("UPDATE lessons SET title='Old lesson title' WHERE id='fnd-files-and-directories'")
        connection.commit(); connection.close()
        evidence = self.workspace / "projects/example/evidence.csv"
        evidence.parent.mkdir(parents=True); evidence.write_bytes(b"value\n42\n")
        old = capture(self.database, self.workspace, "previous-curriculum")
        target = self.root / "updated.db"
        fresh = initialise_database(target); fresh.close()
        current = hydrate_saved(old, target, self.root / "restored", self.content_hash, initialise_database)
        self.assertEqual(current["digest"], old["digest"])
        self.assertEqual(current["content_hash"], self.content_hash)
        check = sqlite3.connect(target)
        self.assertNotEqual(check.execute("SELECT title FROM lessons WHERE id='fnd-files-and-directories'").fetchone()[0], "Old lesson title")
        self.assertEqual(check.execute("SELECT value FROM settings WHERE key='appearance'").fetchone()[0], "dark")
        check.close()
        self.assertEqual((self.root / "restored/projects/example/evidence.csv").read_bytes(), evidence.read_bytes())

    def test_matching_progress_cannot_hide_curriculum_version_mismatch(self):
        manager = self.manager()
        old = self.snapshot(); old["content_hash"] = "old-version"
        manager._remote = lambda *args: {"revision": 4, "snapshot": old}
        self.assertEqual(manager.sync_once()["state"], "offline")
        self.assertIn("versions differ", manager.status()["message"])
        self.assertFalse(manager.metadata_path.exists())

    def test_preferences_are_validated_and_participate_in_snapshot_sync(self):
        before = self.snapshot()["digest"]
        handler = InProcessHandler(self.database, "/api/settings", "POST", b'{"theme":"dark","reading_size":"large","motion":"reduce","learning_path":"data-science"}')
        self.assertEqual(handler.status, 200)
        handler = InProcessHandler(self.database, "/api/settings")
        self.assertEqual(json.loads(handler.wfile.getvalue()), {"theme":"dark","reading_size":"large","motion":"reduce","learning_path":"data-science","profile_name":""})
        self.assertNotEqual(self.snapshot()["digest"], before)
        for body in (b'{"theme":"unknown"}', b'{"theme":[]}', b'{"arbitrary":"value"}', b'[]'):
            self.assertEqual(InProcessHandler(self.database, "/api/settings", "POST", body).status, 400)

    def test_exported_backup_restores_database_and_verified_evidence_files(self):
        from backend.backup_export import export_backup
        from scripts.restore_learner_data import restore_backup
        self.note("Backup test")
        evidence = self.workspace / "projects/example/report.md"
        evidence.parent.mkdir(parents=True); evidence.write_text("A test finding")
        archive = self.root / "portable.zip"
        archive.write_bytes(export_backup(self.database, self.workspace))
        target = self.root / "restored.db"
        workspace = self.root / "restored-workspace"
        restore_backup(archive, target, workspace)
        self.assertEqual(capture(target, workspace, self.content_hash)["digest"], self.snapshot()["digest"])

    def test_windows_file_digest_matches_worker_bundle_with_prefix_directories(self):
        content = self.root / "curriculum"
        files = {"content/lessons/ml/example.md": "one\n", "content/lessons/ml-engineering/example.md": "two\n"}
        for name, body in files.items():
            path = content / name[len("content/"):]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body.replace("\n", "\r\n").encode())
        source = Path(__file__).resolve().parents[1] / "cloudflare/entry.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "bundled_content_hash")
        namespace = {"hashlib": hashlib, "FILES": files}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"), namespace)
        self.assertEqual(curriculum_digest(content), namespace["bundled_content_hash"]())

    def test_unsafe_paths_bad_images_and_digest_tampering_are_rejected(self):
        original = self.snapshot()
        for name in ("../secret", "projects/../../secret", "C:/secret", "/tmp/secret", "projects\\escape.md"):
            state = copy.deepcopy(original)
            state["files"][name] = base64.b64encode(b"bad").decode()
            with self.assertRaises(ValueError):
                inspect(state, self.content_hash)
        state = copy.deepcopy(original)
        state["digest"] = "wrong"
        with self.assertRaises(ValueError): inspect(state, self.content_hash)
        with self.assertRaises(ValueError): inspect(original, "wrong-curriculum")

    def test_cloud_and_local_changes_are_retained_as_a_conflict(self):
        manager = self.manager()
        base = self.snapshot()
        manager.metadata = {"digest": base["digest"], "revision": 1}
        self.note("cloud")
        cloud = self.snapshot()
        restore(base, self.database, self.workspace, self.content_hash)
        self.note("pc")
        local = self.snapshot()
        writes = []
        def remote(method="GET", payload=None):
            if method == "POST": writes.append(payload)
            return {"revision": 2, "snapshot": cloud}
        manager._remote = remote
        status = manager.sync_once()
        self.assertEqual(status["state"], "conflict")
        self.assertEqual(writes, [])
        self.assertEqual(self.snapshot()["digest"], local["digest"])
        self.assertEqual(len(list((manager.directory / "backups").glob("*.json"))), 2)

    def test_remote_only_changes_download_with_a_backup(self):
        manager = self.manager()
        base = self.snapshot()
        self.note("cloud")
        cloud = self.snapshot()
        restore(base, self.database, self.workspace, self.content_hash)
        manager.metadata = {"digest": base["digest"], "revision": 1}
        manager._remote = lambda *args, **kwargs: {"revision": 2, "snapshot": cloud}
        self.assertEqual(manager.sync_once()["state"], "synced")
        self.assertEqual(self.snapshot()["digest"], cloud["digest"])
        self.assertEqual(len(list((manager.directory / "backups").glob("*.json"))), 1)

    def test_empty_cloud_receives_local_state_and_compare_revision(self):
        manager = self.manager()
        self.note("pc")
        writes = []
        def remote(method="GET", payload=None):
            if method == "GET": return {"revision": 0, "snapshot": None}
            writes.append(payload)
            return {"revision": 1}
        manager._remote = remote
        self.assertEqual(manager.sync_once()["state"], "synced")
        self.assertEqual(writes[0]["expected_revision"], 0)
        self.assertEqual(writes[0]["snapshot"]["digest"], self.snapshot()["digest"])

    def test_offline_keeps_local_progress_and_never_leaks_device_token(self):
        manager = self.manager()
        original = self.snapshot()["digest"]
        def unavailable(*args): raise OSError("No connection")
        manager._remote = unavailable
        self.assertEqual(manager.sync_once()["state"], "offline")
        self.assertEqual(self.snapshot()["digest"], original)
        self.assertNotIn(manager.config["token"], json.dumps(manager.status()))

    def test_upgrade_marker_prevents_all_network_sync_until_removed(self):
        manager = self.manager()
        marker = manager.directory / 'upgrade-paused'
        marker.write_text('Upgrade pending',encoding='utf-8')
        manager._remote = mock.Mock(side_effect=AssertionError('Network must stay paused'))
        self.assertEqual(manager.sync_once()['state'],'upgrade')
        self.assertEqual(manager.sync_once('cloud')['state'],'upgrade')
        manager._remote.assert_not_called()
        marker.unlink()
        manager._remote = mock.Mock(return_value={'snapshot':self.snapshot(),'revision':1})
        self.assertEqual(manager.sync_once()['state'],'synced')

    def test_portable_runner_supports_functions_and_bounds_execution(self):
        self.assertEqual(run("def total(values):\n    return sum(values)\nprint(total([2, 3, 4]))"), (True, "9"))
        for code in ("import os", "print(__builtins__)", "x = [1] * 1000000", "for i in range(1000):\n    for j in range(1000):\n        x = i + j", "def recurse():\n    return recurse()\nrecurse()"):
            self.assertFalse(run(code)[0], code)

    def test_shared_routes_return_dashboard_and_reject_unknown_methods(self):
        handler = InProcessHandler(self.database, "/api/dashboard")
        self.assertEqual(json.loads(handler.wfile.getvalue())["total_lessons"], len(json.loads((CONTENT_DIR/"curriculum/curriculum.json").read_text(encoding="utf-8"))["lessons"]))
        self.assertEqual(InProcessHandler(self.database, "/api/dashboard", "PUT").status, 405)

    def test_sql_runtime_without_extension_loading_still_enforces_read_only(self):
        from backend import sql_runner
        real_connect = sqlite3.connect
        class NoExtensions:
            def __init__(self, *args, **kwargs): self.connection = real_connect(*args, **kwargs)
            def __getattr__(self, name):
                if name == "enable_load_extension": raise AttributeError(name)
                return getattr(self.connection, name)
        with mock.patch.object(sql_runner.sqlite3, "connect", NoExtensions):
            ok, result = sql_runner.run("SELECT COUNT(*) AS count FROM products")
            self.assertTrue(ok, result)
            self.assertFalse(sql_runner.run("DELETE FROM products")[0])
            self.assertFalse(sql_runner.run("SELECT load_extension('anything')")[0])


if __name__ == "__main__": unittest.main()
