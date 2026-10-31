"""Video support respects lesson access and never grants completion evidence."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from backend.app import initialise_database
from backend.cloud_snapshot import capture, curriculum_digest, restore
from backend.config import CONTENT_DIR
from backend import lesson_videos
from backend.transport import InProcessHandler


class LessonVideoTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.database=self.root/'academy.db'
        self.connection=initialise_database(self.database)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def test_catalog_covers_all_lessons_with_focused_safe_references(self):
        ids={row[0] for row in self.connection.execute('SELECT id FROM lessons')}
        catalog=lesson_videos.validate_catalog(CONTENT_DIR,ids)
        from backend.learning_paths import video_lessons
        self.assertEqual(set(catalog['lessons']),video_lessons(CONTENT_DIR))
        self.assertGreaterEqual(sum(v['creator']=='Bro Code' for v in catalog['resources'].values()),5)
        for mutate in ('missing','unknown_video','timing'):
            bad=copy.deepcopy(catalog)
            if mutate=='missing': del bad['lessons']['py-variables']
            elif mutate=='unknown_video': bad['lessons']['py-variables'][0]['resource']='missing'
            else: bad['lessons']['py-variables'][0]['end_seconds']=1
            path=self.root/'content/videos';path.mkdir(parents=True,exist_ok=True)
            (path/'catalog.json').write_text(json.dumps(bad),encoding='utf-8')
            with self.assertRaises(ValueError): lesson_videos.validate_catalog(path.parent,ids)

    def test_viewing_metadata_is_read_only_and_prerequisites_apply(self):
        before=self.connection.execute('SELECT COUNT(*) FROM lesson_progress').fetchone()[0]
        item=lesson_videos.for_lesson(self.connection,CONTENT_DIR,'fnd-files-and-directories')
        self.assertTrue(item['videos'][0]['watch_url'].startswith('https://www.youtube.com/watch?v='))
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM lesson_progress').fetchone()[0],before)
        with self.assertRaises(PermissionError): lesson_videos.for_lesson(self.connection,CONTENT_DIR,'py-variables')
        with self.assertRaises(LookupError): lesson_videos.for_lesson(self.connection,CONTENT_DIR,'missing')

    def test_video_notes_are_idempotent_without_completion_or_mastery(self):
        reference=lesson_videos.for_lesson(self.connection,CONTENT_DIR,'fnd-files-and-directories')['videos'][0]
        payload={'reference_id':reference['id'],'position_seconds':30,'watched':True}
        first=lesson_videos.save_progress(self.connection,CONTENT_DIR,'fnd-files-and-directories',payload)
        self.assertEqual(first,lesson_videos.save_progress(self.connection,CONTENT_DIR,'fnd-files-and-directories',payload))
        self.assertTrue(lesson_videos.for_lesson(self.connection,CONTENT_DIR,'fnd-files-and-directories')['videos'][0]['progress']['watched'])
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM lesson_progress').fetchone()[0],0)
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM skill_mastery').fetchone()[0],0)
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM exercise_attempts').fetchone()[0],0)
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM certificates').fetchone()[0],0)

    def test_progress_payload_and_segment_bounds_are_enforced(self):
        self.connection.execute("INSERT INTO lesson_progress(lesson_id,completed_at) VALUES ('py-install-and-run','fixture')")
        self.connection.commit()
        reference=lesson_videos.for_lesson(self.connection,CONTENT_DIR,'py-variables')['videos'][0]
        valid={'reference_id':reference['id'],'position_seconds':reference['start_seconds'],'watched':False}
        for payload in ([],{}, {**valid,'position_seconds':True},{**valid,'position_seconds':0},{**valid,'position_seconds':reference['end_seconds']+1},{**valid,'watched':1},{**valid,'reference_id':'missing'}):
            with self.assertRaises(ValueError): lesson_videos.save_progress(self.connection,CONTENT_DIR,'py-variables',payload)
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM video_progress').fetchone()[0],0)

    def test_video_notes_survive_snapshot_restore(self):
        reference=lesson_videos.for_lesson(self.connection,CONTENT_DIR,'fnd-files-and-directories')['videos'][0]
        payload={'reference_id':reference['id'],'position_seconds':77,'watched':True}
        first=lesson_videos.save_progress(self.connection,CONTENT_DIR,'fnd-files-and-directories',payload)
        digest=curriculum_digest(CONTENT_DIR)
        snapshot=capture(self.database,self.root/'workspace',digest)
        other=self.root/'other.db'
        connection=initialise_database(other);connection.close()
        restore(snapshot,other,self.root/'other-workspace',digest)
        connection=initialise_database(other)
        try:self.assertEqual(lesson_videos.for_lesson(connection,CONTENT_DIR,'fnd-files-and-directories')['videos'][0]['progress'],first)
        finally:connection.close()

    def test_http_routes_gate_access_and_validate_writes(self):
        for path,expected in (('/api/lessons/fnd-files-and-directories/videos',200),('/api/lessons/py-variables/videos',403),('/api/lessons/missing/videos',404),('/api/lessons/fnd-files-and-directories/extra/videos',404)):
            self.assertEqual(InProcessHandler(self.database,path).status,expected)
        route='/api/lessons/fnd-files-and-directories/videos/progress'
        self.assertEqual(InProcessHandler(self.database,route,'POST',b'{}').status,400)
        reference=lesson_videos.for_lesson(self.connection,CONTENT_DIR,'fnd-files-and-directories')['videos'][0]
        payload=json.dumps({'reference_id':reference['id'],'position_seconds':15,'watched':True}).encode()
        handler=InProcessHandler(self.database,route,'POST',payload)
        self.assertEqual(handler.status,200)
        self.assertEqual(json.loads(handler.wfile.getvalue())['position_seconds'],15)
