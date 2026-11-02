"""Completion gates, immutable issuance, safe print output and sync retention."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from backend.app import initialise_database
from backend import certificates
from backend.certificate_document import render
from backend.cloud_snapshot import canonical, capture, curriculum_digest, restore
from backend.config import CONTENT_DIR
from backend.services import _manifest_digest
from backend.transport import InProcessHandler


class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "academy.db"
        self.connection = initialise_database(self.database)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def complete_course(self, scope, assessments=True):
        lesson_ids = [row[0] for row in self.connection.execute("SELECT id FROM lessons WHERE level_id=?", (scope,))]
        for item in lesson_ids:
            self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id,completed_at) VALUES (?,?)", (item,"2026-10-30T12:00:00+00:00"))
        for row in self.connection.execute("SELECT id,lesson_id,metadata_json FROM exercises WHERE active=1").fetchall():
            if row[1] in lesson_ids and not json.loads(row[2]).get("optional", False):
                self.correct(row[0])
        if assessments:
            for item in certificates.policy(self.connection, CONTENT_DIR)["course_assessments"][scope]:
                self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES (?,'{}',100,1,?,?,'submitted','{\"bank_version\":2}')", (item,"2026-10-30T12:00:00+00:00","2026-10-30T12:05:00+00:00"))
        self.connection.commit()

    def correct(self, exercise_id):
        self.connection.execute("INSERT INTO exercise_attempts(exercise_id,submitted_answer,correct,score,feedback,attempted_at,runtime_output) VALUES (?,'fixture',1,100,'fixture','2026-10-30T12:00:00+00:00','')", (exercise_id,))

    def test_empty_progress_cannot_issue_course_or_programme(self):
        data = certificates.catalog(self.connection, CONTENT_DIR)
        self.assertEqual(len(data["courses"]), self.connection.execute("SELECT COUNT(*) FROM curriculum_levels WHERE status='available' AND id NOT IN ('data-analytics','ai-masterclass')").fetchone()[0])
        self.assertFalse(data["academy"]["eligible"])
        for scope in ("mathematics", "academy", "missing"):
            with self.assertRaises(ValueError): certificates.issue(self.connection, CONTENT_DIR, scope, "Test Learner")
        self.assertEqual(data["issued"], [])

    def test_lesson_clicks_alone_do_not_satisfy_practice_or_checkpoints(self):
        self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) SELECT id,'fixture' FROM lessons WHERE level_id='python'")
        self.connection.commit()
        course = next(item for item in certificates.eligibility(self.connection, CONTENT_DIR)["courses"] if item["scope_key"] == "python")
        self.assertFalse(course["eligible"])
        self.assertTrue(course["missing_exercises"])
        self.complete_course("python", assessments=False)
        with self.assertRaises(ValueError): certificates.issue(self.connection, CONTENT_DIR, "python", "Test Learner")
        self.complete_course("python")
        self.assertEqual(certificates.issue(self.connection, CONTENT_DIR, "python", "Test Learner")["certificate"]["kind"], "course")

    def test_issuance_is_idempotent_named_and_immutable(self):
        self.complete_course("mathematics")
        first = certificates.issue(self.connection, CONTENT_DIR, "mathematics", "  Test   Learner  ")
        second = certificates.issue(self.connection, CONTENT_DIR, "mathematics", "Test Learner")
        self.assertEqual(first, second)
        self.assertEqual(first["digest"], hashlib.sha256(canonical(first["certificate"])).hexdigest())
        self.assertTrue(first["certificate"]["evidence"]["exercises"])
        for statement in ("DELETE FROM certificates", "UPDATE certificates SET learner_name='Changed'"):
            with self.assertRaises(sqlite3.IntegrityError): self.connection.execute(statement)
            self.connection.rollback()
        self.assertEqual(certificates.read(self.connection, first["certificate"]["id"]), first)

    def test_network_restore_cannot_remove_an_issued_record(self):
        content_hash = curriculum_digest(CONTENT_DIR)
        before = capture(self.database, self.root / "workspace", content_hash)
        self.complete_course("mathematics")
        record = certificates.issue(self.connection, CONTENT_DIR, "mathematics", "Test Learner")
        with self.assertRaisesRegex(ValueError, "issued certificate"):
            restore(before, self.database, self.root / "workspace", content_hash)
        self.assertEqual(certificates.read(self.connection, record["certificate"]["id"]), record)

    def test_preview_does_not_issue_and_print_escapes_recipient(self):
        document = render()
        self.assertIn("DESIGN PREVIEW", document)
        self.assertIn("Not issued", document)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM certificates").fetchone()[0], 0)
        self.complete_course("mathematics")
        record = certificates.issue(self.connection, CONTENT_DIR, "mathematics", '<script>alert("x")</script>')
        document = render(record)
        self.assertNotIn('<script>alert("x")</script>', document)
        self.assertIn("&lt;script&gt;", document)
        self.assertNotIn("DESIGN PREVIEW", document)

    def test_programme_requires_projects_standalone_practice_and_reviewed_capstone(self):
        for row in self.connection.execute("SELECT id FROM curriculum_levels WHERE status='available'").fetchall():
            self.complete_course(row[0])
        self.assertFalse(certificates.eligibility(self.connection, CONTENT_DIR)["academy"]["eligible"])
        for row in self.connection.execute("SELECT id FROM exercises WHERE active=1 AND lesson_id IS NULL").fetchall(): self.correct(row[0])
        manifest = json.dumps([{"path":"report.md","bytes":10,"sha256":"a"*64}])
        for row in self.connection.execute("SELECT id FROM projects").fetchall():
            self.connection.execute("INSERT INTO project_submissions(project_id,artifact_manifest_json,reflection,rubric_json,score,status,submitted_at) VALUES (?,?,'fixture','[]',100,'submitted','fixture')", (row[0],manifest))
        for row in self.connection.execute("SELECT id FROM capstones").fetchall():
            cursor = self.connection.execute("INSERT INTO capstone_submissions(capstone_id,artifact_manifest_json,reflection,status,submitted_at) VALUES (?,?,'fixture','submitted','fixture')", (row[0],manifest))
            self.connection.execute("INSERT INTO human_submission_reviews(target_type,target_id,submission_id,artifact_manifest_sha256,reviewer_name,reviewer_role,self_attested,decision,rubric_json,notes,reviewed_at) VALUES ('capstone',?,?,?,'Test Reviewer','fixture',1,'meets_rubric','[]','fixture','fixture')", (row[0],cursor.lastrowid,_manifest_digest(manifest)))
        self.connection.commit()
        from backend import learning_paths
        paths=learning_paths.catalog(self.connection,CONTENT_DIR)['paths']
        if any(p['status']=='planned' for p in paths):
            self.assertFalse(certificates.eligibility(self.connection,CONTENT_DIR)['academy']['eligible'])
            return
        for p in paths:
            for assessment_id in learning_paths.assessment_ids(p):
                self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES (?, '{}',100,1,'fixture','fixture','submitted','{\"bank_version\":2}')",(assessment_id,))
        self.connection.commit()
        self.assertTrue(certificates.eligibility(self.connection, CONTENT_DIR)["academy"]["eligible"])
        issued = certificates.issue(self.connection, CONTENT_DIR, "academy", "Test Learner")
        self.assertEqual(len(issued["certificate"]["evidence"]["lessons"]), self.connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0])
        self.assertEqual(len(issued["certificate"]["evidence"]["assessments"]), len({a for p in paths for a in learning_paths.assessment_ids(p)} | {a for v in certificates.policy(self.connection,CONTENT_DIR)["course_assessments"].values() for a in v}))
        self.connection.execute("INSERT INTO capstone_submissions(capstone_id,artifact_manifest_json,reflection,status,submitted_at) VALUES (?,?,'revision','needs_work','later')", (row[0],manifest))
        self.connection.commit()
        self.assertFalse(certificates.eligibility(self.connection, CONTENT_DIR)["academy"]["eligible"])
        self.assertEqual(certificates.read(self.connection, issued["certificate"]["id"]), issued)

    def test_api_validates_requests_and_downloads_frozen_records(self):
        for payload in ({}, [], {"scope_key":"mathematics","learner_name":""}):
            handler = InProcessHandler(self.database, "/api/certificates", "POST", json.dumps(payload).encode())
            self.assertIn(handler.status, {400,409})
        self.complete_course("mathematics")
        handler = InProcessHandler(self.database, "/api/certificates", "POST", b'{"scope_key":"mathematics","learner_name":"Test Learner"}')
        self.assertEqual(handler.status, 200)
        item = json.loads(handler.wfile.getvalue())["certificate"]
        for suffix, content_type in (("print","text/html"),("record","application/json")):
            handler = InProcessHandler(self.database, "/api/certificates/"+item["id"]+"/"+suffix)
            self.assertEqual(handler.status, 200)
            self.assertIn(content_type, handler.response_headers["Content-Type"])
        self.assertEqual(InProcessHandler(self.database, "/api/certificates/missing").status, 404)
