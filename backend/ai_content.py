"""Validate written AI teaching assets without contacting external services."""
import json
from urllib.parse import urlparse


def validate(content):
    folder = content / 'ai'
    if not folder.exists():
        return
    library = json.loads((folder/'library.json').read_text(encoding='utf-8'))
    research = json.loads((folder/'research.json').read_text(encoding='utf-8'))['sources']
    source_ids = {s['id'] for s in research}
    if len(source_ids) != len(research) or library.get('version') != 1 or library.get('research') != research:
        raise ValueError('AI research/library versions or references differ.')
    for source in research:
        if not all(source.get(k) for k in ('creator','review_date','topics','accessible_supporting_material','limitations','claim_policy')):
            raise ValueError('AI sources require provenance and review limits.')
        if urlparse(source['url']).scheme not in {'http','https'} or not urlparse(source['url']).netloc:
            raise ValueError('AI source URL must be an external HTTP reference.')
    if [f['id'] for f in library['prompt_fields']] != ['goal','context','inputs','constraints','output','checks']:
        raise ValueError('Prompt workshop requires six editable fields.')
    if len(library['interview_questions']) < 6:
        raise ValueError('Master-prompt interview is incomplete.')
    required = {'tools':('task','examples','access','cost','connectivity','privacy','limitations','url'),
                'guides':('title','prerequisites','steps','verification','expected','troubleshooting','url'),
                'scenarios':('title','inputs','conversation','flawed_output','review_rubric','practice')}
    for group, keys in required.items():
        items = library[group]
        if not items or len({i['id'] for i in items}) != len(items) or any(not all(i.get(k) for k in keys) for i in items):
            raise ValueError('Incomplete AI learner library: '+group)
        for item in items:
            if 'url' in item and urlparse(item['url']).scheme not in {'http','https'}:
                raise ValueError('External setup/tool links must use HTTP.')
    curriculum = json.loads((content/'curriculum/curriculum.json').read_text(encoding='utf-8'))['lessons']
    ai = [l for l in curriculum if l['level_id']=='ai-masterclass']
    path = next(p for p in json.loads((content/'paths/catalog.json').read_text(encoding='utf-8'))['paths'] if p['id']=='ai-masterclass')
    assessments = {a['id']:a for a in json.loads((content/'assessments/starter_assessments.json').read_text(encoding='utf-8'))['assessments']}
    video_ids = set(json.loads((content/'videos/catalog.json').read_text(encoding='utf-8'))['lessons'])
    if len(ai) != 24 or len(path['modules']) != 24 or path['video_enabled'] or video_ids & {l['id'] for l in ai}:
        raise ValueError('AI must have 24 authored modules and no AI-only video assignments.')
    for lesson in ai:
        if not lesson.get('source_ids') or not set(lesson['source_ids']) <= source_ids:
            raise ValueError('AI lesson has an unknown source reference.')
        body = (content/lesson['body_path']).read_text(encoding='utf-8')
        if len(body.split()) < 600 or not all(x in body for x in ('## Your turn','## References')) or not any(x in body for x in ('## Common','## Troubleshooting common')):
            raise ValueError('AI lesson lacks substantive teaching, practice or references.')
    for module in path['modules']:
        check = assessments[module['assessment_id']]
        if check['passing_score'] != 80 or len(check['questions']) < 5 or not set(module['lesson_ids']) <= set(check['prerequisite_lesson_ids']):
            raise ValueError('AI checkpoint requirements are incomplete.')
    final = assessments[path['final_assessment_id']]
    if final['passing_score'] != 80 or len(final['required_question_ids']) != 3:
        raise ValueError('AI final must require 80 percent and three bounded calculations.')
    return library
