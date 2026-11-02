"""QR verification exposes only explicit public award details."""
import base64
import json
from pathlib import Path
import tempfile
import unittest

from backend.app import initialise_database
from backend import certificates, certificate_verification as verification
from backend.certificate_document import render
from backend.cloud_snapshot import canonical, capture, curriculum_digest
from backend.config import CONTENT_DIR
from backend.transport import InProcessHandler


class CertificateVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / 'academy.db'
        self.connection = initialise_database(self.database)

    def tearDown(self):
        self.connection.close()
        self.temp.cleanup()

    def issue(self):
        from tests.test_certificates import CertificateTests
        fixture = CertificateTests()
        fixture.connection = self.connection
        fixture.complete_course('mathematics')
        return certificates.issue(self.connection, CONTENT_DIR, 'mathematics', 'QR Test Learner')

    def test_issued_qr_targets_only_its_saved_award(self):
        record = self.issue()
        url = record['certificate']['verification_url']
        self.assertEqual(url, verification.verification_url(record['certificate']['id']))
        document = render(record)
        self.assertIn(url, document)
        self.assertIn('data:image/svg+xml;base64,', document)
        self.assertIn('Scan to verify this certificate', document)
        self.assertNotIn('LEARNING PATH COMPLETION', document)
        self.assertNotIn('Three-Path', document)

    def test_public_projection_and_head_do_not_expose_learning_history(self):
        record = self.issue()
        path = '/verify/certificate/' + record['certificate']['id']
        before = capture(self.database, self.root/'workspace', curriculum_digest(CONTENT_DIR))
        handler = InProcessHandler(self.database, path+'/record.json')
        self.assertEqual(handler.status, 200)
        summary = json.loads(handler.wfile.getvalue())
        self.assertEqual(summary['recipient'], 'QR Test Learner')
        self.assertEqual(summary['award_title'], record['certificate']['title'])
        self.assertEqual(summary['record_digest'], record['digest'])
        self.assertEqual(set(summary), {'status','certificate_id','recipient','award_title','award_type','issuer','issued_at','record_digest','verification_url','review_basis'})
        head = InProcessHandler(self.database, path, 'HEAD')
        self.assertEqual(head.status, 200)
        self.assertEqual(head.wfile.getvalue(), b'')
        self.assertEqual(InProcessHandler(self.database, path, 'POST', b'{}').status, 405)
        self.assertEqual(before['digest'], capture(self.database,self.root/'workspace',curriculum_digest(CONTENT_DIR))['digest'])

    def test_preview_qr_cannot_be_mistaken_for_issued_award(self):
        document = render(kind='academy')
        self.assertIn('MBANI Data Academy', document)
        self.assertNotIn('Three-Path', document)
        self.assertIn('Design preview - not issued', document)
        self.assertIn(verification.verification_url(), document)
        handler = InProcessHandler(self.database, '/verify/certificate/preview/record.json')
        self.assertEqual(handler.status, 200)
        self.assertEqual(json.loads(handler.wfile.getvalue())['issued'], False)
        self.assertEqual(self.connection.execute('SELECT COUNT(*) FROM certificates').fetchone()[0], 0)

    def test_invalid_and_legacy_ids_do_not_publish_private_records(self):
        record = self.issue()
        legacy = dict(record['certificate'])
        legacy.pop('verification_url')
        legacy['id'] = 'MBANI-'+'B'*32
        legacy['learner_name'] = 'Legacy QR Learner'
        import hashlib
        digest = hashlib.sha256(canonical(legacy)).hexdigest()
        self.connection.execute('INSERT INTO certificates VALUES (?,?,?,?,?,?,?)', (legacy['id'],legacy['scope_key'],legacy['learner_name'],legacy['content_hash'],legacy['issued_at'],canonical(legacy).decode(),digest))
        self.connection.commit()
        frozen = certificates.read(self.connection, legacy['id'])
        for path in ['/verify/certificate/'+legacy['id'], '/verify/certificate/MBANI-'+'C'*32, '/verify/certificate/../../api/notes', '/verify/certificate/preview/extra']:
            self.assertEqual(InProcessHandler(self.database, path).status, 404)
        self.assertIn('owner sign-in required', render(frozen))
        self.assertEqual(frozen, certificates.read(self.connection, legacy['id']))

    def test_vector_has_black_modules_white_background_and_quiet_zone(self):
        svg = base64.b64decode(verification.qr_data_url(verification.verification_url()).split(',',1)[1]).decode()
        self.assertIn('fill="#fff"', svg)
        self.assertIn('fill="#000"', svg)
        self.assertIn('viewBox="0 0 ', svg)
        self.assertNotIn('http://127.0.0.1', svg)
