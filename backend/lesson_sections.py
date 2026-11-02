"""Presentation sections and a synced reading cursor, separate from learning evidence."""
from datetime import UTC, datetime
import json
import re
import unicodedata

_FENCE_START = re.compile(r'^[ \t]*(`{3,}|~{3,})(.*)$')
_HEADING = re.compile(r'^##[ \t]+(\S.*)$')
UI_VERSION = 'mbani-studio-amber-v1'
_KEY_PREFIX = 'reading-position:'


def split_sections(body):
    """Split actual H2 blocks without interpreting headings inside fenced code.

    The original lesson body remains the canonical source in the lesson response.
    Content headings move into ``title``; their following Markdown stays in ``body``.
    """
    lines = str(body).replace('\r\n', '\n').replace('\r', '\n').split('\n')
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is not None and re.match(r'^#[ \t]+\S', lines[first]):
        del lines[first]
    sections = []
    current = {'id': 'overview', 'title': 'Overview', 'kind': 'overview'}
    text = []
    slugs = {}
    used_ids = set()
    fence = None

    def finish():
        sections.append({**current, 'body': '\n'.join(text).strip('\n')})

    for line in lines:
        if fence is not None:
            text.append(line)
            closing = re.match(r'^[ \t]*([`~]+)[ \t]*$', line)
            if closing and set(closing[1]) == {fence[0]} and len(closing[1]) >= fence[1]:
                fence = None
            continue
        opening = _FENCE_START.match(line)
        if opening and not (opening[1][0] == '`' and '`' in opening[2]):
            fence = (opening[1][0], len(opening[1]))
            text.append(line)
            continue
        heading = _HEADING.match(line)
        if heading:
            finish()
            title = heading[1].strip()
            slug = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode().lower()
            slug = re.sub(r'[^a-z0-9]+', '-', slug).strip('-') or 'section'
            slugs[slug] = slugs.get(slug, 0) + 1
            suffix = '' if slugs[slug] == 1 else '-' + str(slugs[slug])
            section_id = 'content-' + slug + suffix
            while section_id in used_ids:
                slugs[slug] += 1
                section_id = 'content-' + slug + '-' + str(slugs[slug])
            used_ids.add(section_id)
            current = {'id': section_id, 'title': title, 'kind': 'content'}
            text = []
        else:
            text.append(line)
    finish()
    sections.extend(({'id': 'practice', 'title': 'Practice', 'kind': 'practice', 'body': ''},
                     {'id': 'review', 'title': 'Review & complete', 'kind': 'review', 'body': ''}))
    return sections


def _accessible_sections(connection, content, lesson_id):
    row = connection.execute('''SELECT l.body_path,l.prerequisites_json,c.status
        FROM lessons l JOIN curriculum_levels c ON c.id=l.level_id WHERE l.id=?''', (lesson_id,)).fetchone()
    if row is None:
        raise LookupError('Lesson not found.')
    if row['status'] != 'available':
        raise PermissionError('This lesson has not been released yet.')
    completed = {r[0] for r in connection.execute('SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL')}
    if any(item not in completed for item in json.loads(row['prerequisites_json'])):
        raise PermissionError('Complete the prerequisite lessons before continuing.')
    return split_sections((content / row['body_path']).read_text(encoding='utf-8'))


def _stored_position(connection, lesson_id, section_ids):
    default = {'lesson_id': lesson_id, 'section_id': 'overview', 'updated_at': None}
    row = connection.execute('SELECT value FROM settings WHERE key=?', (_KEY_PREFIX + lesson_id,)).fetchone()
    if row is None:
        return default
    try:
        value = json.loads(row[0])
    except (TypeError, ValueError):
        return default
    if not isinstance(value, dict) or not isinstance(value.get('section_id'), str) or value['section_id'] not in section_ids:
        return default
    timestamp = value.get('updated_at')
    if isinstance(timestamp, str):
        try:
            datetime.fromisoformat(timestamp)
        except ValueError:
            timestamp = None
    else:
        timestamp = None
    return {**default, 'section_id': value['section_id'], 'updated_at': timestamp}


def reading_position(connection, content, lesson_id):
    """Reading the cursor never opens, completes or otherwise updates a lesson."""
    section_ids = {section['id'] for section in _accessible_sections(connection, content, lesson_id)}
    return _stored_position(connection, lesson_id, section_ids)


def save_reading_position(connection, content, lesson_id, payload):
    if not isinstance(payload, dict) or set(payload) != {'section_id'} or not isinstance(payload['section_id'], str):
        raise ValueError('Choose a valid lesson section.')
    section_ids = {section['id'] for section in _accessible_sections(connection, content, lesson_id)}
    if payload['section_id'] not in section_ids:
        raise ValueError('This section is not part of the lesson.')
    connection.execute('BEGIN IMMEDIATE')
    try:
        previous = _stored_position(connection, lesson_id, section_ids)
        if previous['section_id'] == payload['section_id']:
            connection.commit()
            return previous
        position = {'lesson_id': lesson_id, 'section_id': payload['section_id'],
                    'updated_at': datetime.now(UTC).isoformat()}
        value = json.dumps({'section_id': position['section_id'], 'updated_at': position['updated_at']},
                           ensure_ascii=False, separators=(',', ':'))
        connection.execute('INSERT INTO settings(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                           (_KEY_PREFIX + lesson_id, value))
        connection.commit()
        return position
    except Exception:
        connection.rollback()
        raise
