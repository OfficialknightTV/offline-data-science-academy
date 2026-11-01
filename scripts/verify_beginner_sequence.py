"""Automated route verification with authored keys; never a human/independent trial.

Start scripts/fresh_review.py first. Only an unconfigured synthetic localhost
learner on a non-production port is accepted. No direct progress SQL writes.
"""
import argparse
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

REPO = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8001)
    args = parser.parse_args()
    if args.port == 8000 or not 1024 <= args.port <= 65535:
        parser.error('Use the isolated review port, never the real PC port 8000.')
    base = 'http://127.0.0.1:' + str(args.port)
    def request(path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        req = Request(base+path, data=body, headers={'Content-Type':'application/json'})
        try:
            response = urlopen(req,timeout=30)
        except HTTPError as error:
            response = error
        with response:
            if response.headers.get('X-MBANI-Preview') != 'synthetic':
                raise RuntimeError('Refusing a learner without the synthetic fixture header.')
            raw = response.read()
            data = json.loads(raw) if 'json' in response.headers.get('Content-Type','') else raw
            return response.status,data
    _, runtime = request('/api/runtime')
    if runtime.get('configured') or runtime.get('mode') != 'local':
        raise RuntimeError('Refusing a configured/syncing/remote learner.')
    read = lambda p: json.loads((REPO/p).read_text(encoding='utf-8'))
    path = next(p for p in read('content/paths/catalog.json')['paths'] if p['id']=='data-analytics')
    authored_exercises = {e['id']:e for p in (REPO/'content/exercises').glob('*.json') for e in json.loads(p.read_text(encoding='utf-8'))['exercises']}
    authored_assessments = {a['id']:a for a in read('content/assessments/starter_assessments.json')['assessments']}
    recipes = read('tests/fixtures/function_references.json')['recipes']
    def answer(item):
        metadata = item.get('metadata',{})
        kind = item['type']
        if kind == 'python_code':
            contract = metadata['function_contract']
            return next(r['solution'] for r in recipes.values() if r['rule']==contract['return_description'] and r['parameters']==contract['parameters'])
        if kind == 'sql': return item['solution']
        if kind == 'multiple_choice': return metadata.get('correct_option') or item['correct_answers'][0]
        if kind == 'true_false': return metadata['accepted_answers'][0]
        if kind == 'fill_blank': return metadata.get('accepted_answers', item.get('correct_answers'))[0]
        raise ValueError('An unhandled question needs a reviewed reference: '+kind)
    report = {'reviewer':'automated agent using authored answer/reference keys for route verification',
              'not_claimed':['independent learner competence','real human beginner trial','human pedagogical approval'],
              'manual_accessibility_review':'deferred; not a milestone gate','lessons':[],'assessments':[],'exercise_submissions':0,'gates':[]}
    request('/api/settings',{'learning_path':'data-analytics'})
    def complete(lesson_id):
        _, lesson = request('/api/lessons/'+lesson_id)
        if lesson.get('locked'): return False
        if lesson.get('completed'):
            report['lessons'].append(lesson_id)
            return True
        linked = [e for e in authored_exercises.values() if e.get('lesson_id')==lesson_id]
        required = [e for e in linked if not e.get('metadata',{}).get('optional',False)]
        _, existing = request('/api/exercises?path=data-analytics')
        practiced = {e['id'] for e in existing if e.get('ever_correct')}
        if any(e['id'] not in practiced for e in required):
            _, premature = request('/api/lessons/'+lesson_id+'/complete',{})
            if premature.get('completed'): raise AssertionError('Missing required practice did not block '+lesson_id)
            report['gates'].append('required practice blocks '+lesson_id)
        # Optional foundation knowledge checks are tested too; extended cases stay external.
        for e in linked:
            if e['id'] in practiced: continue
            if e.get('metadata',{}).get('optional') and e['id'].startswith(('shop-','sql-case-','ai-case-')): continue
            code,result = request('/api/exercises/'+e['id']+'/submit',{'answer':answer(e)})
            if code != 200 or not result.get('correct'):
                raise AssertionError('Exercise failed: '+e['id']+' '+str(result))
            report['exercise_submissions'] += 1
        _, result = request('/api/lessons/'+lesson_id+'/complete',{})
        if not result.get('completed'): raise AssertionError('Completion failed: '+lesson_id)
        report['lessons'].append(lesson_id)
        print('Lesson route passed: '+lesson_id,flush=True)
        return True
    for module in path['modules']:
        pending = list(module['lesson_ids'])
        while pending:
            passed = [lesson for lesson in pending if complete(lesson)]
            if not passed: raise AssertionError('Inaccessible module sequence: '+str(pending))
            pending = [lesson for lesson in pending if lesson not in passed]
        assessment_id = module['assessment_id']
        _, existing = request('/api/assessments')
        previous = next((a for a in existing if a['id']==assessment_id), None)
        if previous and previous.get('best_score',0) is not None and previous['best_score']>=80:
            report['assessments'].append({'id':assessment_id,'score':previous['best_score'],'bank':authored_assessments[assessment_id]['bank_version'],'reused_verified_route_attempt':True})
            continue
        _, started = request('/api/assessments/'+assessment_id+'/start',{})
        if 'attempt_id' not in started: raise AssertionError(started)
        authored = authored_assessments[assessment_id]
        _, result = request('/api/assessments/'+assessment_id+'/submit',{'attempt_id':started['attempt_id'],'answers':{q['id']:answer(q) for q in authored['questions']}})
        if not result.get('passed') or result['score'] < 80: raise AssertionError(result)
        report['assessments'].append({'id':assessment_id,'score':result['score'],'bank':authored['bank_version']})
        print('Checkpoint route passed: '+assessment_id,flush=True)
    final = path['final_assessment_id']
    _, existing = request('/api/assessments')
    previous = next(a for a in existing if a['id']==final)
    if previous.get('best_score') is not None and previous['best_score']>=80:
        report['assessments'].append({'id':final,'score':previous['best_score'],'bank':authored_assessments[final]['bank_version'],'reused_verified_route_attempt':True})
    else:
        _, started = request('/api/assessments/'+final+'/start',{})
        _, result = request('/api/assessments/'+final+'/submit',{'attempt_id':started['attempt_id'],'answers':{q['id']:answer(q) for q in authored_assessments[final]['questions']}})
        if not result.get('passed'): raise AssertionError(result)
        report['assessments'].append({'id':final,'score':result['score'],'bank':authored_assessments[final]['bank_version']})
    _, status = request('/api/paths/data-analytics')
    report['path_after_route'] = {key:status[key] for key in ['lessons_completed','lessons_total','eligible','missing_exercises','missing_assessments','missing_projects','missing_capstones']}
    report['required_exercises_completed'] = status['exercises_completed']
    _, exercise_state = request('/api/exercises?path=data-analytics')
    report['exercise_attempts_in_isolated_learner'] = sum(e['attempts'] for e in exercise_state)
    if status['eligible'] or not status['missing_capstones'] or not status['missing_projects']:
        raise AssertionError('Reading/practice/quiz route bypassed practical evidence gates.')
    report['gates'].append('project and reviewed capstone remain required after all lessons/checks')
    _, note = request('/api/notes',{'title':'Agent route review — not a human trial','body':'Activity rows are not customers. Retain raw data, exclusions and an inspectable changed-data brief. Actual independent human review remains pending.','target_type':'lesson','target_id':'analytics-decision-contract','tags':['review']})
    report['saved_note'] = note
    _, lesson = request('/api/lessons/analytics-decision-contract')
    section = lesson['sections'][1]['id']
    _, position = request('/api/lessons/analytics-decision-contract/reading-position',{'section_id':section})
    report['reading_position'] = position
    (REPO/'.academy-sync/core-sequence-result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'lessons':len(report['lessons']),'assessments':len(report['assessments']),'exercises':report['exercise_submissions'],'evidence_gates':'retained','report':'.academy-sync/core-sequence-result.json'},indent=2),flush=True)

if __name__ == '__main__':
    main()
