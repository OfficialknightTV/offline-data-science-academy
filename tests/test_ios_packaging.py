"""iOS staging must retain curriculum bytes and exclude private workstation files."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ios_prepare", ROOT / "mobile/ios/scripts/prepare.py")
PREPARE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PREPARE)
HELPER_SPEC = importlib.util.spec_from_file_location("ios_vendor_helper", ROOT / "mobile/ios/scripts/vendor_helper.py")
HELPER = importlib.util.module_from_spec(HELPER_SPEC)
HELPER_SPEC.loader.exec_module(HELPER)


class IOSPackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="mbani-ios-package-")
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def write(self, name, body=b"fixture"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return path

    def test_only_reviewed_resources_and_explicit_ios_entry_are_shipped(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        reviewed = {"backend/app.py": b"# fixture backend\n", "frontend/index.html": b"<html>MBANI</html>",
                    "content/lessons/start.md": b"# Lesson\n", "brand/MBANI_PARENT_MASTER.svg": b"<svg/>"}
        private = ["database/academy.db", "workspace/private.txt", "frontend/.env.production",
                   "content/personal.sqlite", "backend/secrets.key", "backend/__pycache__/old.pyc"]
        for name, body in reviewed.items():
            self.write(name, body)
        for name in private:
            self.write(name, b"NEVER SHIP")
        subprocess.run(["git", "-c", f"safe.directory={self.root.as_posix()}", "add", "--force", "."], cwd=self.root, check=True)
        self.write("frontend/unreviewed-note.txt", b"UNTRACKED")
        ios = self.root / "mobile/ios"
        self.write("mobile/ios/python/academy_ios.py", b"# entry\n")
        self.write("mobile/ios/App/academy-ios.js", b"// bridge\n")
        self.write("mobile/ios/Assets.xcassets/Contents.json", b'{}')
        for name in PREPARE.EXTRA_RESOURCES:
            self.write(name, b"# reviewed restore helper\n")
        stage = self.root / "stage"
        manifest = PREPARE.stage_resources(self.root, ios, stage)
        for name, body in reviewed.items():
            self.assertEqual((stage / "app" / name).read_bytes(), body)
            self.assertEqual(manifest["files"]["app/" + name], hashlib.sha256(body).hexdigest())
        packaged = "\n".join(manifest["files"])
        for name in private + ["frontend/unreviewed-note.txt"]:
            self.assertNotIn("app/" + name, manifest["files"])
        self.assertIn("app/academy_ios.py", manifest["files"])
        self.assertIn("app/frontend/academy-ios.js", manifest["files"])
        for name in PREPARE.EXTRA_RESOURCES:
            self.assertIn("app/" + name, manifest["files"])
        self.assertNotIn("database/", packaged)
        self.assertFalse(manifest["learner_data_included"])
        self.assertFalse(manifest["cloud_credentials_included"])

    def test_stage_refuses_existing_destination(self):
        destination = self.root / "stage"
        destination.mkdir()
        marker = destination / "keep"
        marker.write_text("unchanged")
        with self.assertRaises(FileExistsError):
            PREPARE.stage_resources(self.root, self.root, destination)
        self.assertEqual(marker.read_text(), "unchanged")

    def test_runtime_is_verified_before_it_is_used(self):
        archive = self.write("runtime.tar.gz", b"locked archive fixture")
        lock = {"bytes": archive.stat().st_size, "sha256": PREPARE.digest(archive)}
        self.assertEqual(PREPARE.verified_archive(archive, lock, False), archive)
        archive.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "checksum/size mismatch"):
            PREPARE.verified_archive(archive, lock, False)

    def test_runtime_archive_cannot_escape_extraction(self):
        archive = self.root / "unsafe.tar.gz"
        with tarfile.open(archive, "w:gz") as stream:
            member = tarfile.TarInfo("../outside.txt")
            member.size = 6
            stream.addfile(member, io.BytesIO(b"unsafe"))
        with self.assertRaisesRegex(ValueError, "Unsafe runtime"):
            PREPARE.extract_runtime(archive, self.root / "vendor")
        self.assertFalse((self.root / "outside.txt").exists())

    def test_unknown_links_are_rejected(self):
        archive = self.root / "unsafe-link.tar.gz"
        with tarfile.open(archive, "w:gz") as stream:
            member = tarfile.TarInfo("Python.xcframework/escape")
            member.type = tarfile.SYMTYPE
            member.linkname = "../../private"
            stream.addfile(member)
        with self.assertRaisesRegex(ValueError, "Unsafe runtime"):
            PREPARE.extract_runtime(archive, self.root / "vendor")

    def test_official_runtime_lock_is_pinned_with_integrity_metadata(self):
        lock = json.loads((ROOT / "mobile/ios/requirements-runtime.json").read_text(encoding="utf-8"))
        self.assertTrue(lock["url"].startswith("https://github.com/beeware/Python-Apple-support/releases/download/"))
        self.assertRegex(lock["sha256"], r"^[0-9a-f]{64}$")
        self.assertGreater(lock["bytes"], 1_000_000)
        self.assertRegex(lock["build_helper"]["sha256"], r"^[0-9a-f]{64}$")

    def test_vendor_fix_changes_only_the_single_reviewed_redirection(self):
        source = b"#!/bin/bash\n# Preserve upstream bytes\n" + HELPER.UNQUOTED + b"\n# End\n"
        fixed = HELPER.corrected_helper(source, hashlib.sha256(source).hexdigest())
        self.assertEqual(fixed, source.replace(HELPER.UNQUOTED, HELPER.QUOTED, 1))
        self.assertEqual(fixed.count(HELPER.QUOTED), 1)
        self.assertEqual(fixed.replace(HELPER.QUOTED, HELPER.UNQUOTED, 1), source)

    def test_vendor_fix_refuses_changed_hash_or_changed_line_layout(self):
        source = HELPER.UNQUOTED + b"\n"
        with self.assertRaisesRegex(ValueError, "pinned runtime"):
            HELPER.corrected_helper(source, "0" * 64)
        for unexpected in [b"# new helper version\n", source * 2]:
            with self.assertRaisesRegex(ValueError, "exactly once"):
                HELPER.corrected_helper(unexpected, hashlib.sha256(unexpected).hexdigest())


if __name__ == "__main__":
    unittest.main()
