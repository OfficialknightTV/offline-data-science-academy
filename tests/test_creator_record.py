"""The explicitly published creator record never exposes learner certificates."""
import hashlib
import json
import unittest

from backend import creator_record
from backend.cloud_snapshot import canonical
from backend.config import FRONTEND_DIR


class CreatorRecordTests(unittest.TestCase):
    def test_registered_record_matches_issued_identity_and_digest(self):
        record = creator_record.registered()
        item = record["certificate"]
        self.assertEqual(item["learner_name"], "Merveille Okouya Mbani")
        self.assertEqual(item["email"], "muhammadokouya@gmail.com")
        self.assertEqual(len(item["creations"]), 12)
        self.assertEqual(record["digest"], hashlib.sha256(canonical(item)).hexdigest())
        self.assertTrue(item["verification_url"].endswith("/verify/" + item["id"]))

    def test_registry_rejects_tampered_records(self):
        record = creator_record.registered()
        record["certificate"]["learner_name"] = "Changed"
        resources = {"frontend/certificates/creator-record.json": json.dumps(record)}
        with self.assertRaisesRegex(ValueError, "integrity"):
            creator_record.registered(resources)

    def test_public_route_serves_only_the_published_creator(self):
        item = creator_record.registered()["certificate"]
        base = "/verify/" + item["id"]
        status, content_type, body = creator_record.public_response(base)
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Merveille Okouya Mbani", body)
        self.assertIn("Creator declaration and inspected project artifacts", body)
        self.assertEqual(creator_record.public_response(base + "/record.json")[0], 200)
        for path in ("/verify/MBANI-PRIVATE-LEARNER", base + "/print", "/api/certificates"):
            self.assertEqual(creator_record.public_response(path)[0], 404)

    def test_creations_are_plain_text_and_artwork_stays_vector(self):
        body = creator_record.document()
        register = body.split('<section class="creation-register">')[1].split('</section>')[0]
        self.assertNotIn("<a", register)
        self.assertEqual(register.count("<li>"), 12)
        self.assertIn("OpenAI Codex", body)
        self.assertIn("data:image/svg+xml;base64,", body)
        self.assertNotIn("DESIGN PREVIEW", body)
        resources = {"frontend/" + path.relative_to(FRONTEND_DIR).as_posix(): path.read_bytes().decode("utf-8") for path in FRONTEND_DIR.rglob("*") if path.is_file()}
        self.assertEqual(creator_record.document(resources), body)
