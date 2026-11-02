"""AI learning stays written, bounded and evidence-bound on isolated databases."""
import json
from pathlib import Path
import tempfile
import unittest
from backend.app import initialise_database
from backend.config import CONTENT_DIR
from backend import services, learning_paths, lesson_videos, certificates, ai_content
from backend.transport import InProcessHandler
from backend.certificate_document import render


class AIMasterclassTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.database=self.root/'academy.db'
        self.connection=initialise_database(self.database)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def test_original_teaching_and_library_have_all_required_groups(self):
        lib=ai_content.validate(CONTENT_DIR)
        path=learning_paths.status(self.connection,CONTENT_DIR,'ai-masterclass')
        self.assertEqual(len(path['modules']),24)
        self.assertEqual(path['lessons_total'],56)
        self.assertEqual(len(lib['scenarios']),10)
        self.assertEqual(len(lib['guides']),7)
        self.assertTrue({'dan-martell','jeff-su','zubair','nate-herk','cole-medin'} <= {s['id'] for s in lib['research']})
        self.assertFalse(path['video_enabled'])

    def test_fresh_intro_needs_no_technical_lessons_and_requires_its_practice(self):
        lesson=services.get_lesson(self.connection,CONTENT_DIR,'ai-capabilities')
        if learning_paths.get_definition(CONTENT_DIR,'ai-masterclass')['status']=='planned':
            self.assertTrue(lesson['locked'])
            self.assertIn('not released',lesson['message'])
            return
        self.assertFalse(lesson['locked'])
        self.assertFalse(services.complete_lesson(self.connection,'ai-capabilities'))
        exercises=json.loads((CONTENT_DIR/'exercises/ai_masterclass.json').read_text(encoding='utf-8'))['exercises']
        for task in exercises:
            if task['lesson_id']=='ai-capabilities':
                answer=task['metadata'].get('correct_option') or task['metadata']['accepted_answers'][0]
                self.assertTrue(services.submit_exercise(self.connection,task['id'],answer)['correct'])
        self.assertTrue(services.complete_lesson(self.connection,'ai-capabilities'))
        self.assertTrue(services.get_lesson(self.connection,CONTENT_DIR,'ai-neural-cnn')['locked'])

    def test_checkpoint_exact_eighty_passes_without_subjective_keyword_grading(self):
        self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) VALUES ('ai-capabilities','fixture')")
        self.connection.commit()
        document=json.loads((CONTENT_DIR/'assessments/starter_assessments.json').read_text(encoding='utf-8'))
        a=next(a for a in document['assessments'] if a['id']=='ai-capabilities-checkpoint')
        answers={q['id']:q['correct_answers'][0] for q in a['questions']}
        q=a['questions'][0];answers[q['id']]=next(o['id'] for o in q['options'] if o['id'] not in q['correct_answers'])
        started=services.start_assessment_attempt(self.connection,a['id'])
        result=services.submit_assessment(self.connection,a['id'],answers,started['attempt_id'])
        self.assertEqual(result['score'],80)
        self.assertTrue(result['passed'])
        self.assertEqual(a['required_question_ids'],[])

    def test_shared_python_video_shows_in_science_but_not_ai(self):
        self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) SELECT id,'fixture' FROM lessons")
        self.connection.commit()
        self.assertTrue(lesson_videos.for_lesson(self.connection,CONTENT_DIR,'py-variables','data-science')['videos'])
        self.assertEqual(lesson_videos.for_lesson(self.connection,CONTENT_DIR,'py-variables','ai-masterclass')['videos'],[])
        if learning_paths.get_definition(CONTENT_DIR,'ai-masterclass')['status']=='available':
            self.assertEqual(lesson_videos.for_lesson(self.connection,CONTENT_DIR,'ai-capabilities','ai-masterclass')['videos'],[])
        else:
            with self.assertRaises(PermissionError):lesson_videos.for_lesson(self.connection,CONTENT_DIR,'ai-capabilities','ai-masterclass')

    def test_final_requires_all_three_calculations_even_above_eighty(self):
        self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) SELECT id,'fixture' FROM lessons")
        self.connection.commit()
        doc=json.loads((CONTENT_DIR/'assessments/starter_assessments.json').read_text(encoding='utf-8'))
        a=next(a for a in doc['assessments'] if a['id']=='ai-masterclass-final')
        answers={q['id']:q['correct_answers'][0] for q in a['questions'] if q['type']=='multiple_choice'}
        answers.update({'ai-dot-product':'print(0)','ai-precision-recall':'def solve(tp,fp,fn):\n    return [tp/(tp+fp),tp/(tp+fn)]','ai-token-cost':'def solve(input_tokens,output_tokens,input_rate,output_rate):\n    return round((input_tokens*input_rate+output_tokens*output_rate)/1000000,3)'})
        started=services.start_assessment_attempt(self.connection,a['id'])
        result=services.submit_assessment(self.connection,a['id'],answers,started['attempt_id'])
        self.assertGreaterEqual(result['score'],80)
        self.assertFalse(result['passed'])
        answers['ai-dot-product']='def solve(x,w):\n    total=0\n    for i in range(len(x)):\n        total=total+x[i]*w[i]\n    return total'
        started=services.start_assessment_attempt(self.connection,a['id'])
        self.assertTrue(services.submit_assessment(self.connection,a['id'],answers,started['attempt_id'])['passed'])

    def test_unicode_workshop_notes_fit_and_invalid_oversize_is_rejected(self):
        body=json.dumps({'format':'mbani-prompt-workshop-v1','fields':{'context':'é'*6000}},ensure_ascii=False)
        payload={'title':'Workshop fixture','body':body,'target_type':'general','tags':['ai-workshop','ai-masterclass']}
        handler=InProcessHandler(self.database,'/api/notes','POST',json.dumps(payload,ensure_ascii=False).encode())
        self.assertEqual(handler.status,200)
        note=json.loads(handler.wfile.getvalue())
        self.assertEqual(note['body'],body)
        self.assertIn('ai-workshop',note['tags'])
        for bad in ([],{'body':'x'*20001}):
            self.assertEqual(InProcessHandler(self.database,'/api/notes','POST',json.dumps(bad).encode()).status,400)

    def test_capstone_requires_service_product_and_recorded_review(self):
        from backend.content_loader import validate_capstones
        c=next(c for c in validate_capstones(CONTENT_DIR) if c['id']=='ai-masterclass-portfolio')
        names={i['name'] for i in c['evidence_requirements']}
        self.assertTrue({'service_proposal','product_package','prompt_profile','technical_record','assistant_design','decision_record'} <= names)
        self.assertIsNone(learning_paths.reviewed_capstone(self.connection,'ai-masterclass-portfolio'))
        self.assertFalse(learning_paths.status(self.connection,CONTENT_DIR,'ai-masterclass')['eligible'])
        self.assertIn('equal',c['human_review_rubric'][1]['reviewer_guidance'])

    def test_issued_ai_record_freezes_self_review_and_requirements(self):
        p=learning_paths.get_definition(CONTENT_DIR,'ai-masterclass')
        if p['status']!='available':self.skipTest('Positive issuance is exercised against the isolated released candidate.')
        from tests.test_certificates import CertificateTests
        fixture=CertificateTests();fixture.connection=self.connection
        ids=set(learning_paths.lesson_ids(p))
        for id in ids:self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) VALUES (?,'fixture')",(id,))
        for row in self.connection.execute('SELECT id,lesson_id FROM exercises').fetchall():
            if row[1] in ids:fixture.correct(row[0])
        for id in learning_paths.assessment_ids(p):
            self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES (?,'{}',80,1,'fixture','fixture','submitted','{\"bank_version\":2}')",(id,))
        manifest=json.dumps([{'path':name+'.md','bytes':300,'sha256':'a'*64} for name in ['service_proposal','product_package','prompt_profile','technical_record','assistant_design','decision_record']])
        self.connection.execute("INSERT INTO project_submissions(project_id,artifact_manifest_json,reflection,rubric_json,score,status,submitted_at) VALUES ('ai-portfolio-workshop',?,'fixture','[]',100,'submitted','fixture')",(manifest,))
        cursor=self.connection.execute("INSERT INTO capstone_submissions(capstone_id,artifact_manifest_json,reflection,status,submitted_at) VALUES ('ai-masterclass-portfolio',?,'fixture','submitted','fixture')",(manifest,))
        self.connection.execute("INSERT INTO human_submission_reviews(target_type,target_id,submission_id,artifact_manifest_sha256,reviewer_name,reviewer_role,self_attested,decision,rubric_json,notes,reviewed_at) VALUES ('capstone','ai-masterclass-portfolio',?,?,'QA Learner','self',1,'meets_rubric','[]','fixture','fixture')",(cursor.lastrowid,services._manifest_digest(manifest)))
        self.connection.commit()
        record=certificates.issue(self.connection,CONTENT_DIR,'path:ai-masterclass','QA Learner')
        frozen=record['certificate']['evidence']
        self.assertEqual(len(frozen['path_requirements'][0]['modules']),24)
        self.assertEqual(frozen['capstone_reviews'][0]['reviewer_name'],'QA Learner')
        self.assertTrue(frozen['capstone_reviews'][0]['self_attested'])
        self.assertEqual([x['project_id'] for x in frozen['projects']],['ai-portfolio-workshop'])
        self.assertIn('self-attested',render(record))
        self.assertIn('not independently certified',render(record))
        self.assertEqual(record,certificates.issue(self.connection,CONTENT_DIR,'path:ai-masterclass','QA Learner'))
