"""Guided reading never substitutes for practice, completion or review evidence."""
from datetime import datetime
import json
from pathlib import Path
import re
import tempfile
import unittest

from backend.app import initialise_database
from backend import lesson_sections, services
from backend.cloud_snapshot import capture, curriculum_digest, learner_rows, restore
from backend.config import CONTENT_DIR
from backend.database import connect
from backend.transport import InProcessHandler


class LessonSectionTests(unittest.TestCase):
    def test_order_and_nested_content_are_preserved(self):
        source = '# Lesson title\n\nIntro line.\n\n## Why it matters\nA reason.\n\n### Detail\nKeep this nested heading.\n## References\nhttps://example.org/source\n'
        sections = lesson_sections.split_sections(source)
        self.assertEqual([s['id'] for s in sections], ['overview','content-why-it-matters','content-references','practice','review'])
        self.assertEqual(sections[0]['body'], 'Intro line.')
        self.assertEqual(sections[1]['title'], 'Why it matters')
        self.assertIn('### Detail\nKeep this nested heading.', sections[1]['body'])
        self.assertEqual(sections[2]['body'], 'https://example.org/source')
        self.assertEqual(sections[-2]['kind'], 'practice')
        self.assertEqual(sections[-1]['kind'], 'review')

    def test_fences_hide_heading_like_code_and_respect_matching_delimiters(self):
        source = '# Title\n````python\n## This is code\n```\n## Still code\n````\n## Actual\n~~~text\n## Also code\n```\n## Still tilde code\n~~~\n## End\nDone.'
        sections = lesson_sections.split_sections(source)
        self.assertEqual([s['id'] for s in sections], ['overview','content-actual','content-end','practice','review'])
        self.assertIn('## This is code\n```\n## Still code', sections[0]['body'])
        self.assertIn('## Also code\n```\n## Still tilde code', sections[1]['body'])
        unclosed = lesson_sections.split_sections('```text\n## Not a section')
        self.assertEqual(len(unclosed),3)
        self.assertIn('## Not a section',unclosed[0]['body'])

    def test_duplicate_unicode_and_suffix_collisions_have_stable_unique_ids(self):
        source = '# T\n## Repeat\nA\n## Repeat\nB\n## Repeat-2\nC\n## Caf\u00e9\nD\n## \u6570\u636e\nE\n## \u4eba\u5de5\nF'
        first = lesson_sections.split_sections(source)
        self.assertEqual(first,lesson_sections.split_sections(source))
        ids = [s['id'] for s in first]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(ids[1:7], ['content-repeat','content-repeat-2','content-repeat-2-2','content-cafe','content-section','content-section-2'])

    def test_only_a_leading_h1_is_removed_from_overview(self):
        source = 'First paragraph.\n# Keep this heading\nText.'
        self.assertEqual(lesson_sections.split_sections(source)[0]['body'],source)
        fenced = '# T\n```python\n# Keep this code\n```'
        self.assertEqual(lesson_sections.split_sections(fenced)[0]['body'],'```python\n# Keep this code\n```')
        self.assertEqual([s['id'] for s in lesson_sections.split_sections('')],['overview','practice','review'])

    def test_authored_lessons_retain_every_nonblank_source_line(self):
        for path in (CONTENT_DIR/'lessons').rglob('*.md'):
            with self.subTest(lesson=path.name):
                source = path.read_text(encoding='utf-8').replace('\r\n','\n').replace('\r','\n')
                lines = source.split('\n')
                first = next((i for i,line in enumerate(lines) if line.strip()),None)
                if first is not None and re.match(r'^#[ \t]+\S',lines[first]):
                    del lines[first]
                expected = [line for line in lines if line.strip()]
                rebuilt = []
                for section in lesson_sections.split_sections(source):
                    if section['kind']=='content':
                        rebuilt.append('## '+section['title'])
                    rebuilt.extend(line for line in section['body'].split('\n') if line.strip())
                self.assertEqual(expected,rebuilt)


class ReadingPositionTests(unittest.TestCase):
    lesson_id = 'fnd-files-and-directories'

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root/'academy.db'
        self.connection = initialise_database(self.database)
        self.url = '/api/lessons/'+self.lesson_id+'/reading-position'
        lesson = self.connection.execute('SELECT body_path FROM lessons WHERE id=?',(self.lesson_id,)).fetchone()
        self.body = (CONTENT_DIR/lesson['body_path']).read_text(encoding='utf-8')
        self.section_id = next(s['id'] for s in lesson_sections.split_sections(self.body) if s['kind']=='content')
        self.content_hash = curriculum_digest(CONTENT_DIR)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def snapshot(self):
        return capture(self.database,self.root/'workspace',self.content_hash)

    def request(self, method='GET', payload=None, url=None):
        data = json.dumps(payload).encode() if payload is not None else b''
        handler = InProcessHandler(self.database,url or self.url,method,data)
        return handler.status,json.loads(handler.wfile.getvalue())

    def test_default_get_and_repeated_overview_save_do_not_mutate_any_learner_rows(self):
        before = self.snapshot()
        expected = {'lesson_id':self.lesson_id,'section_id':'overview','updated_at':None}
        self.assertEqual(self.request(),(200,expected))
        self.assertEqual(self.request('POST',{'section_id':'overview'}),(200,expected))
        self.assertEqual(before['digest'],self.snapshot()['digest'])
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM lesson_progress').fetchone()[0],0)

    def test_lesson_response_retains_source_body_and_adds_sections(self):
        status,lesson = self.request(url='/api/lessons/'+self.lesson_id)
        self.assertEqual(status,200)
        self.assertEqual(lesson['body'],self.body)
        self.assertEqual(lesson['sections'],lesson_sections.split_sections(self.body))
        listed = next(row for row in services.list_lessons(self.connection) if row['id']==self.lesson_id)
        self.assertTrue(listed['last_opened_at'])
        self.assertFalse(listed['completed'])

    def test_save_is_idempotent_and_changes_only_namespaced_setting(self):
        before = learner_rows(self.connection)
        status,first = self.request('POST',{'section_id':self.section_id})
        self.assertEqual(status,200)
        self.assertEqual(first['section_id'],self.section_id)
        datetime.fromisoformat(first['updated_at'])
        once = self.snapshot()
        self.assertEqual(self.request('POST',{'section_id':self.section_id}),(200,first))
        self.assertEqual(self.request(),(200,first))
        self.assertEqual(once['digest'],self.snapshot()['digest'])
        after = learner_rows(self.connection)
        before.pop('settings');after.pop('settings')
        self.assertEqual(before,after)
        rows = self.connection.execute('SELECT key FROM settings').fetchall()
        self.assertEqual([row[0] for row in rows],['reading-position:'+self.lesson_id])
        self.assertEqual(set(services.appearance_settings(self.connection)),{'theme','reading_size','motion','learning_path','profile_name'})

    def test_invalid_requests_unknown_routes_and_locked_lessons(self):
        before = self.snapshot()
        for payload in ([],{},None,{'section_id':'unknown'},{'section_id':42},{'section_id':self.section_id,'completed':True}):
            self.assertEqual(self.request('POST',payload)[0],400)
        for method,payload in [('GET',None),('POST',{'section_id':'overview'})]:
            self.assertEqual(self.request(method,payload,'/api/lessons/missing/reading-position')[0],404)
            self.assertEqual(self.request(method,payload,'/api/lessons/x/missing/reading-position')[0],404)
        self.assertEqual(before['digest'],self.snapshot()['digest'])
        locked = next(row for row in self.connection.execute('SELECT id,prerequisites_json FROM lessons') if json.loads(row['prerequisites_json']))[0]
        for method,payload in [('GET',None),('POST',{'section_id':'overview'})]:
            self.assertEqual(self.request(method,payload,'/api/lessons/'+locked+'/reading-position')[0],403)
        self.assertEqual(before['digest'],self.snapshot()['digest'])
        self.connection.execute("UPDATE curriculum_levels SET status='planned' WHERE id=(SELECT level_id FROM lessons WHERE id=?)",(self.lesson_id,));self.connection.commit()
        self.assertEqual(self.request()[0],403)
        self.assertEqual(self.request('POST',{'section_id':'overview'})[0],403)

    def test_stale_or_malformed_saved_positions_fall_back_without_repair_write(self):
        for raw in ('not json','[]','42','true',json.dumps({'section_id':['bad']}),json.dumps({'section_id':'content-retired','updated_at':'old'})):
            with self.subTest(value=raw):
                self.connection.execute('INSERT INTO settings(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',('reading-position:'+self.lesson_id,raw));self.connection.commit()
                before = self.snapshot()
                self.assertEqual(self.request(),(200,{'lesson_id':self.lesson_id,'section_id':'overview','updated_at':None}))
                self.assertEqual(before['digest'],self.snapshot()['digest'])

    def test_reading_review_keeps_completion_timestamp_and_evidence_unchanged(self):
        self.connection.execute('INSERT INTO lesson_progress(lesson_id,completed_at,last_opened_at) VALUES (?,?,?)',(self.lesson_id,'original-completion','original-open'));self.connection.commit()
        before = learner_rows(self.connection)
        self.assertEqual(self.request('POST',{'section_id':'review'})[0],200)
        after = learner_rows(self.connection)
        before.pop('settings');after.pop('settings')
        self.assertEqual(before,after)
        self.assertEqual(self.connection.execute('SELECT completed_at,last_opened_at FROM lesson_progress').fetchone()[:],('original-completion','original-open'))

    def test_shared_lesson_uses_one_cursor_and_snapshot_round_trip_retains_it(self):
        status,saved = self.request('POST',{'section_id':self.section_id},self.url+'?path=data-science')
        self.assertEqual(status,200)
        self.assertEqual(self.request(url=self.url+'?path=data-analytics'),(200,saved))
        state = self.snapshot()
        restored = self.root/'second-copy.db'
        restore(state,restored,self.root/'second-workspace',self.content_hash)
        connection = connect(restored)
        try:
            self.assertEqual(lesson_sections.reading_position(connection,CONTENT_DIR,self.lesson_id),saved)
        finally:
            connection.close()
