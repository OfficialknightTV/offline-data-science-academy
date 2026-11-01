"""Stateless public cloud preview. Never reads a learner database/workspace."""
import json
import mimetypes
import re

from backend.lesson_sections import split_sections

CLOUD_HOST = 'offline-data-science-academy.muhammadokouya.workers.dev'
COURSES = ('data-science','data-analytics','ai-masterclass')


def source_json(files, name):
    return json.loads(files['content/'+name])


def configuration(files):
    policy = source_json(files,'preview/catalog.json')
    lessons = {x['id']:x for x in source_json(files,'curriculum/curriculum.json')['lessons']}
    paths = {p['id']:p for p in source_json(files,'paths/catalog.json')['paths']}
    if policy.get('version') != 1 or policy.get('section_limit') not in {1,2} or set(policy.get('courses',{})) != set(COURSES):
        raise ValueError('Invalid public preview policy.')
    for course, ids in policy['courses'].items():
        members = {identifier for m in paths[course]['modules'] for identifier in m['lesson_ids']}
        if not isinstance(ids,list) or not 1 <= len(ids) <= 2 or len(ids)!=len(set(ids)) or not set(ids) <= members or not set(ids)<=lessons.keys():
            raise ValueError('Invalid public sample selection.')
    return policy,paths,lessons


def catalog(files):
    policy,paths,lessons=configuration(files)
    result=[]
    for identifier in COURSES:
        path=paths[identifier];free=set(policy['courses'][identifier])
        ids=list(dict.fromkeys(x for m in path['modules'] for x in m['lesson_ids']))
        result.append({'id':identifier,'title':path['title'],'summary':path['summary'],'modules_total':len(path['modules']),'lessons_total':len(ids),'preview_ids':policy['courses'][identifier],
            'modules':[{'id':m['id'],'title':m['title'],'summary':m.get('summary',''),'lessons':[{'id':x,'title':lessons[x]['title'],'preview':x in free} for x in m['lesson_ids']]} for m in path['modules']]})
    return {'mode':'guest','release':policy['release'],'section_limit':policy['section_limit'],'courses':result,'practice':policy['practice'],'signup_enabled':False}


def lesson(files, identifier, course=None):
    policy,paths,lessons=configuration(files)
    eligible=[p for p in COURSES if identifier in policy['courses'][p]]
    if not eligible or (course is not None and course not in eligible):
        return None
    source=lessons[identifier];body=files['content/'+source['body_path']]
    content=[s for s in split_sections(body) if s['kind'] not in {'practice','review'}]
    selected=content[:policy['section_limit']]
    if sum(len(s['body']) for s in selected)>12000:
        raise ValueError('Public sample exceeds its bounded reading size.')
    return {'id':identifier,'title':source['title'],'summary':source.get('summary',''),'course_id':course or eligible[0],'preview':True,'sections':selected,'preview_sections':len(selected),'full_sections':len(content),'completion_enabled':False}


def owner_identity(headers, owner_email):
    # Only used for /api paths protected by the matching Cloudflare Access app.
    value=headers.get('Cf-Access-Authenticated-User-Email') or headers.get('cf-access-authenticated-user-email') or ''
    return bool(owner_email) and value.strip().lower()==str(owner_email).strip().lower()


def json_response(value, status=200):
    return {'status':status,'headers':{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'},'body':json.dumps(value).encode('utf-8')}


def public_response(files, path, method='GET'):
    """Return an explicit public result or None for protected /api and /verify."""
    if path.startswith('/api/') or path=='/api' or path.startswith('/verify/'):
        return None
    if method not in {'GET','HEAD'}:
        return json_response({'error':'Method not allowed.'},405)
    try:
        if path=='/preview/catalog':
            result=json_response(catalog(files))
        elif path.startswith('/preview/lessons/'):
            identifier=path[len('/preview/lessons/'):]
            sample=lesson(files,identifier) if re.fullmatch(r'[a-z0-9-]{1,90}',identifier) else None
            result=json_response(sample) if sample else json_response({'error':'This lesson is outside the public preview. Owner sign-in is required.','authentication_required':True},403)
        elif path.startswith('/preview/'):
            result=json_response({'error':'Not found.'},404)
        else:
            relative='index.html' if path=='/' else path.lstrip('/')
            # Dictionary membership never resolves a path into content/ or workspace/.
            key='frontend/'+relative
            if key not in files or '..' in relative.split('/') or '\\' in relative:
                return json_response({'error':'Not found.'},404)
            body=files[key]
            if relative=='index.html':body=body.replace('<html lang=','<html data-runtime="cloud" lang=',1)
            content_type=mimetypes.guess_type(relative)[0] or 'text/plain'
            result={'status':200,'headers':{'Content-Type':content_type+('; charset=utf-8' if content_type.startswith('text/') or content_type in {'application/javascript','application/json'} else ''),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'same-origin'},'body':body.encode('utf-8')}
    except (KeyError,ValueError,TypeError):
        return json_response({'error':'The public preview is temporarily unavailable.'},503)
    if method=='HEAD':result['body']=b''
    return result


def owner_profile(email, mode='cloud'):
    return {'role':'owner','mode':mode,'access':'full','authenticated':mode=='cloud',
            'display_name':'Merveille Okouya Mbani','email':str(email),
            'identity_source':'cloudflare-access' if mode=='cloud' else 'local-installation',
            'signup_enabled':False}
