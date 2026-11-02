"""Private-by-default records with an explicit, minimal public verification view."""
import base64
from datetime import datetime
from functools import lru_cache
from html import escape
import json
import re
from urllib.parse import quote

from backend.qrcodegen import QrCode

PUBLIC_ORIGIN = 'https://offline-data-science-academy.muhammadokouya.workers.dev'
PREFIX = '/verify/certificate/'
_ROUTE = re.compile(r'^/verify/certificate/(preview|MBANI-[0-9A-F]{32})(/record\.json)?$')


def is_public_path(path):
    return bool(_ROUTE.fullmatch(path))


def verification_url(record_id=None):
    return PUBLIC_ORIGIN + PREFIX + (quote(record_id, safe='') if record_id else 'preview')


@lru_cache(maxsize=64)
def qr_data_url(url):
    """Return vector artwork; generating or viewing it makes no network call."""
    qr = QrCode.encode_text(url, QrCode.Ecc.MEDIUM)
    border = 4
    size = qr.get_size() + 2 * border
    cells = ' '.join(f'M{x+border},{y+border}h1v1h-1z'
                     for y in range(qr.get_size()) for x in range(qr.get_size()) if qr.get_module(x, y))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
           f'shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#fff"/>'
           f'<path d="{cells}" fill="#000"/></svg>')
    return 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode('ascii')


def public_summary(record):
    item = record['certificate']
    if item.get('verification_url') != verification_url(item['id']):
        return None  # Historical records have not opted into public verification.
    reviews = item.get('evidence', {}).get('capstone_reviews', [])
    return {'status': 'verified', 'certificate_id': item['id'], 'recipient': item['learner_name'],
            'award_title': item['title'], 'award_type': 'academy' if item['kind'] == 'academy' else 'course',
            'issuer': item['issuer'], 'issued_at': item['issued_at'], 'record_digest': record['digest'],
            'verification_url': item['verification_url'],
            'review_basis': 'Self-attested rubric review' if any(r.get('self_attested') for r in reviews)
                            else 'Recorded completion evidence'}


def _document(summary):
    preview = summary['status'] == 'preview'
    title = 'Design preview - no certificate issued' if preview else 'Verified certificate record'
    details = '<p>This QR belongs to a certificate design preview. It does not verify an issued award.</p>' if preview else (
        '<dl>' + ''.join(f'<dt>{label}</dt><dd>{escape(str(value))}</dd>' for label, value in (
            ('Recipient', summary['recipient']), ('Award', summary['award_title']),
            ('Award type', 'Whole Academy completion' if summary['award_type'] == 'academy' else 'Course completion'),
            ('Issuer', summary['issuer']), ('Issued', datetime.fromisoformat(summary['issued_at']).strftime('%d %B %Y')),
            ('Certificate ID', summary['certificate_id']), ('Review basis', summary['review_basis']),
            ('Record integrity / SHA-256', summary['record_digest']))) + '</dl>'
        '<p>This confirms the issuer\'s saved completion record. It does not independently certify professional competence.</p>'
        '<p>Assessment answers, notes, submissions, contact details and other learner records remain private.</p>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow"><title>MBANI certificate verification</title>'
            '<style>*{box-sizing:border-box}body{margin:0;background:#060606;color:#eee;font:16px/1.6 Arial,sans-serif}'
            'main{max-width:820px;margin:8vh auto;padding:30px;border:1px solid #393939}'
            '.brand{letter-spacing:.35em;font-size:24px}.label,dt{color:#aaa;font-size:13px;letter-spacing:.06em}'
            'dd{margin:4px 0 20px;overflow-wrap:anywhere}h1{line-height:1.2}p{color:#bbb}'
            '@media(max-width:600px){main{margin:20px;padding:22px}h1{font-size:28px}}</style></head>'
            f'<body><main><div class="brand">MBANI</div><p class="label">DATA ACADEMY / CERTIFICATE VERIFICATION</p>'
            f'<h1>{title}</h1>{details}</main></body></html>')


def public_response(connection, path):
    match = _ROUTE.fullmatch(path)
    if not match:
        return 404, 'text/plain; charset=utf-8', 'Certificate record not found.'
    record_id, json_view = match.groups()
    if record_id == 'preview':
        summary = {'status': 'preview', 'issued': False, 'verification_url': verification_url()}
    else:
        from backend.certificates import read
        try:
            record = read(connection, record_id)
        except ValueError:
            return 409, 'text/plain; charset=utf-8', 'This record could not be verified.'
        summary = public_summary(record) if record else None
        if summary is None:
            return 404, 'text/plain; charset=utf-8', 'Certificate record not found.'
    if json_view:
        return 200, 'application/json; charset=utf-8', json.dumps(summary, ensure_ascii=False, indent=2)
    return 200, 'text/html; charset=utf-8', _document(summary)
