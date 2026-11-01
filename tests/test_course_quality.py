"""Current-bank transfer checks; all learner databases are disposable."""
import copy
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from backend import grading, portable_runner, safe_runner
from backend.config import CONTENT_DIR
from backend.app import initialise_database
from backend import learning_paths, certificates, services

ROOT=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

class FunctionAndAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipes=read(ROOT/"tests/fixtures/function_references.json")["recipes"]
        cls.exercises=[e for p in (CONTENT_DIR/"exercises").glob("*.json") for e in read(p)["exercises"]]
        cls.assessments=read(CONTENT_DIR/"assessments/starter_assessments.json")["assessments"]

    def test_all_current_code_items_have_variable_input_contracts_and_executable_references(self):
        items=[e for e in self.exercises if e["type"]=="python_code"]
        items += [q for a in self.assessments for q in a["questions"] if q["type"]=="python_code"]
        self.assertEqual(len(items),82)
        for item in items:
            contract=item["metadata"]["function_contract"]
            grading.validate_contract(contract)
            reference=next(r["solution"] for r in self.recipes.values() if r["rule"]==contract["return_description"] and r["parameters"]==contract["parameters"])
            with self.subTest(item=contract["id"]):
                self.assertTrue(grading.grade_python(reference,item["metadata"],portable_runner.run)[0])
                self.assertFalse(grading.grade_python("print("+repr(contract["cases"][0]["expected"])+")",item["metadata"],portable_runner.run)[0])
                constant="def solve("+",".join(contract["parameters"])+"):\n    return "+repr(contract["cases"][0]["expected"])
                self.assertFalse(grading.grade_python(constant,item["metadata"],portable_runner.run)[0])

    def test_reference_parity_on_process_and_portable_runners(self):
        for key,r in self.recipes.items():
            with self.subTest(recipe=key):
                m={"function_contract":{"version":2,"function_name":"solve","parameters":r["parameters"],"cases":r["cases"]}}
                expected=grading.grade_python(r["solution"],m,portable_runner.run)
                self.assertEqual(grading.grade_python(r["solution"],m,safe_runner.run),expected)

    def test_helpers_limits_and_private_cases(self):
        r=self.recipes["total"]
        m={"function_contract":{"version":2,"function_name":"solve","parameters":r["parameters"],"cases":r["cases"]}}
        helper="def add(values):\n    return sum(values)\ndef solve(values):\n    return add(values)"
        for runner in (safe_runner.run,portable_runner.run):
            self.assertTrue(grading.grade_python(helper,m,runner)[0])
            self.assertFalse(grading.grade_python("def solve(values):\n    return open('x')",m,runner)[0])
            self.assertFalse(grading.grade_python("def solve(values):\n    return sum(range(1001))",m,runner)[0])
        public=grading.public_metadata(m)["function_contract"]
        self.assertNotIn("cases",public)
        self.assertEqual(public["sample"],r["cases"][0])
        self.assertEqual(public["check_count"],3)
        self.assertEqual(len(m["function_contract"]["cases"]),3)

    def test_malformed_contracts_fail_cleanly(self):
        valid={"version":2,"function_name":"solve","parameters":["x"],"cases":[{"args":[1],"expected":1},{"args":[2],"expected":2},{"args":[3],"expected":3}]}
        for replacement in ([[]],["x","x"],["__x"],None):
            c=copy.deepcopy(valid);c["parameters"]=replacement
            with self.assertRaises(ValueError):grading.validate_contract(c)
        c=copy.deepcopy(valid);c["cases"][0]["args"]=[10**1000]
        with self.assertRaises(ValueError):grading.validate_contract(c)
        c=copy.deepcopy(valid)
        for case in c["cases"]:case["expected"]=5
        with self.assertRaises(ValueError):grading.validate_contract(c)

    def test_numeric_equivalence_preserves_units_and_meaning(self):
        for submitted in ("40","40.0","40.000"," 40 "):
            self.assertTrue(grading.matches_short_answer(submitted,{"accepted_answers":["40"]}))
        for submitted in ("4","40%","40 people","4,0","NaN","Infinity","40.01",""):
            self.assertFalse(grading.matches_short_answer(submitted,{"accepted_answers":["40"]}))
        self.assertTrue(grading.matches_short_answer("600.0",{"accepted_answers":["600"]}))
        self.assertTrue(grading.matches_short_answer("NEW CONVERSATION",{"accepted_answers":["fresh conversation","new conversation"]}))
        self.assertFalse(grading.matches_short_answer("new",{"accepted_answers":["new conversation"]}))

    def test_historical_output_contract_still_reads_and_grades(self):
        self.assertTrue(grading.grade_python("print(5)",{"expected_output":"5"},portable_runner.run)[0])

    def test_no_final_question_is_an_exact_checkpoint_repeat(self):
        for path in read(CONTENT_DIR/"paths/catalog.json")["paths"]:
            bank={a["id"]:a for a in self.assessments}
            checkpoints={q["prompt"] for m in path["modules"] for q in bank[m["assessment_id"]]["questions"]}
            final={q["prompt"] for q in bank[path["final_assessment_id"]]["questions"]}
            self.assertFalse(checkpoints&final,path["id"])
        self.assertTrue(all(a["passing_score"]==80 and a["bank_version"]==2 for a in self.assessments))

    def test_analytics_before_python_has_no_required_python_exercise(self):
        path=next(p for p in read(CONTENT_DIR/"paths/catalog.json")["paths"]if p["id"]=="data-analytics")
        early={i for m in path["modules"][:5]for i in m["lesson_ids"]}
        self.assertFalse([e["id"]for e in self.exercises if e.get("lesson_id")in early and e["type"]=="python_code" and not e["metadata"].get("optional")])

    def test_external_labs_have_independently_known_results(self):
        def load(name):
            spec=importlib.util.spec_from_file_location(name,CONTENT_DIR/"external-labs"/(name+".py"))
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
        mathlab=load("foundations_lab")
        self.assertEqual(mathlab.linear_fit([1,2,3,4],[3,5,7,9]),(2,1))
        self.assertEqual(mathlab.mae([9,16],[11,13]),2.5)
        with self.assertRaises(ValueError):mathlab.linear_fit([2,2],[1,3])
        assistant=load("assistant_starter")
        self.assertEqual(assistant.receipt_total([2,3,4]),4) # intentional learner bug is explicit
        self.assertEqual(assistant.daily_brief([],"2026-01-03"),[])
        self.assertEqual(assistant.daily_brief([{"title":"Later","due":"2026-01-04"},{"title":"Now","due":"2026-01-03"}],"2026-01-03"),["Now"])
        with self.assertRaises(ValueError):assistant.daily_brief([{"title":"X","due":"unknown"}],"2026-01-03")
        records={};request={"idempotency_key":"case-2","title":"Draft"}
        self.assertEqual(assistant.simulate_create(request,records)["status"],201)
        self.assertEqual(assistant.simulate_create(request,records)["status"],200)
        self.assertEqual(assistant.simulate_create({**request,"title":"Changed"},records)["status"],409)
        self.assertEqual(len(records),1)

class BankPreservationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.connection=initialise_database(Path(self.temp.name)/"learner.db")
    def tearDown(self):
        self.connection.close();self.temp.cleanup()

    def add(self,version,score=100,passed=1):
        c=self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES ('analytics-final','{}',?,?,'fixture','fixture','submitted',?)",(score,passed,json.dumps({"bank_version":version})))
        self.connection.commit()
        return c.lastrowid

    def test_old_passes_are_retained_but_do_not_satisfy_new_awards(self):
        old=self.add(1)
        before=dict(self.connection.execute("SELECT * FROM assessment_attempts WHERE id=?",(old,)).fetchone())
        self.assertNotIn("analytics-final",grading.current_assessment_scores(self.connection))
        new=self.add(2,80)
        self.assertEqual(grading.current_assessment_scores(self.connection)["analytics-final"],80)
        self.assertEqual(dict(self.connection.execute("SELECT * FROM assessment_attempts WHERE id=?",(old,)).fetchone()),before)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM assessment_attempts").fetchone()[0],2)
        self.assertGreater(new,old)

    def test_public_question_projection_preserves_internal_snapshot(self):
        q=next(q for a in read(CONTENT_DIR/"assessments/starter_assessments.json")["assessments"]for q in a["questions"]if q["type"]=="python_code")
        original=json.dumps(q,sort_keys=True)
        public=services._public_question(q)
        self.assertNotIn("correct_answers",public)
        self.assertNotIn("cases",public["metadata"]["function_contract"])
        self.assertEqual(json.dumps(q,sort_keys=True),original)


    def test_private_history_reports_original_bank_without_regrading(self):
        old=self.add(1,75)
        new=self.add(2,80)
        from backend.transport import InProcessHandler
        handler=InProcessHandler(Path(self.temp.name)/"learner.db","/api/assessments/analytics-final/history")
        self.assertEqual(handler.status,200)
        rows=json.loads(handler.wfile.getvalue())
        self.assertEqual([(x["id"],x["bank_version"],x["score"])for x in rows],[(new,2,80),(old,1,75)])
        self.assertFalse(any("assessment_snapshot_json" in x or "answers_json" in x for x in rows))

    def test_issuance_selects_current_evidence_even_if_a_later_old_attempt_exists(self):
        from tests.test_certificates import CertificateTests
        helper=CertificateTests()
        helper.connection=self.connection
        helper.complete_course("python")
        current=self.connection.execute("SELECT id FROM assessment_attempts WHERE assessment_id='foundations-tool-checkpoint'").fetchone()[0]
        self.connection.execute("INSERT INTO assessment_attempts(assessment_id,answers_json,score,passed,started_at,submitted_at,status,assessment_snapshot_json) VALUES ('foundations-tool-checkpoint','{}',100,1,'old','old','submitted',?)",(json.dumps({"bank_version":1}),))
        self.connection.commit()
        record=certificates.issue(self.connection,CONTENT_DIR,"python","Synthetic Learner")
        evidence=record["certificate"]["evidence"]["assessments"][0]
        self.assertEqual(evidence["id"],current)
        self.assertEqual(evidence["bank_version"],2)
        self.assertEqual(evidence["required_bank_version"],2)
        self.assertEqual(len(evidence["snapshot_sha256"]),64)
        self.assertEqual(record["certificate"]["policy_version"],3)
