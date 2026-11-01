"""Start a persistent, isolated learner for the local human/agent walkthrough."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys

REPO = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='personal')
    parser.add_argument('--port', type=int, default=8001)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9-]{1,40}', args.name) or not 1024 <= args.port <= 65535:
        parser.error('Choose a simple review name and an unprivileged local port.')
    parent = (REPO/'.academy-sync').resolve()
    root = parent/('fresh-review-'+args.name)
    if root.is_symlink() or root.resolve().parent != parent:
        raise ValueError('Review folder must stay inside the ignored Academy sync directory.')
    marker = root/'ISOLATED_REVIEW.json'
    if root.exists():
        if not marker.is_file() or json.loads(marker.read_text(encoding='utf-8')).get('kind') != 'isolated-mbani-learner':
            raise ValueError('Existing folder is not a recognised isolated learner. Choose another --name.')
    else:
        root.mkdir(parents=True)
        for name in ['content','frontend']:
            shutil.copytree(REPO/name, root/name, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        index = root/'frontend/index.html'
        html = index.read_text(encoding='utf-8')
        banner = '<div role="note" style="padding:12px 24px;background:var(--soft);color:var(--ink);border-bottom:1px solid var(--border)">Isolated review learner · no real progress or cloud sync</div>'
        html = html.replace('<div class="workspace">','<div class="workspace">'+banner,1)
        index.write_text(html,encoding='utf-8')
        marker.write_text(json.dumps({'kind':'isolated-mbani-learner','name':args.name}),encoding='utf-8')
    os.environ['ACADEMY_PROJECT_ROOT'] = str(root)
    sys.path.insert(0,str(REPO))
    from backend.app import create_server
    server = create_server(args.port)
    original = server.RequestHandlerClass.end_headers
    def headers(handler):
        handler.send_header('X-MBANI-Preview','synthetic')
        original(handler)
    server.RequestHandlerClass.end_headers = headers
    print(f'Isolated learner: http://127.0.0.1:{args.port}/#courses',flush=True)
    print('Real learner data is untouched; this folder has no cloud device credential.',flush=True)
    print('Stop with Ctrl+C. Run the same command again to recover this learner.',flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
