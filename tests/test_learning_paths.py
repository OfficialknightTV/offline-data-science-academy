"""Path access, canonical progress and evidence gates on isolated databases."""
import json
from pathlib import Path
import tempfile
import unittest
from backend.app import initialise_database
from backend import learning_paths, certificates, lesson_videos
from backend.config import CONTENT_DIR
from backend.transport import InProcessHandler


class LearningPathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / 'academy.db'
        self.connection = initialise_database(self.database)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def test_fresh_analytics_has_accessible_foundations_without_unrelated_science(self):
        p = learning_paths.status(self.connection, CONTENT_DIR, 'data-analytics')
        self.assertEqual(len(p['modules']), 8)
        self.assertTrue(p['next_lesson'])
        self.assertNotIn('ml-frame-a-learning-problem', learning_paths.lesson_ids(p))
        self.assertNotIn('git-first-repository', learning_paths.lesson_ids(p))
        self.assertFalse(p['eligible'])

    def test_shared_lesson_records_count_once_and_next_is_accessible(self):
        self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) VALUES ('fnd-files-and-directories','fixture')")
        self.connection.commit()
        for path in ('data-science','data-analytics'):
            p = learning_paths.status(self.connection, CONTENT_DIR, path)
            self.assertEqual(p['lessons_completed'], 1)
            next_id = p['next_lesson']['id']
            lesson = next(l for m in p['modules'] for l in m['lessons'] if l['id'] == next_id)
            self.assertEqual(lesson['missing_prerequisites'], [])
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM lesson_progress').fetchone()[0], 1)

    def test_scoped_interfaces_and_settings_are_validated(self):
        for path in ('/api/paths','/api/paths/data-analytics','/api/lessons?path=data-analytics','/api/dashboard?path=data-analytics'):
            self.assertEqual(InProcessHandler(self.database,path).status, 200)
        self.assertEqual(InProcessHandler(self.database,'/api/paths/unknown').status, 404)
        for choice, expected in [('data-analytics',200),('unknown',400)]:
            request = InProcessHandler(self.database,'/api/settings','POST',json.dumps({'learning_path':choice}).encode())
            self.assertEqual(request.status, expected)

    def test_planned_ai_cannot_issue_and_released_ai_has_no_video(self):
        p = learning_paths.status(self.connection, CONTENT_DIR, 'ai-masterclass')
        self.assertFalse(p['eligible'])
        self.assertFalse(p['video_enabled'])
        if p['status'] == 'available':
            self.assertEqual(len(p['modules']),24)
            lesson = p['modules'][0]['lesson_ids'][0]
            self.assertEqual(lesson_videos.for_lesson(self.connection,CONTENT_DIR,lesson,'ai-masterclass')['videos'],[])
        with self.assertRaises(ValueError): certificates.issue(self.connection,CONTENT_DIR,'path:ai-masterclass','Test Learner')

    def test_passed_flag_below_eighty_is_insufficient(self):
        p = learning_paths.get_definition(CONTENT_DIR,'data-analytics')
        checkpoint = p['modules'][0]['assessment_id']
        self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES (?,'{}',79,1,'fixture','fixture','submitted','{\"bank_version\":2}')",(checkpoint,))
        self.connection.commit()
        self.assertIn(checkpoint,learning_paths.status(self.connection,CONTENT_DIR,'data-analytics')['missing_assessments'])

    def test_written_assessments_have_no_automatic_subjective_grading(self):
        doc = json.loads((CONTENT_DIR/'assessments/starter_assessments.json').read_text(encoding='utf-8'))
        for assessment in doc['assessments']:
            if assessment['id'].startswith('analytics-'):
                self.assertEqual(assessment['passing_score'],80)
                self.assertTrue(assessment['knowledge_only'])
                self.assertTrue(all(q['type']=='multiple_choice' for q in assessment['questions']))

    def test_worked_sales_totals(self):
        import csv
        rows = list(csv.DictReader((CONTENT_DIR/'datasets/sales/starter_sales.csv').read_text(encoding='utf-8').splitlines()))
        self.assertEqual(sum(float(r['revenue']) for r in rows),997)
        self.assertEqual(sum(int(r['units']) for r in rows),14)

    def test_analytics_issuance_requires_current_review_and_freezes_requirements(self):
        from tests.test_certificates import CertificateTests
        from backend.services import _manifest_digest
        fixture = CertificateTests(); fixture.connection = self.connection
        p = learning_paths.get_definition(CONTENT_DIR,'data-analytics')
        ids = set(learning_paths.lesson_ids(p))
        for lesson_id in ids:
            self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) VALUES (?,'fixture')",(lesson_id,))
        for r in self.connection.execute('SELECT id,lesson_id FROM exercises').fetchall():
            if r[1] in ids: fixture.correct(r[0])
        for assessment_id in learning_paths.assessment_ids(p):
            self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES (?,'{}',80,1,'fixture','fixture','submitted','{\"bank_version\":2}')",(assessment_id,))
        manifest = json.dumps([{'path':'qa-report.md','bytes':100,'sha256':'a'*64}])
        self.connection.execute("INSERT INTO project_submissions(project_id,artifact_manifest_json,reflection,rubric_json,score,status,submitted_at) VALUES ('analytics-guided-sales',?,'fixture','[]',100,'submitted','fixture')",(manifest,))
        cursor = self.connection.execute("INSERT INTO capstone_submissions(capstone_id,artifact_manifest_json,reflection,status,submitted_at) VALUES ('analytics-independent-brief',?,'fixture','submitted','fixture')",(manifest,))
        submission_id = cursor.lastrowid
        self.connection.commit()
        self.assertFalse(learning_paths.status(self.connection,CONTENT_DIR,p['id'])['eligible'])
        self.connection.execute("INSERT INTO human_submission_reviews(target_type,target_id,submission_id,artifact_manifest_sha256,reviewer_name,reviewer_role,self_attested,decision,rubric_json,notes,reviewed_at) VALUES ('capstone','analytics-independent-brief',?,?,'QA Learner','self',1,'meets_rubric','[]','fixture','fixture')",(submission_id,_manifest_digest(manifest)))
        self.connection.commit()
        record = certificates.issue(self.connection,CONTENT_DIR,'path:data-analytics','QA Learner')
        self.assertEqual(record['certificate']['kind'],'path')
        self.assertEqual(record['certificate']['title'],'Data Analytics')
        self.assertFalse(learning_paths.status(self.connection,CONTENT_DIR,'data-science')['eligible'])
        self.assertFalse(learning_paths.status(self.connection,CONTENT_DIR,'ai-masterclass')['eligible'])
        self.assertFalse(certificates.eligibility(self.connection,CONTENT_DIR)['academy']['eligible'])
        from backend.certificate_document import render
        printed=render(record)
        self.assertIn('COURSE COMPLETION',printed)
        self.assertNotIn('Three-Path',printed)
        self.assertNotIn('AI Masterclass',printed)
        self.assertNotIn('Data Science',printed)
        self.assertIn(record['certificate']['verification_url'],printed)
        self.assertEqual(record['certificate']['evidence']['path_requirements'][0]['passing_score'],80)
        self.assertTrue(record['certificate']['evidence']['capstone_reviews'][0]['self_attested'])
        self.assertEqual(record,certificates.issue(self.connection,CONTENT_DIR,'path:data-analytics','QA Learner'))
        self.connection.execute("INSERT INTO capstone_submissions(capstone_id,artifact_manifest_json,reflection,status,submitted_at) VALUES ('analytics-independent-brief',?,'revision','submitted','later')",(manifest,))
        self.connection.commit()
        self.assertFalse(learning_paths.status(self.connection,CONTENT_DIR,p['id'])['eligible'])
        self.assertEqual(record,certificates.read(self.connection,record['certificate']['id']))

    def test_path_release_requires_released_canonical_lessons(self):
        folder=Path(self.temp.name)/'release-check'
        (folder/'paths').mkdir(parents=True)
        document=learning_paths.definition(CONTENT_DIR)
        next(p for p in document['paths'] if p['id']=='ai-masterclass')['status']='available'
        (folder/'paths/catalog.json').write_text(json.dumps(document),encoding='utf-8')
        self.connection.execute("UPDATE curriculum_levels SET status='planned' WHERE id='ai-masterclass'")
        with self.assertRaises(ValueError):learning_paths.validate(self.connection,folder)
        self.connection.rollback()
