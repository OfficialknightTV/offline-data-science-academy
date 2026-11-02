"""Applied case delivery never acts as assessment or analytical judgement."""
import base64
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from backend import case_packs
from backend.transport import InProcessHandler


class CaseDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "content"
        self.pack = self.root / "case-packs/sample-v1"
        (self.pack / "raw").mkdir(parents=True)
        (self.pack / "solutions").mkdir()
        (self.pack / "templates").mkdir()
        (self.root / "curriculum").mkdir()
        (self.root / "projects").mkdir()
        (self.root / "curriculum/curriculum.json").write_text('{"lessons":[]}', encoding="utf-8")
        (self.root / "projects/catalog.json").write_text('{"projects":[]}', encoding="utf-8")
        (self.pack / "raw/sales.csv").write_bytes(b"id,amount\nx,2\n")
        (self.pack / "solutions/key.txt").write_text("Answer supplied separately.", encoding="utf-8")
        self.binary = b"PK\x03\x04binary-test-payload\x00\xff"
        (self.pack / "templates/work.xlsx.b64").write_text(base64.b64encode(self.binary).decode(), encoding="ascii")
        self.definition = {"id":"sample-v1","version":"1.0.0","title":"Fictional fixture","summary":"Local teaching fixture.",
            "course_ids":["data-analytics"],"lesson_ids":[],"project_ids":[],
            "stages":[{"id":kind,"task":"Inspect the supplied evidence.","deliverables":["A documented answer."],"hints":["Inspect.","Compare.","Reconcile."]} for kind in ("worked","guided","independent","difficult")],
            "starter_files":["raw/sales.csv","templates/work.xlsx.b64"],"solution_files":["solutions/key.txt"]}
        self.write_catalog()
        self.database = Path(self.temporary.name) / "unchanged.db"
        self.database.write_bytes(b"No database access is needed for a case download.")

    def tearDown(self):
        self.temporary.cleanup()

    def write_catalog(self):
        (self.root / "case-packs/catalog.json").write_text(json.dumps({"version":1,"packs":[self.definition]}),encoding="utf-8")

    def test_starter_bytes_and_solution_separation(self):
        case_packs.validate(self.root)
        with zipfile.ZipFile(io.BytesIO(case_packs.bundle(self.root,"sample-v1"))) as z:
            self.assertNotIn("sample-v1/solutions/key.txt",z.namelist())
            self.assertEqual(z.read("sample-v1/raw/sales.csv"),b"id,amount\nx,2\n")
            self.assertEqual(z.read("sample-v1/templates/work.xlsx"),self.binary)

    def test_solution_is_explicit_and_zip_is_deterministic(self):
        value = case_packs.bundle(self.root,"sample-v1",True)
        self.assertEqual(value,case_packs.bundle(self.root,"sample-v1",True))
        with zipfile.ZipFile(io.BytesIO(value)) as z:
            self.assertEqual(z.read("sample-v1/solutions/key.txt"),b"Answer supplied separately.")

    def test_detail_does_not_expose_answer_text(self):
        item = case_packs.detail(self.root,"sample-v1")
        self.assertNotIn("Answer supplied",json.dumps(item))
        self.assertEqual(next(x["bytes"] for x in item["files"] if x["path"].endswith(".xlsx")),len(self.binary))

    def test_invalid_path_components_are_rejected(self):
        for name in ("../escape","raw/./sales.csv","raw//sales.csv","C:secret","/absolute","raw\\sales.csv"):
            with self.subTest(name=name):
                self.definition["starter_files"]=[name];self.write_catalog()
                with self.assertRaises(ValueError):case_packs.bundle(self.root,"sample-v1")

    def test_duplicate_and_decoded_collision_are_rejected_at_download(self):
        for names in (["raw/sales.csv","raw/sales.csv"],["templates/work.xlsx","templates/work.xlsx.b64"]):
            self.definition["starter_files"]=names;self.write_catalog()
            with self.assertRaises(ValueError):case_packs.bundle(self.root,"sample-v1")

    def test_bad_base64_fails_closed(self):
        (self.pack / "templates/work.xlsx.b64").write_text("not base64!",encoding="ascii")
        with self.assertRaises(ValueError):case_packs.bundle(self.root,"sample-v1")

    def test_byte_limit_is_applied_to_decoded_assets(self):
        with patch.object(case_packs,"MAX_BYTES",8):
            with self.assertRaises(ValueError):case_packs.bundle(self.root,"sample-v1")

    def test_http_bundle_is_binary_and_does_not_touch_learner_state(self):
        before=self.database.read_bytes()
        with patch("backend.app.CONTENT_DIR",self.root):
            response=InProcessHandler(self.database,"/api/case-packs/sample-v1/bundle")
        self.assertEqual(response.status,200)
        self.assertEqual(response.response_headers["Content-Type"],"application/zip")
        self.assertEqual(self.database.read_bytes(),before)
        with zipfile.ZipFile(io.BytesIO(response.wfile.getvalue())) as z:self.assertEqual(len(z.namelist()),2)

    def test_unknown_pack_is_not_found(self):
        with patch("backend.app.CONTENT_DIR",self.root):
            response=InProcessHandler(self.database,"/api/case-packs/missing/bundle")
        self.assertEqual(response.status,404)

    def test_missing_asset_returns_a_bounded_http_error(self):
        (self.pack / "raw/sales.csv").unlink()
        with patch("backend.app.CONTENT_DIR",self.root):
            response=InProcessHandler(self.database,"/api/case-packs/sample-v1/bundle")
        self.assertEqual(response.status,503)
        self.assertIn("unavailable",json.loads(response.wfile.getvalue())["error"])

    def test_catalogue_requires_complete_taught_stages(self):
        self.definition["stages"][2]["hints"]=[];self.write_catalog()
        with self.assertRaises(ValueError):case_packs.validate(self.root)


if __name__ == "__main__":
    unittest.main()
