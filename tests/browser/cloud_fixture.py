"""Disposable cloud-frontdoor browser fixture. No real accounts or learner records.

The synthetic cookie edge deliberately mocks Cloudflare Access; production entry.py
is exercised below it. This script is excluded from the Worker resource bundle.
"""
import asyncio
import base64
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import types

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO))

def main():
    with tempfile.TemporaryDirectory(prefix='mbani-cloud-fixture-') as folder:
        root=Path(folder)
        for name in ('content','frontend'):shutil.copytree(REPO/name,root/name)
        os.environ['ACADEMY_PROJECT_ROOT']=str(root)
        from backend.app import initialise_database
        from backend.config import DATABASE_PATH
        from backend.transport import InProcessHandler
        from tests.test_accounts_preview import load_worker,bundled_files,FakeRequest,FakeResponse
        c=initialise_database()
        try:
            c.execute("INSERT INTO settings VALUES ('profile_name','Synthetic cloud learner')")
            c.execute("INSERT INTO notes(target_type,target_id,title,body,created_at,updated_at) VALUES ('general','fixture','Private fixture','PRIVATE SYNTHETIC NOTE','2026-11-01','2026-11-01')")
            c.commit()
        finally:c.close()
        module=load_worker(bundled_files())
        class Stub:
            async def handle(self,path,method,body):
                if path=='/api/runtime':return json.dumps({'status':200,'json':{'mode':'cloud','state':'cloud','configured':True,'message':'Synthetic cloud fixture; no real account.'}})
                handler=InProcessHandler(DATABASE_PATH,path,method,body.encode())
                return json.dumps({'status':handler.status,'headers':handler.response_headers,'data':base64.b64encode(handler.wfile.getvalue()).decode()})
        class Namespace:
            def getByName(self,name):return Stub()
        worker=module.Default();worker.env=types.SimpleNamespace(ACADEMY=Namespace(),OWNER_EMAIL='muhammadokouya@gmail.com',SYNC_TOKEN_SHA256='fixture-device-disabled')
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,result,cookie=None):
                self.send_response(result.status)
                self.send_header('X-MBANI-Preview','synthetic')
                for k,v in result.headers.items():self.send_header(k,str(v))
                if cookie:self.send_header('Set-Cookie',cookie)
                body=result.body.encode() if isinstance(result.body,str) else result.body
                self.send_header('Content-Length',str(len(body)));self.end_headers()
                if self.command!='HEAD':self.wfile.write(body)
            def run_request(self):
                path=self.path.split('?')[0]
                if path=='/__fixture/owner':return self.send(FakeResponse('',303,{'Location':'/#account'}),'fixture-owner=yes; Path=/; HttpOnly; SameSite=Lax')
                if path=='/cdn-cgi/access/logout':return self.send(FakeResponse('',303,{'Location':'/#account'}),'fixture-owner=; Max-Age=0; Path=/')
                cookie=SimpleCookie(self.headers.get('Cookie',''));owner=cookie.get('fixture-owner') and cookie['fixture-owner'].value=='yes'
                headers={k:v for k,v in self.headers.items() if not k.lower().startswith('cf-access-')}
                if owner:headers['Cf-Access-Authenticated-User-Email']=worker.env.OWNER_EMAIL
                if headers.get('Origin')=='http://127.0.0.1:8002':headers['Origin']='https://'+module.cloud_preview.CLOUD_HOST
                if path=='/api/owner/login' and not owner:return self.send(FakeResponse('<h1>Synthetic owner sign-in</h1><p>Browser fixture only. This does not authenticate a real Cloudflare account.</p><a href="/__fixture/owner">Use synthetic owner</a>',200,{'Content-Type':'text/html'}))
                size=int(self.headers.get('Content-Length','0'));body=self.rfile.read(size).decode() if size else ''
                result=asyncio.run(worker.fetch(FakeRequest(self.path,self.command,headers,body)))
                if path=='/api/owner/logout' and result.status==200:result.body=json.dumps({'logout_url':'http://127.0.0.1:8002/cdn-cgi/access/logout'})
                self.send(result)
            do_GET=run_request;do_HEAD=run_request;do_POST=run_request;do_DELETE=run_request
        server=ThreadingHTTPServer(('127.0.0.1',8002),Handler)
        print('Synthetic cloud preview: http://127.0.0.1:8002/ (mock Access; temporary learner database)',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
        finally:server.server_close()
if __name__=='__main__':main()
