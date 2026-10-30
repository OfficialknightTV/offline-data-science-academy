import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from backend import services
from backend.config import CONTENT_DIR
from backend.content_loader import seed_curriculum, seed_projects, seed_capstones
from backend.database import connect, migrate


class HumanReviewIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name) / "workspace"
        self.connection = connect(Path(self.temp.name) / "test.db")
        self.addCleanup(self.connection.close)
        migrate(self.connection)
        seed_curriculum(self.connection, CONTENT_DIR)
        seed_projects(self.connection, CONTENT_DIR)
        seed_capstones(self.connection, CONTENT_DIR)

    def capture(self, kind):
        table = "projects" if kind == "project" else "capstones"
        target = self.connection.execute(f"SELECT id FROM {table} LIMIT 1").fetchone()[0]
        artifact = self.workspace / table / target / "analysis.md"
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_bytes(b"Captured analytical evidence")
        manifest = [{"path": "analysis.md", "bytes": artifact.stat().st_size,
                     "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()}]
        if kind == "project":
            cursor = self.connection.execute("INSERT INTO project_submissions(project_id, artifact_manifest_json, reflection, rubric_json, score, status, submitted_at) VALUES (?, ?, '', '[]', 0, 'submitted', 'now')", (target, json.dumps(manifest)))
        else:
            cursor = self.connection.execute("INSERT INTO capstone_submissions(capstone_id, artifact_manifest_json, reflection, status, submitted_at) VALUES (?, ?, '', 'submitted', 'now')", (target, json.dumps(manifest)))
        self.connection.commit()
        return target, cursor.lastrowid, artifact, manifest

    def review(self, kind, target, submission):
        return services.submit_human_review(
            self.connection, kind, target, submission, "Reviewer", "Mentor", True,
            "needs_revision", [{"criterion": criterion, "rating": 2,
                                "comment": "Observation about the captured evidence."}
                               for criterion in sorted(services._HUMAN_REVIEW_CRITERIA)],
            "Clarify the calculation before making a business recommendation.", self.workspace)

    def test_unchanged_project_and_capstone_evidence_can_be_reviewed(self):
        for kind in ("project", "capstone"):
            with self.subTest(kind=kind):
                target, submission, _, _ = self.capture(kind)
                self.assertEqual(self.review(kind, target, submission)["submission_id"], submission)

    def test_changed_or_deleted_evidence_cannot_receive_review(self):
        for kind in ("project", "capstone"):
            for change in ("same_size", "different_size", "deleted"):
                with self.subTest(kind=kind, change=change):
                    target, submission, artifact, _ = self.capture(kind)
                    if change == "deleted":
                        artifact.unlink()
                    elif change == "same_size":
                        artifact.write_bytes(b"X" * artifact.stat().st_size)
                    else:
                        artifact.write_bytes(b"Revised")
                    with self.assertRaisesRegex(ValueError, "missing|changed"):
                        self.review(kind, target, submission)
                    self.assertEqual(services.list_human_reviews(self.connection, kind, target, submission), [])

    def test_manifest_cannot_point_outside_submission_folder(self):
        for kind in ("project", "capstone"):
            with self.subTest(kind=kind):
                target, submission, artifact, manifest = self.capture(kind)
                outside = artifact.parent.parent / "outside.md"
                outside.write_bytes(artifact.read_bytes())
                manifest[0]["path"] = "../outside.md"
                self.connection.execute(f"UPDATE {kind}_submissions SET artifact_manifest_json=? WHERE id=?", (json.dumps(manifest), submission))
                with self.assertRaisesRegex(ValueError, "escapes"):
                    self.review(kind, target, submission)
                self.assertEqual(services.list_human_reviews(self.connection, kind, target, submission), [])
