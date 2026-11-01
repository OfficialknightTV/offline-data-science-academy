"""Preserve approved awards and every learner row while adding an optional pilot."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from backend.app import initialise_database
from backend import certificates,learning_paths
from backend.cloud_snapshot import canonical,capture,curriculum_digest,hydrate_saved,inspect,learner_rows
from backend.config import CONTENT_DIR


class ShopMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temporary.name)
        cls.database=cls.root/"source.db"
        cls.connection=initialise_database(cls.database)
        cls.baseline=json.loads((Path(__file__).parent/"fixtures/pre_shop_requirements.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()
        cls.temporary.cleanup()

    def test_canonical_lesson_metadata_and_ids_are_unchanged(self):
        current=json.loads((CONTENT_DIR/"curriculum/curriculum.json").read_text(encoding="utf-8"))
        expected=json.loads(json.dumps(self.baseline["curriculum_metadata"]))
        # Approved quality repair: VS Code requires Python setup, not later debugging.
        next(l for l in expected["lessons"] if l["id"]=="vscode-first-project")["prerequisites"]=["py-install-and-run"]
        self.assertEqual(current,expected)

    def test_every_existing_path_requirement_is_unchanged(self):
        for p in learning_paths.catalog(self.connection,CONTENT_DIR)["paths"]:
            current={"lesson_ids":learning_paths.lesson_ids(p),"required_exercise_ids":p["required_exercise_ids"],"assessment_ids":learning_paths.assessment_ids(p),"capstone_ids":p["capstone_ids"],"project_ids":p.get("project_ids",[])}
            expected=json.loads(json.dumps(self.baseline["paths"][p["id"]]))
            if p["id"]=="data-science":
                expected["lesson_ids"].remove("py-install-and-run")
                expected["lesson_ids"].insert(3,"py-install-and-run")
            self.assertEqual(current,expected,p["id"])

    def test_optional_project_does_not_extend_academy_requirements(self):
        result=certificates.eligibility(self.connection,CONTENT_DIR)["academy"]
        self.assertEqual(sorted(x["id"] for x in result["missing_projects"]),self.baseline["academy_project_ids"])
        self.assertEqual(sorted(x["id"] for x in result["missing_capstones"]),self.baseline["academy_capstone_ids"])
        self.assertNotIn("analytics-shop-investigation-v1",self.baseline["academy_project_ids"])

    def test_new_checks_are_optional_and_do_not_claim_tool_proficiency(self):
        items=json.loads((CONTENT_DIR/"exercises/shop_pilot.json").read_text(encoding="utf-8"))["exercises"]
        self.assertEqual(len(items),12)
        self.assertTrue(all(x["metadata"]["optional"] is True and x["tool_id"] is None for x in items))

    def test_hydration_retains_notes_cursor_progress_certificate_and_workspace(self):
        fixture_db=self.root/"fixture.db"
        c=initialise_database(fixture_db)
        c.execute("INSERT INTO lesson_progress(lesson_id,completed_at,last_opened_at) VALUES (?,?,?)",("fnd-files-and-directories","2026-10-30T12:00:00+00:00","2026-10-30T12:01:00+00:00"))
        c.execute("INSERT INTO settings(key,value) VALUES (?,?)",("reading-position:fnd-files-and-directories",'{"section_id":"content-practical-example","updated_at":"2026-10-30T12:01:00+00:00"}'))
        c.execute("INSERT INTO notes(title,body,target_type,target_id,created_at,updated_at) VALUES (?,?,?,?,?,?)",("Synthetic migration note","Retain this exact body.","lesson","fnd-files-and-directories","before","before"))
        record={"id":"MBANI-MIGRATION-FIXTURE","scope_key":"path:data-analytics","learner_name":"Synthetic legacy learner","content_hash":"old-version","issued_at":"2026-10-30T12:00:00+00:00","requirements":{"fixture":"frozen"}}
        c.execute("INSERT INTO certificates VALUES (?,?,?,?,?,?,?)",(record["id"],record["scope_key"],record["learner_name"],record["content_hash"],record["issued_at"],canonical(record).decode(),hashlib.sha256(canonical(record)).hexdigest()))
        c.commit()
        before=learner_rows(c);c.close()
        workspace=self.root/"fixture-workspace";(workspace/"projects/fixture").mkdir(parents=True)
        (workspace/"projects/fixture/evidence.txt").write_text("Keep exact evidence bytes.",encoding="utf-8")
        old=capture(fixture_db,workspace,"prior-content-version")
        new=hydrate_saved(old,self.root/"hydrated.db",self.root/"hydrated-workspace",curriculum_digest(CONTENT_DIR),initialise_database)
        self.assertEqual(old["digest"],new["digest"])
        restored,files=inspect(new,new["content_hash"])
        try:
            self.assertEqual(before,learner_rows(restored))
            self.assertEqual(restored.execute("SELECT payload_json FROM certificates").fetchone()[0],canonical(record).decode())
        finally:
            restored.close()
        self.assertEqual((self.root/"hydrated-workspace/projects/fixture/evidence.txt").read_text(encoding="utf-8"),"Keep exact evidence bytes.")


if __name__=="__main__":
    unittest.main()
