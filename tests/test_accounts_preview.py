"""Public samples and owner accounts never expose private learner state."""
import asyncio
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
from backend import cloud_preview, services
from backend.app import initialise_database
from backend.config import CONTENT_DIR
from backend.cloud_snapshot import capture, curriculum_digest, learner_rows
from backend.transport import InProcessHandler

ROOT=Path(__file__).resolve().parents[1]

def bundled_files():
    return {p.relative_to(ROOT).as_posix():p.read_text(encoding='utf-8') for folder in ('frontend','content') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}

class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.files=bundled_files()
    def test_public_catalog_is_a_deliberately_reduced_projection(self):
        result=cloud_preview.catalog(self.files)
        self.assertEqual(len(result['courses']),3)
        self.assertFalse(result['signup_enabled'])
        for p in result['courses']:
            self.assertEqual(len(p['preview_ids']),2)
            self.assertNotIn('progress_percent',p)
            self.assertNotIn('lessons_completed',p)
            for m in p['modules']:
                self.assertNotIn('assessment_id',m)
                for l in m['lessons']:self.assertEqual(set(l),{'id','title','preview'})
    def test_samples_are_bounded_and_never_include_full_body_or_activities(self):
        policy,_,lessons=cloud_preview.configuration(self.files)
        for course,ids in policy['courses'].items():
            for identifier in ids:
                sample=cloud_preview.lesson(self.files,identifier,course)
                self.assertFalse(sample['completion_enabled'])
                self.assertLessEqual(len(sample['sections']),2)
                self.assertTrue(all(s['kind'] not in {'practice','review'} for s in sample['sections']))
                self.assertNotIn('body',sample)
                self.assertLess(sum(len(s['body']) for s in sample['sections']),12000)
                full=self.files['content/'+lessons[identifier]['body_path']]
                self.assertTrue(any(line not in '\n'.join(s['body'] for s in sample['sections']) for line in full.splitlines() if line.strip()))
        self.assertIsNone(cloud_preview.lesson(self.files,'ai-services'))
        self.assertIsNone(cloud_preview.lesson(self.files,'ai-capabilities','data-science'))
    def test_unknown_ids_and_unselected_private_content_fail_closed(self):
        for path,status in [('/preview/lessons/ai-services',403),('/preview/answers',404),('/content/curriculum/curriculum.json',404),('/../backend/app.py',404),('/workspace/x',404),('/database/academy.db',404),('/assets/../../backend/app.py',404)]:
            self.assertEqual(cloud_preview.public_response(self.files,path)['status'],status,path)
        for path in ['/api/notes','/api/settings','/api/workspace','/verify/some-capability']:
            self.assertIsNone(cloud_preview.public_response(self.files,path))
    def test_public_read_only_routes_and_cloud_marker(self):
        self.assertEqual(cloud_preview.public_response(self.files,'/preview/catalog','POST')['status'],405)
        self.assertEqual(cloud_preview.public_response(self.files,'/preview/catalog','HEAD')['body'],b'')
        page=cloud_preview.public_response(self.files,'/')
        self.assertIn(b'data-runtime="cloud"',page['body'])
        self.assertEqual(page['headers']['Cache-Control'],'no-store')
    def test_invalid_preview_policy_is_not_a_partial_or_open_release(self):
        for change in [{'section_limit':999},{'courses':{'data-science':['ai-services']}},{'version':2}]:
            files=self.files.copy();policy=json.loads(files['content/preview/catalog.json']);policy.update(change);files['content/preview/catalog.json']=json.dumps(policy)
            self.assertEqual(cloud_preview.public_response(files,'/preview/catalog')['status'],503)
    def test_exact_owner_identity_only(self):
        self.assertFalse(cloud_preview.owner_identity({},'owner@example.org'))
        self.assertFalse(cloud_preview.owner_identity({'Cf-Access-Authenticated-User-Email':'other@example.org'},'owner@example.org'))
        self.assertTrue(cloud_preview.owner_identity({'Cf-Access-Authenticated-User-Email':'OWNER@example.org'},'owner@example.org'))

class LocalProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.db=self.root/'academy.db';c=initialise_database(self.db);c.close()
    def tearDown(self):self.temp.cleanup()
    def request(self,path,method='GET',body=None):
        r=InProcessHandler(self.db,path,method,json.dumps(body,ensure_ascii=False).encode() if body is not None else b'');return r.status,json.loads(r.wfile.getvalue())
    def snapshot(self):return capture(self.db,self.root/'workspace',curriculum_digest(CONTENT_DIR))
    def test_local_profile_is_full_access_without_auth_or_data_writes(self):
        before=self.snapshot()['digest'];status,profile=self.request('/api/account')
        self.assertEqual(status,200);self.assertEqual(profile['role'],'owner');self.assertEqual(profile['mode'],'local');self.assertEqual(profile['access'],'full');self.assertFalse(profile['authenticated'])
        self.request('/api/settings');self.assertEqual(self.snapshot()['digest'],before)
    def test_display_name_uses_existing_synced_settings_and_preserves_other_data(self):
        before=self.snapshot();c=__import__('sqlite3').connect(self.db);rows_before=learner_rows(c);c.close();status,prefs=self.request('/api/settings','POST',{'profile_name':'  Merveille \u00c9tude  '})
        self.assertEqual(status,200);self.assertEqual(prefs['profile_name'],'Merveille \u00c9tude')
        after=self.snapshot();self.assertNotEqual(before['digest'],after['digest']);self.assertEqual(before['files'],after['files'])
        c=__import__('sqlite3').connect(self.db);rows_after=learner_rows(c);c.close()
        for table,rows in rows_before.items():
            if table!='settings':self.assertEqual(rows,rows_after[table],table)
    def test_invalid_names_and_unknown_profile_fields_do_not_write(self):
        before=self.snapshot()['digest']
        for value in ['', '  ','a'*121,'bad\nname','bad\x7fname',None,{},[]]:self.assertEqual(self.request('/api/settings','POST',{'profile_name':value})[0],400)
        self.assertEqual(self.request('/api/settings','POST',{'email':'attacker@example.org'})[0],400)
        self.assertEqual(self.snapshot()['digest'],before)

class FakeResponse:
    def __init__(self,body='',status=200,headers=None):self.body=body;self.status=status;self.headers=headers or {}
    def json(self):return json.loads(self.body)
class HeaderMap(dict):
    def get(self,key,default=None):return next((v for k,v in self.items() if k.lower()==key.lower()),default)
class FakeRequest:
    def __init__(self,path,method='GET',headers=None,body='',hostname=None):self.url='https://'+(hostname or cloud_preview.CLOUD_HOST)+path;self.method=method;self.headers=HeaderMap(headers or {});self.body=body
    async def text(self):return self.body

def load_worker(files):
    workers=types.ModuleType('workers');workers.Response=FakeResponse;workers.DurableObject=type('DO',(),{});workers.WorkerEntrypoint=type('Entrypoint',(),{})
    resources=types.ModuleType('resources');resources.FILES=files
    spec=importlib.util.spec_from_file_location('academy_test_worker',ROOT/'cloudflare/entry.py');module=importlib.util.module_from_spec(spec)
    with patch.dict('sys.modules',{'workers':workers,'resources':resources}),patch.dict(os.environ),patch.object(services,'run_python',services.run_python):spec.loader.exec_module(module)
    return module

class WorkerBoundaryTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):cls.module=load_worker(bundled_files())
    def setUp(self):
        self.calls=[];outer=self
        class Stub:
            async def handle(self,path,method,body):outer.calls.append((path,method,body));return json.dumps({'status':200,'json':{'stub':True}})
        class Namespace:
            def getByName(self,name):outer.assertEqual(name,'owner@example.org');return Stub()
        self.worker=self.module.Default();self.worker.env=types.SimpleNamespace(ACADEMY=Namespace(),OWNER_EMAIL='owner@example.org',SYNC_TOKEN_SHA256=hashlib.sha256(b'test-device').hexdigest())
        self.owner={'Cf-Access-Authenticated-User-Email':'owner@example.org'}
    async def req(self,path,method='GET',headers=None,body='',hostname=None):return await self.worker.fetch(FakeRequest(path,method,headers,body,hostname))
    async def test_public_frontdoor_uses_no_learner_object(self):
        for path in ['/','/account.js','/preview/catalog','/preview/lessons/ai-capabilities']:
            r=await self.req(path);self.assertEqual(r.status,200,path)
        self.assertEqual(self.calls,[])
    async def test_guest_and_other_identity_cannot_access_any_private_api(self):
        for path in ['/api/account','/api/notes','/api/paths','/api/backup','/api/lessons/ai-services','/api/workspace/file?path=projects/x/file.csv']:
            for headers in [{},{'Cf-Access-Authenticated-User-Email':'other@example.org'}]:self.assertEqual((await self.req(path,headers=headers)).status,401,path)
        self.assertEqual(self.calls,[])
    async def test_owner_profile_and_login_do_not_touch_learner_records(self):
        r=await self.req('/api/account',headers=self.owner);self.assertEqual(r.status,200);self.assertEqual(r.json()['mode'],'cloud');self.assertTrue(r.json()['authenticated']);self.assertEqual(self.calls,[])
        r=await self.req('/api/owner/login',headers=self.owner);self.assertEqual(r.status,303);self.assertEqual(r.headers['Location'],'/#account')
    async def test_owner_data_delegation_keeps_origin_protection(self):
        r=await self.req('/api/notes',headers=self.owner);self.assertEqual(r.status,200);self.assertEqual(self.calls[-1][0],'/api/notes')
        self.assertEqual((await self.req('/api/settings','POST',{**self.owner,'Origin':'https://evil.example'},'{}')).status,403)
        self.assertEqual(len(self.calls),1)
    async def test_logout_is_explicit_same_origin_post(self):
        self.assertEqual((await self.req('/api/owner/logout',headers=self.owner)).status,405)
        r=await self.req('/api/owner/logout','POST',self.owner);self.assertEqual(r.status,200);self.assertTrue(r.json()['logout_url'].endswith('/cdn-cgi/access/logout'));self.assertEqual(self.calls,[])
    async def test_device_bearer_only_unlocks_bounded_sync_endpoints(self):
        auth={'Authorization':'Bearer test-device'}
        self.assertEqual((await self.req('/api/account',headers=auth)).status,401)
        self.assertEqual((await self.req('/api/sync/notes',headers=auth)).status,404)
        self.assertEqual((await self.req('/api/sync/snapshot')).status,401)
        self.assertEqual((await self.req('/api/sync/health',headers=auth)).status,200)
        self.assertEqual(self.calls,[('/api/sync/health','GET','')])
    async def test_alternate_worker_host_cannot_bypass_access_edge(self):
        for path in ['/','/api/notes']:
            self.assertEqual((await self.req(path,headers=self.owner,hostname='unprotected-preview.workers.dev')).status,403)
        self.assertEqual(self.calls,[])

if __name__=='__main__':unittest.main()
