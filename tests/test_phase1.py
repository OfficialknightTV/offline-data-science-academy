import json
import sqlite3
import shutil
import zipfile
import tempfile
import threading
import unittest
import warnings
from datetime import UTC, datetime, timedelta
from unittest import mock
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend.app import create_server
from backend.config import CONTENT_DIR
from backend.content_loader import ContentValidationError, seed_assessments, seed_capstones, seed_curriculum, seed_exercises, seed_projects, validate_assessments, validate_capstones, validate_content, validate_datasets, validate_exercises, validate_projects
from backend.database import connect, migrate
from backend import services
from backend.safe_runner import run
from backend.sql_runner import run as run_sql
from backend import jupyter
from scripts.academy_health import check as health_check
from scripts.content_qa import check as content_qa_check
from scripts.backup_learner_data import create_backup
import scripts.backup_learner_data as backup_module
from scripts.restore_learner_data import restore_backup


class DatabaseAndProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "academy.db"
        self.connection = connect(self.path)
        migrate(self.connection)
        seed_curriculum(self.connection, CONTENT_DIR)
        seed_exercises(self.connection, CONTENT_DIR)
        seed_assessments(self.connection, CONTENT_DIR)
        seed_projects(self.connection, CONTENT_DIR)
        seed_capstones(self.connection, CONTENT_DIR)

    def tearDown(self):
        self.connection.close(); self.temp.cleanup()

    def test_curriculum_loads(self):
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM curriculum_levels").fetchone()[0], len(json.loads((CONTENT_DIR/"curriculum/catalog.json").read_text(encoding="utf-8"))["levels"]))
        authored, _ = validate_content(CONTENT_DIR)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM lessons").fetchone()[0], len(authored["lessons"]))
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM modules").fetchone()[0], len(json.loads((CONTENT_DIR/"curriculum/catalog.json").read_text(encoding="utf-8"))["modules"]))
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM units").fetchone()[0], len(json.loads((CONTENT_DIR/"curriculum/catalog.json").read_text(encoding="utf-8"))["units"]))
        self.assertEqual(self.connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0], 18)

    def test_completion_updates_dashboard(self):
        self.assertTrue(services.complete_lesson(self.connection, "fnd-files-and-directories"))
        summary = services.dashboard(self.connection)
        self.assertEqual(summary["completed_lessons"], 1)
        self.assertEqual(summary["progress_percent"], round(100 / summary["total_lessons"]))

    def test_lesson_has_structured_content(self):
        services.complete_lesson(self.connection, "fnd-files-and-directories")
        services.submit_exercise(self.connection, "terminal-path-choice", "a")
        services.complete_lesson(self.connection, "fnd-terminal")
        services.complete_lesson(self.connection, "py-install-and-run")
        lesson = services.get_lesson(self.connection, CONTENT_DIR, "py-variables")
        self.assertIn("Variables", lesson["body"])
        self.assertEqual(len(lesson["objectives"]), 3)

    def test_prerequisites_lock_lessons_and_completion(self):
        locked = services.get_lesson(self.connection, CONTENT_DIR, "py-variables")
        self.assertTrue(locked["locked"])
        self.assertIn("py-install-and-run", locked["missing_prerequisites"])
        self.assertFalse(services.complete_lesson(self.connection, "py-variables"))

    def test_linked_practice_is_required_and_released_ml_lessons_have_real_content(self):
        self.assertTrue(services.complete_lesson(self.connection, "fnd-files-and-directories"))
        self.assertFalse(services.complete_lesson(self.connection, "fnd-terminal"))
        self.assertTrue(services.submit_exercise(self.connection, "terminal-path-choice", "a")["correct"])
        self.assertTrue(services.complete_lesson(self.connection, "fnd-terminal"))
        lesson = services.get_lesson(self.connection, CONTENT_DIR, "ml-classical-model-choice")
        self.assertNotIn("not released", lesson.get("message", ""))
        self.assertEqual(lesson["id"], "ml-classical-model-choice")

    def test_lesson_linked_exercises_are_locked_until_prerequisites_are_complete(self):
        locked = services.get_exercise(self.connection, "python-net-sales")
        self.assertTrue(locked["locked"])
        self.assertIn("py-install-and-run", locked["missing_prerequisites"])
        global_practice = services.get_exercise(self.connection, "sql-stationery-products")
        self.assertFalse(global_practice.get("locked", False))

    def test_released_lesson_exercises_are_visible_after_prerequisites(self):
        for lesson_id in ("fnd-files-and-directories", "fnd-terminal", "py-install-and-run", "py-variables", "py-conditionals", "py-loops", "py-functions", "py-debugging", "vscode-first-project", "git-first-repository", "sql-select-and-filter", "math-rates-and-averages", "stats-variation-and-samples", "analysis-cleaning-and-kpis", "viz-honest-chart-choice", "sql-group-and-summarize", "sql-having-and-validate", "sql-join-relational-tables", "ml-frame-a-learning-problem", "ml-classical-model-choice"):
            self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, 'test', 'test')", (lesson_id,))
        self.connection.commit()
        available = services.get_exercise(self.connection, "ml-task-type-baseline")
        self.assertFalse(available.get("locked", False))
        self.assertNotIn("not released", available.get("message", ""))
        self.assertIn("ml-task-type-baseline", {item["id"] for item in services.list_exercises(self.connection)})
        attempts_before = self.connection.execute("SELECT COUNT(*) FROM exercise_attempts WHERE exercise_id='ml-task-type-baseline'").fetchone()[0]
        submission = services.submit_exercise(self.connection, "ml-task-type-baseline", "a", enforce_access=True)
        self.assertTrue(submission["correct"])
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM exercise_attempts WHERE exercise_id='ml-task-type-baseline'").fetchone()[0], attempts_before + 1)

    def test_curriculum_content_is_validated(self):
        curriculum, catalog = validate_content(CONTENT_DIR)
        self.assertTrue(set(range(19)) <= {level["number"] for level in catalog["levels"]})
        self.assertGreaterEqual(len(curriculum["lessons"]), 25)

    def test_advanced_statistics_cluster_is_sequenced_and_has_independent_practical_evidence(self):
        curriculum, _ = validate_content(CONTENT_DIR)
        lessons = {lesson["id"]: lesson for lesson in curriculum["lessons"]}
        sequence = {lesson_id: lesson["sequence"] for lesson_id, lesson in lessons.items()}
        self.assertEqual(lessons["stats-distributions-and-uncertainty"]["prerequisites"], ["stats-variation-and-samples"])
        self.assertEqual(lessons["stats-confidence-intervals"]["prerequisites"], ["stats-distributions-and-uncertainty"])
        self.assertEqual(lessons["stats-hypothesis-tests-and-experiments"]["prerequisites"], ["stats-confidence-intervals"])
        self.assertLess(sequence["stats-distributions-and-uncertainty"], sequence["stats-confidence-intervals"])
        self.assertLess(sequence["stats-confidence-intervals"], sequence["stats-hypothesis-tests-and-experiments"])
        exercises = {item["id"]: item for item in validate_exercises(CONTENT_DIR)}
        self.assertEqual(exercises["stats-independent-channel-rates"]["guidance_level"], "independent")
        assessment = next(item for item in validate_assessments(CONTENT_DIR) if item["id"] == "advanced-statistical-reasoning-checkpoint")
        self.assertEqual(set(assessment["required_question_ids"]), {"interval-practical", "rate-comparison-practical"})

    def test_applied_ml_cluster_has_fresh_practical_checkpoint(self):
        curriculum, _ = validate_content(CONTENT_DIR)
        lesson_ids = {lesson["id"] for lesson in curriculum["lessons"]}
        self.assertTrue({"ml-splits-and-leakage", "ml-confusion-matrix-and-thresholds", "ml-reproducible-evaluation"} <= lesson_ids)
        assessment = next(item for item in validate_assessments(CONTENT_DIR) if item["id"] == "ml-evaluation-practical-checkpoint")
        self.assertEqual(assessment["required_question_ids"], ["ml-checkpoint-metrics"])
        practical = next(item for item in assessment["questions"] if item["id"] == "ml-checkpoint-metrics")
        self.assertEqual(practical["metadata"]["expected_output"], "0.82\n0.86")

    def test_time_series_cluster_has_order_aware_executable_baseline(self):
        curriculum, _ = validate_content(CONTENT_DIR)
        lessons = {lesson["id"]: lesson for lesson in curriculum["lessons"]}
        self.assertEqual(lessons["ts-ordered-observations"]["prerequisites"], ["ml-reproducible-evaluation"])
        self.assertEqual(lessons["ts-baseline-forecast"]["prerequisites"], ["ts-ordered-observations"])
        exercise = next(item for item in validate_exercises(CONTENT_DIR) if item["id"] == "ts-baseline-mae")
        self.assertEqual(run(exercise["solution"]), (True, "4.67"))
        checkpoint = next(item for item in validate_assessments(CONTENT_DIR) if item["id"] == "time-series-baseline-checkpoint")
        self.assertEqual(checkpoint["required_question_ids"], ["ts-checkpoint-mae"])
        self.assertEqual(next(q for q in checkpoint["questions"] if q["id"] == "ts-checkpoint-mae")["metadata"]["expected_output"], "6.33")

    def test_content_qa_checks_links_released_prerequisites_and_exercise_datasets(self):
        issues, coverage = content_qa_check(CONTENT_DIR)
        self.assertEqual(issues, [])
        self.assertGreaterEqual(coverage["lessons"], 1)
        self.assertGreaterEqual(coverage["exercises"], 1)
        self.assertGreaterEqual(coverage["exercise_dataset_links"], 1)
        self.assertEqual(coverage["exercise_dataset_links"], 12)
        copied = Path(self.temp.name) / "content-qa"
        shutil.copytree(CONTENT_DIR, copied)
        lesson_path = copied / "lessons" / "foundations" / "files-and-directories.md"
        lesson_path.write_text(lesson_path.read_text(encoding="utf-8") + "\n[Missing local page](missing-page.md)\n", encoding="utf-8")
        issues, _ = content_qa_check(copied)
        self.assertTrue(any("broken local Markdown link" in issue for issue in issues))
        lesson_path.write_text(lesson_path.read_text(encoding="utf-8").replace("\n[Missing local page](missing-page.md)\n", "\n"), encoding="utf-8")
        exercise_path = copied / "exercises" / "starter_exercises.json"
        exercise_document = json.loads(exercise_path.read_text(encoding="utf-8"))
        exercise_document["exercises"][0]["dataset_ids"] = ["missing-dataset"]
        exercise_path.write_text(json.dumps(exercise_document), encoding="utf-8")
        issues, _ = content_qa_check(copied)
        self.assertTrue(any("unknown datasets" in issue for issue in issues))

    def test_beginner_tool_sequence_follows_python_foundations(self):
        curriculum, _ = validate_content(CONTENT_DIR)
        sequence = {lesson["id"]: lesson["sequence"] for lesson in curriculum["lessons"]}
        self.assertLess(sequence["py-debugging"], sequence["vscode-first-project"])
        self.assertLess(sequence["vscode-first-project"], sequence["git-first-repository"])
        self.assertGreaterEqual(len(validate_exercises(CONTENT_DIR)), 5)

    def test_content_validator_rejects_lesson_in_wrong_level_unit(self):
        copied = Path(self.temp.name) / "content"
        shutil.copytree(CONTENT_DIR, copied)
        curriculum_path = copied / "curriculum" / "curriculum.json"
        curriculum = json.loads(curriculum_path.read_text(encoding="utf-8"))
        curriculum["lessons"][0]["level_id"] = "python"
        curriculum_path.write_text(json.dumps(curriculum), encoding="utf-8")
        with self.assertRaises(ContentValidationError): validate_content(copied)

    def test_exercise_validator_rejects_missing_grader_metadata_and_unknown_lesson(self):
        copied = Path(self.temp.name) / "content-exercises"
        shutil.copytree(CONTENT_DIR, copied)
        exercise_path = copied / "exercises" / "analyst_path_exercises.json"
        exercises = json.loads(exercise_path.read_text(encoding="utf-8"))
        exercises["exercises"][0]["metadata"].pop("expected_output")
        exercise_path.write_text(json.dumps(exercises), encoding="utf-8")
        with self.assertRaises(ContentValidationError): validate_exercises(copied)
        exercises["exercises"][0]["metadata"]["expected_output"] = "24.0"
        exercises["exercises"][0]["lesson_id"] = "missing-lesson"
        exercise_path.write_text(json.dumps(exercises), encoding="utf-8")
        with self.assertRaises(ContentValidationError): validate_exercises(copied)

    def test_exercise_validator_rejects_ambiguous_or_malformed_runtime_contracts(self):
        copied = Path(self.temp.name) / "content-exercise-contracts"
        shutil.copytree(CONTENT_DIR, copied)
        exercise_path = copied / "exercises" / "starter_exercises.json"
        base = json.loads(exercise_path.read_text(encoding="utf-8"))

        def validate_mutation(mutate):
            document = json.loads(json.dumps(base))
            mutate(document["exercises"])
            exercise_path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ContentValidationError):
                validate_exercises(copied)

        def by_id(items, identifier):
            return next(item for item in items if item["id"] == identifier)

        with self.subTest("standalone marker"):
            validate_mutation(lambda items: by_id(items, "sql-stationery-products").pop("standalone"))
        with self.subTest("duplicate option ids"):
            validate_mutation(lambda items: by_id(items, "terminal-path-choice")["metadata"]["options"].append({"id": "a", "text": "Duplicate"}))
        with self.subTest("non-string accepted answer"):
            validate_mutation(lambda items: by_id(items, "python-boolean-check")["metadata"].__setitem__("accepted_answers", [True]))
        with self.subTest("invalid mastery weight"):
            validate_mutation(lambda items: by_id(items, "python-net-sales").__setitem__("mastery_weight", 0))
        with self.subTest("invalid SQL row shape"):
            validate_mutation(lambda items: by_id(items, "sql-stationery-products")["metadata"].__setitem__("expected_rows", [["Notebook"]]))

    def test_reseed_retires_removed_exercises_without_erasing_attempt_history(self):
        services.submit_exercise(self.connection, "terminal-path-choice", "a")
        copied = Path(self.temp.name) / "content-retired-exercise"
        shutil.copytree(CONTENT_DIR, copied)
        exercise_path = copied / "exercises" / "starter_exercises.json"
        document = json.loads(exercise_path.read_text(encoding="utf-8"))
        document["exercises"] = [item for item in document["exercises"] if item["id"] != "terminal-path-choice"]
        exercise_path.write_text(json.dumps(document), encoding="utf-8")
        seed_exercises(self.connection, copied)
        self.assertIsNone(services.get_exercise(self.connection, "terminal-path-choice"))
        self.assertEqual(self.connection.execute("SELECT active FROM exercises WHERE id='terminal-path-choice'").fetchone()["active"], 0)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM exercise_attempts WHERE exercise_id='terminal-path-choice'").fetchone()[0], 1)
        self.assertTrue(services.complete_lesson(self.connection, "fnd-files-and-directories"))
        self.assertTrue(services.complete_lesson(self.connection, "fnd-terminal"))

    def test_available_level_requires_authored_lesson(self):
        copied = Path(self.temp.name) / "content-available"
        shutil.copytree(CONTENT_DIR, copied)
        catalog_path = copied / "curriculum" / "catalog.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["levels"].append({"id": "unreleased-test-level", "number": 99, "title": "Unreleased test level", "description": "Intentional validation fixture.", "status": "available"})
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        with self.assertRaises(ContentValidationError): validate_content(copied)

    def test_ml_engineering_checkpoint_workflow(self):
        checkpoint = "ml-engineering-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('mle-model-comparison-records', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {"mle-checkpoint-units": "b", "mle-checkpoint-selection": "a", "mle-checkpoint-application": "print(0)"}
        failed = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertFalse(failed["passed"])
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers["mle-checkpoint-application"] = "center = sum([5, 10, 15]) / 3\nprint(center)\nfor value in [12, 13, 19]:\n    if value - center >= 3:\n        print(1)\n    else:\n        print(0)"
        passed = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((passed["score"], passed["passed"]), (100, True))
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM assessment_attempts WHERE assessment_id=?", (checkpoint,)).fetchone()[0], 2)

    def test_nlp_checkpoint_workflow(self):
        checkpoint = "nlp-foundations-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('nlp-error-analysis', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "nlp-checkpoint-label-timing": "b", "nlp-checkpoint-error-review": "a",
            "nlp-checkpoint-route": "tokens = ['where', 'is', 'my', 'refund']\nrefund = 0\nlate = 0\nfor token in tokens:\n    if token == 'refund':\n        refund = refund + 1\n    if token == 'late':\n        late = late + 1\nprint(refund)\nprint(late)\nif refund > 0:\n    print('refund-review')\nelse:\n    print('general-review')",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_deep_learning_checkpoint_workflow(self):
        checkpoint = "deep-learning-foundations-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('dl-loss-validation-overfitting', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "dl-checkpoint-output": "b", "dl-checkpoint-final-test": "b",
            "dl-checkpoint-mae": "actual = [5, 9, 14]\nprediction = [7, 8, 13]\ntotal = 0\nfor index in range(len(actual)):\n    error = actual[index] - prediction[index]\n    if error < 0:\n        error = -error\n    total = total + error\nprint(round(total / len(actual), 2))",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_ai_modern_ml_checkpoint_workflow(self):
        checkpoint = "ai-modern-ml-retrieval-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('ai-retrieval-evaluation-and-safety', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "ai-checkpoint-source-boundary": "b", "ai-checkpoint-truth-boundary": "a",
            "ai-checkpoint-coverage": "relevant = ['a', 'c']\nretrieved = ['b', 'c']\ncovered = 0\nfor item in retrieved:\n    for target in relevant:\n        if item == target:\n            covered = covered + 1\nprint(covered)\nprint(len(relevant))\nif covered < len(relevant):\n    print('review-required')\nelse:\n    print('evidence-present')",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_data_engineering_checkpoint_workflow(self):
        checkpoint = "data-engineering-foundations-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('eng-provenance-manifests-and-reruns', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "eng-checkpoint-contract": "b", "eng-checkpoint-rerun": "a",
            "eng-checkpoint-manifest": "input_count = 9\naccepted_count = 6\nrejected_count = 3\npublished_count = 6\nif input_count == accepted_count + rejected_count and accepted_count == published_count:\n    print('manifest-ready')\nelse:\n    print('manifest-incomplete')",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_mlops_checkpoint_workflow(self):
        checkpoint = "mlops-foundations-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('mlops-rollback-and-incident-records', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "mlops-checkpoint-signal": "a", "mlops-checkpoint-incident": "b",
            "mlops-checkpoint-release": "model_version = 1\nfeature_contract = 1\nevaluation = 1\napproval = 0\nif model_version == 1 and feature_contract == 1 and evaluation == 1 and approval == 1:\n    print('release-record-complete')\nelse:\n    print('release-hold')",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_professional_checkpoint_workflow(self):
        checkpoint = "professional-practice-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('pro-ethical-review-and-communication', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "pro-checkpoint-interpretation": "b", "pro-checkpoint-review": "a",
            "pro-checkpoint-evidence": "total = 16\ncompleted = 11\nmissing = 3\nduplicates = 2\nif total == completed + missing + duplicates:\n    print('evidence-ready')\nelse:\n    print('investigate-data')",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_portfolio_checkpoint_workflow(self):
        checkpoint = "portfolio-career-evidence-checkpoint"
        with self.assertRaises(ValueError):
            services.start_assessment_attempt(self.connection, checkpoint)
        self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('portfolio-review-and-interview-evidence', 'test', 'test')")
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, checkpoint)
        answers = {
            "portfolio-checkpoint-claim": "b", "portfolio-checkpoint-sharing": "a",
            "portfolio-checkpoint-evidence": "required_fields = 6\ndocumented_fields = 6\nif documented_fields == required_fields:\n    print('evidence-complete')\nelse:\n    print('evidence-gap')",
        }
        result = services.submit_assessment(self.connection, checkpoint, answers, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"]), (100, True))

    def test_fill_blank_and_true_false_are_graded(self):
        self.assertTrue(services.submit_exercise(self.connection, "python-boolean-check", "TRUE")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "python-print-fill-blank", "print")["correct"])

    def test_assessment_persists_score_and_hides_answers(self):
        for lesson_id in ("git-first-repository", "sql-select-and-filter"):
            self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, 'test', 'test')", (lesson_id,))
        self.connection.commit()
        assessment = services.get_assessment(self.connection, "foundations-tool-checkpoint")
        self.assertNotIn("correct_answers", assessment["questions"][0])
        result = services.submit_assessment(self.connection, "foundations-tool-checkpoint", {"terminal-command":"a", "python-script":"python", "git-offline":"true", "python-independent-total":"values = [7, 11, 4]\nprint(sum(values))", "sql-independent-filter":"SELECT name FROM products WHERE category = 'Stationery' ORDER BY name"})
        self.assertEqual((result["score"], result["passed"]), (100, True))
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM assessment_attempts").fetchone()[0], 1)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM mastery_evidence WHERE source_type='assessment_question'").fetchone()[0], 0)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM mastery_evidence WHERE source_type='assessment_practical'").fetchone()[0], 2)

    def test_assessment_attempt_lifecycle_is_single_active_and_persists_question_results(self):
        for lesson_id in ("git-first-repository", "sql-select-and-filter"):
            self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, 'test', 'test')", (lesson_id,))
        self.connection.commit()
        first = services.start_assessment_attempt(self.connection, "foundations-tool-checkpoint")
        second = services.start_assessment_attempt(self.connection, "foundations-tool-checkpoint")
        self.assertEqual(first["attempt_id"], second["attempt_id"])
        self.assertEqual(first["status"], "in_progress")
        result = services.submit_assessment(self.connection, "foundations-tool-checkpoint", {"terminal-command": "a"}, first["attempt_id"])
        self.assertEqual(result["status"], "submitted")
        attempt = self.connection.execute("SELECT status, started_at, submitted_at FROM assessment_attempts WHERE id=?", (first["attempt_id"],)).fetchone()
        self.assertEqual(attempt["status"], "submitted")
        self.assertTrue(attempt["started_at"] and attempt["submitted_at"])
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM assessment_attempt_question_results WHERE assessment_attempt_id=?", (first["attempt_id"],)).fetchone()[0], 5)
        with self.assertRaises(ValueError):
            services.submit_assessment(self.connection, "foundations-tool-checkpoint", {}, first["attempt_id"])
        with self.assertRaises(ValueError):
            services.submit_assessment(self.connection, "foundations-tool-checkpoint", {"unknown": "answer"})

    def test_assessment_expiry_is_enforced_by_the_local_server_clock(self):
        for lesson_id in ("git-first-repository", "sql-select-and-filter"):
            self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, 'test', 'test')", (lesson_id,))
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, "foundations-tool-checkpoint")
        self.assertIn("expires_at", started)
        self.assertEqual(started["assessment"]["duration_minutes"], 45)
        old = (datetime.now(UTC) - timedelta(minutes=46)).isoformat()
        self.connection.execute("UPDATE assessment_attempts SET started_at=? WHERE id=?", (old, started["attempt_id"]))
        self.connection.commit()
        expired = services.submit_assessment(self.connection, "foundations-tool-checkpoint", {}, started["attempt_id"])
        self.assertEqual((expired["status"], expired["score"], expired["passed"]), ("expired", 0, False))
        recorded = self.connection.execute("SELECT status, score, passed, submitted_at FROM assessment_attempts WHERE id=?", (started["attempt_id"],)).fetchone()
        self.assertEqual((recorded["status"], recorded["score"], recorded["passed"]), ("submitted", 0, 0))
        self.assertTrue(recorded["submitted_at"])
        restarted = services.start_assessment_attempt(self.connection, "foundations-tool-checkpoint")
        self.assertNotEqual(restarted["attempt_id"], started["attempt_id"])

    def test_assessment_attempt_uses_its_immutable_opened_version(self):
        for lesson_id in ("git-first-repository", "sql-select-and-filter"):
            self.connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, 'test', 'test')", (lesson_id,))
        self.connection.commit()
        started = services.start_assessment_attempt(self.connection, "foundations-tool-checkpoint")
        snapshot = json.loads(self.connection.execute("SELECT assessment_snapshot_json FROM assessment_attempts WHERE id=?", (started["attempt_id"],)).fetchone()[0])
        self.assertEqual(snapshot["title"], "Foundations and Early Practice Checkpoint")
        changed_questions = json.loads(self.connection.execute("SELECT questions_json FROM assessments WHERE id='foundations-tool-checkpoint'").fetchone()[0])
        changed_questions[0]["correct_answers"] = ["b"]
        self.connection.execute("UPDATE assessments SET title='Changed after start', passing_score=100, questions_json=? WHERE id='foundations-tool-checkpoint'", (json.dumps(changed_questions),))
        self.connection.commit()
        result = services.submit_assessment(self.connection, "foundations-tool-checkpoint", {"terminal-command": "a"}, started["attempt_id"])
        self.assertEqual((result["score"], result["passed"], result["passing_score"]), (20, False, 70))

    def test_assessment_is_locked_until_declared_prerequisites_are_complete(self):
        locked = services.get_assessment(self.connection, "foundations-tool-checkpoint")
        self.assertTrue(locked["locked"])
        self.assertIn("git-first-repository", locked["missing_prerequisites"])
        with self.assertRaises(ValueError):
            services.submit_assessment(self.connection, "foundations-tool-checkpoint", ["not", "an", "object"])

    def test_assessment_validator_rejects_invalid_correct_option(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "assessments").mkdir()
            (root / "assessments" / "starter_assessments.json").write_text(json.dumps({"assessments":[{"id":"bad","title":"Bad","scope":"x","passing_score":70,"duration_minutes":45,"instructions":"x","prerequisite_lesson_ids":[],"required_question_ids":["q"],"questions":[{"id":"q","type":"multiple_choice","skill_id":"skill","prompt":"Choose","options":[{"id":"a","text":"A"},{"id":"b","text":"B"}],"correct_answers":["missing"]}]}]}), encoding="utf-8")
            with self.assertRaises(ContentValidationError):
                validate_assessments(root)

    def test_assessment_validator_requires_required_questions_to_be_practical(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "assessments").mkdir()
            (root / "assessments" / "starter_assessments.json").write_text(
                json.dumps({"assessments": [{
                    "id": "bad-required-question", "title": "Bad", "scope": "x",
                    "passing_score": 70, "duration_minutes": 45, "instructions": "x",
                    "prerequisite_lesson_ids": [], "required_question_ids": ["recall"],
                    "questions": [{
                        "id": "recall", "type": "multiple_choice", "skill_id": "skill",
                        "prompt": "Choose", "options": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}],
                        "correct_answers": ["a"],
                    }],
                }]}), encoding="utf-8"
            )
            with self.assertRaises(ContentValidationError):
                validate_assessments(root)

    def test_dataset_catalog_and_preview_are_local_and_valid(self):
        self.assertEqual(validate_datasets(CONTENT_DIR)[0]["id"], "starter-sales")
        dataset = services.get_dataset(CONTENT_DIR, "starter-sales")
        self.assertEqual(len(dataset["preview"]), 6)
        self.assertIn("Synthetic", dataset["readme"])
        self.assertEqual(
            {item["id"] for item in validate_datasets(CONTENT_DIR)},
            {
                "starter-sales", "starter-student-performance", "starter-movie-catalog",
                "starter-customer-churn", "starter-customer-segments", "starter-fraud-review",
                "starter-marketing-campaigns", "starter-sales-forecast", "starter-credit-risk",
                "shop-worked-sales-v1", "shop-worked-products-v1",
                "shop-guided-sales-v1", "shop-guided-products-v1",
                "shop-independent-sales-v1", "shop-independent-products-v1",
                "shop-difficult-sales-v1", "shop-difficult-products-v1",
                "sql-worked-orders-v1", "sql-worked-prices-v1",
                "sql-guided-orders-v1", "sql-guided-prices-v1",
                "sql-independent-orders-v1", "sql-independent-prices-v1",
                "sql-difficult-orders-v1", "sql-difficult-prices-v1",
            },
        )
        self.assertEqual(len(services.get_dataset(CONTENT_DIR, "starter-student-performance")["preview"]), 8)
        self.assertEqual(len(services.get_dataset(CONTENT_DIR, "starter-movie-catalog")["preview"]), 8)

    def test_beginner_project_domains_are_available_with_local_data(self):
        projects = {project["id"]: project for project in validate_projects(CONTENT_DIR)}
        self.assertTrue({"beginner-sales-analysis", "beginner-student-performance-analysis", "beginner-movie-catalog-analysis"} <= set(projects))
        self.assertEqual(projects["beginner-student-performance-analysis"]["dataset_ids"], ["starter-student-performance"])
        self.assertEqual(projects["beginner-movie-catalog-analysis"]["dataset_ids"], ["starter-movie-catalog"])
        listed = {project["id"] for project in services.list_projects(self.connection)}
        self.assertTrue({"beginner-sales-analysis", "beginner-student-performance-analysis", "beginner-movie-catalog-analysis"} <= listed)

    def test_intermediate_business_projects_cover_all_six_local_case_domains(self):
        projects = {project["id"]: project for project in validate_projects(CONTENT_DIR)}
        expected = {
            "intermediate-customer-churn-investigation": "starter-customer-churn",
            "intermediate-customer-segmentation-brief": "starter-customer-segments",
            "intermediate-fraud-review-triage": "starter-fraud-review",
            "intermediate-marketing-analysis-brief": "starter-marketing-campaigns",
            "intermediate-sales-forecast-baseline": "starter-sales-forecast",
            "intermediate-credit-risk-review": "starter-credit-risk",
        }
        self.assertTrue(set(expected) <= set(projects))
        for project_id, dataset_id in expected.items():
            project = projects[project_id]
            self.assertEqual(project["difficulty"], "intermediate")
            self.assertEqual(project["guidance_level"], "independent")
            self.assertEqual(project["dataset_ids"], [dataset_id])
            self.assertEqual(project["prerequisite_project_ids"], ["beginner-sales-analysis"])
            self.assertEqual({artifact["name"] for artifact in project["required_artifacts"]}, {"analysis", "brief"})
        listed = {project["id"]: project for project in services.list_projects(self.connection)}
        self.assertTrue(set(expected) <= set(listed))
        self.assertTrue(all(listed[project_id]["locked"] for project_id in expected))

    def test_intermediate_project_requires_distinct_analysis_and_brief_files(self):
        """A single Markdown file must not satisfy two separate evidence deliverables."""
        self.connection.execute("""INSERT INTO project_submissions(project_id, artifact_manifest_json, reflection, rubric_json, score, status, submitted_at)
            VALUES ('beginner-sales-analysis', '[]', 'verified prerequisite', '[]', 100, 'submitted', 'test')""")
        self.connection.commit()
        workspace = Path(self.temp.name) / "workspace"
        root = workspace / "projects" / "intermediate-customer-churn-investigation"
        root.mkdir(parents=True)
        (root / "combined.md").write_text("# Finding\nA cautious recommendation follows.\n## Limitation\nSynthetic sample only. " * 8, encoding="utf-8")
        reflection = "The churn rate is a descriptive metric for this local sample. A limitation is that the dataset is synthetic and cannot support a deployment decision."
        with self.assertRaisesRegex(ValueError, "Missing a valid 'brief' artifact"):
            services.submit_project(self.connection, "intermediate-customer-churn-investigation", ["combined.md"], reflection, workspace)

    def test_projects_and_capstones_have_anchored_human_review_rubrics(self):
        expected_ids = [
            "reproducibility",
            "metric-correctness",
            "evidence-and-interpretation",
            "recommendation-boundaries",
            "communication",
        ]
        for item in [*validate_projects(CONTENT_DIR), *validate_capstones(CONTENT_DIR)]:
            rubric = item["human_review_rubric"]
            self.assertEqual([criterion["id"] for criterion in rubric], expected_ids)
            self.assertTrue(next(criterion for criterion in rubric if criterion["id"] == "recommendation-boundaries")["critical_boundary"])
            for criterion in rubric:
                self.assertEqual(set(criterion["anchors"]), {"0", "1", "2", "3"})
                self.assertTrue(all(criterion["anchors"][score].strip() for score in criterion["anchors"]))

    def test_human_review_rubric_validation_rejects_missing_anchor(self):
        with tempfile.TemporaryDirectory() as temp:
            copied = Path(temp) / "content"
            shutil.copytree(CONTENT_DIR, copied)
            catalog_path = copied / "projects" / "catalog.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            del catalog["human_review_rubric"][0]["anchors"]["3"]
            catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
            with self.assertRaises(ContentValidationError):
                validate_projects(copied)

    def test_capstone_catalog_is_valid_and_locked_until_evidence_prerequisites(self):
        capstone_ids = {item["id"] for item in validate_capstones(CONTENT_DIR)}
        self.assertTrue({"portfolio-decision-ready-analysis", "portfolio-sql-decision-brief", "analytics-independent-brief"} <= capstone_ids)
        capstone = services.get_capstone(self.connection, "portfolio-decision-ready-analysis")
        self.assertTrue(capstone["locked"])
        self.assertIn("advanced-decision-ready-analysis", capstone["missing_project_prerequisites"])
        self.assertIn("foundations-tool-checkpoint", capstone["missing_assessment_prerequisites"])
        sql_capstone = services.get_capstone(self.connection, "portfolio-sql-decision-brief")
        self.assertTrue(sql_capstone["locked"])
        self.assertIn("intermediate-sql-sales-brief", sql_capstone["missing_project_prerequisites"])

    def test_career_practice_covers_sql_python_statistics_and_ml_interview_skills(self):
        career = services.career_content(CONTENT_DIR)
        practice_ids = {item["id"] for item in career["practice"]}
        self.assertTrue({"interview-sql-query-review", "interview-python-debugging", "interview-statistics-sample-limit", "interview-ml-deployment-boundaries"} <= practice_ids)
        for item in career["practice"]:
            self.assertTrue(item["deliverables"])
            self.assertTrue(item["evaluation_criteria"])

    def test_capstone_submission_requires_gates_and_snapshots_local_evidence(self):
        workspace = Path(self.temp.name) / "workspace"
        with self.assertRaises(ValueError):
            services.submit_capstone(self.connection, "portfolio-decision-ready-analysis", [], "", workspace)
        self.connection.execute("""INSERT INTO project_submissions(project_id, artifact_manifest_json, reflection, rubric_json, score, status, submitted_at)
            VALUES ('advanced-decision-ready-analysis', '[]', 'verified prerequisite', '[]', 100, 'submitted', 'test')""")
        self.connection.execute("""INSERT INTO assessment_attempts(assessment_id, answers_json, score, passed, started_at, submitted_at, status, assessment_snapshot_json)
            VALUES ('foundations-tool-checkpoint', '{}', 100, 1, 'test', 'test', 'submitted', '{}')""")
        self.connection.commit()
        capstone = services.get_capstone(self.connection, "portfolio-decision-ready-analysis")
        self.assertFalse(capstone["locked"])
        root = workspace / "capstones" / capstone["id"]
        root.mkdir(parents=True)
        (root / "analysis.md").write_text("# Reproducible analysis\n" + "Evidence and method. " * 12, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "distinct valid 'stakeholder_brief'"):
            services.submit_capstone(self.connection, capstone["id"], ["analysis.md"], "", workspace)
        (root / "stakeholder_brief.md").write_text("# Brief\n" + "Decision context and evidence. " * 10, encoding="utf-8")
        reflection = "This local evidence supports a cautious recommendation to collect more data before changing the process. A material limitation is the small synthetic sample, so the recommendation remains a scoped next step rather than a broad conclusion."
        submitted = services.submit_capstone(self.connection, capstone["id"], ["analysis.md", "stakeholder_brief.md"], reflection, workspace)
        self.assertEqual(submitted["status"], "submitted")
        self.assertEqual(len(submitted["artifacts"]), 2)
        self.assertIn("not a capstone pass", submitted["message"])

    def test_project_catalog_and_persisted_checklist_progress(self):
        self.assertEqual(validate_projects(CONTENT_DIR)[0]["id"], "beginner-sales-analysis")
        project = services.get_project(self.connection, "beginner-sales-analysis")
        self.assertEqual(project["status"], "not_started")
        locked_intermediate = services.get_project(self.connection, "intermediate-sql-sales-brief")
        self.assertTrue(locked_intermediate["locked"])
        self.assertEqual(locked_intermediate["missing_prerequisites"], ["beginner-sales-analysis"])
        checklist = {item: True for item in project["checklist"]}
        updated = services.update_project_progress(self.connection, project["id"], checklist, "Revenue is highest in the East region.", complete=True)
        self.assertEqual(updated["status"], "in_progress")
        workspace = Path(self.temp.name) / "workspace"
        artifact = workspace / "projects" / project["id"] / "analysis.md"
        artifact.parent.mkdir(parents=True)
        artifact.write_text("# Sales analysis\nRevenue by region shows East is highest.", encoding="utf-8")
        submission = services.submit_project(self.connection, project["id"], ["analysis.md"], "The East region has the highest revenue in this small dataset. A limitation is that the data is synthetic and covers a short period.", workspace)
        self.assertEqual(submission["status"], "submitted")
        self.assertEqual(submission["score"], 50)
        self.assertEqual(len(submission["artifacts"]), 1)
        self.assertIsNone(next(item for item in submission["rubric"] if item["id"] == "analysis-quality")["result"])
        self.assertEqual(services.get_project(self.connection, project["id"])["latest_submission"]["score"], 50)
        self.assertFalse(services.get_project(self.connection, "intermediate-sql-sales-brief")["locked"])
        with self.assertRaises(ValueError):
            services.submit_project(self.connection, project["id"], ["..\\outside.py"], "A limitation is stated, but no valid artifact is present.", workspace)
        self.assertEqual(len(services.list_projects(self.connection)), len(validate_projects(CONTENT_DIR)))
        intermediate = services.get_project(self.connection, "intermediate-sql-sales-brief")
        intermediate_root = workspace / "projects" / intermediate["id"]
        intermediate_root.mkdir(parents=True)
        (intermediate_root / "category_summary.sql").write_text("SELECT category, COUNT(*) AS product_count FROM products GROUP BY category;", encoding="utf-8")
        (intermediate_root / "brief.md").write_text("The category summary makes one row per category and supports a focused stock investigation. A limitation is that this small local lab does not represent current inventory demand.", encoding="utf-8")
        intermediate_submission = services.submit_project(self.connection, intermediate["id"], ["category_summary.sql", "brief.md"], "The category summary identifies the largest local product grouping. A limitation is that the training table is synthetic and has too few rows for an inventory decision.", workspace)
        self.assertEqual(intermediate_submission["status"], "submitted")
        self.assertEqual(len(intermediate_submission["artifacts"]), 2)
        self.assertFalse(services.get_project(self.connection, "advanced-decision-ready-analysis")["locked"])

    def test_human_review_is_append_only_and_anchored_to_submission_manifest(self):
        workspace = Path(self.temp.name) / "workspace"
        artifact = workspace / "projects" / "beginner-sales-analysis" / "analysis.md"
        artifact.parent.mkdir(parents=True)
        artifact.write_text("Finding: East leads. Recommendation: investigate. Limitation: synthetic data.", encoding="utf-8")
        services.submit_project(self.connection, "beginner-sales-analysis", ["analysis.md"],
                                "The finding is small. A limitation is synthetic data and needs a cautious recommendation.", workspace)
        submission_id = self.connection.execute("SELECT id FROM project_submissions ORDER BY id DESC LIMIT 1").fetchone()[0]
        review = services.submit_human_review(
            self.connection, "project", "beginner-sales-analysis", submission_id,
            "Local reviewer", "mentor", True, "needs_revision",
            [
                {"criterion": "reproducibility", "rating": 2, "comment": "The local files and method are documented with minor gaps."},
                {"criterion": "metric-correctness", "rating": 2, "comment": "The metric needs an explicit denominator and reproducible calculation."},
                {"criterion": "evidence-and-interpretation", "rating": 2, "comment": "The conclusion is mostly evidence-bound with stated uncertainty."},
                {"criterion": "recommendation-boundaries", "rating": 2, "comment": "The recommendation is cautious and names a human review boundary."},
                {"criterion": "communication", "rating": 2, "comment": "The main finding and limitation are easy to locate."},
            ],
            "The evidence is readable, but the learner should clarify the denominator before using this for a decision.", workspace)
        self.assertEqual(review["decision"], "needs_revision")
        self.assertTrue(review["self_attested"])
        self.assertEqual(len(review["artifact_manifest_sha256"]), 64)
        self.assertEqual(len(services.list_human_reviews(self.connection, "project", "beginner-sales-analysis", submission_id)), 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute("UPDATE human_submission_reviews SET notes='changed' WHERE id=?", (review["id"],))
        self.assertEqual(self.connection.execute("SELECT status FROM project_submissions WHERE id=?", (submission_id,)).fetchone()[0], "submitted")

    def test_human_review_rejects_out_of_scale_rating(self):
        self.connection.execute("""INSERT INTO project_submissions(project_id, artifact_manifest_json, reflection, rubric_json, score, status, submitted_at)
            VALUES (?, '[]', '', '[]', 0, 'submitted', 'now')""", ("beginner-sales-analysis",))
        submission_id = self.connection.execute("SELECT id FROM project_submissions ORDER BY id DESC LIMIT 1").fetchone()[0]
        rubric = [
            {"criterion": criterion, "rating": 2, "comment": "A sufficiently detailed anchored review observation."}
            for criterion in ("reproducibility", "metric-correctness", "evidence-and-interpretation", "recommendation-boundaries", "communication")
        ]
        rubric[0]["rating"] = 4
        with self.assertRaisesRegex(ValueError, "0-3"):
            services.submit_human_review(self.connection, "project", "beginner-sales-analysis", submission_id,
                                         "Reviewer", "mentor", True, "needs_revision", rubric,
                                         "This review records the reason the learner should revise the submitted evidence.")

    def test_local_notes_tags_and_search_persist(self):
        services.rebuild_search_index(self.connection, CONTENT_DIR)
        note = services.save_note(self.connection, CONTENT_DIR, None, "Revenue idea", "Compare sales revenue by region before making a chart.", "dataset", "starter-sales", ["Sales", "Review"])
        self.assertEqual(note["tags"], ["review", "sales"])
        results = services.search(self.connection, "revenue region")
        self.assertTrue(any(item["kind"] == "note" and item["reference_id"] == str(note["id"]) for item in results))
        self.assertTrue(services.delete_note(self.connection, CONTENT_DIR, note["id"]))
        self.assertFalse(any(item["kind"] == "note" for item in services.search(self.connection, "revenue region")))

    def test_local_notes_list_preserves_tags_and_attachment_type_for_filters(self):
        first = services.save_note(self.connection, CONTENT_DIR, None, "Sales note", "A local sales observation for filtering.", "dataset", "starter-sales", ["Sales"])
        second = services.save_note(self.connection, CONTENT_DIR, None, "Lesson note", "A local lesson observation for filtering.", "lesson", "fnd-files-and-directories", ["Review"])
        career = services.save_note(self.connection, CONTENT_DIR, None, "Career response", "A scoped response with evidence and a limitation.", "career_practice", "interview-sql-query-review", ["Career", "Evidence"])
        listed = {note["id"]: note for note in services.list_notes(self.connection)}
        self.assertEqual(listed[first["id"]]["tags"], ["sales"])
        self.assertEqual(listed[first["id"]]["target_type"], "dataset")
        self.assertEqual(listed[second["id"]]["tags"], ["review"])
        self.assertEqual(listed[second["id"]]["target_type"], "lesson")
        self.assertEqual(listed[career["id"]]["target_type"], "career_practice")
        updated = services.save_note(self.connection, CONTENT_DIR, career["id"], "Career response", "An improved scoped response with a limitation.", "career_practice", "interview-sql-query-review", ["Career", "Evidence"])
        self.assertEqual(updated["id"], career["id"])
        self.assertEqual(len([note for note in services.list_notes(self.connection) if note["target_type"] == "career_practice"]), 1)

    def test_recommendations_explain_next_lesson_and_weak_skill(self):
        actions = services.recommendations(self.connection)
        self.assertEqual(actions[-1]["lesson_id"], "fnd-files-and-directories")
        services.submit_exercise(self.connection, "python-net-sales", "print(0)")
        actions = services.recommendations(self.connection)
        weak = next(action for action in actions if action["type"] == "practice")
        self.assertEqual(weak["skill_id"], "run-script")
        self.assertIn("0%", weak["reason"])

    def test_notebook_template_is_valid_and_copied_to_learner_workspace(self):
        workspace = Path(self.temp.name) / "workspace"
        notebook = jupyter.generate_notebook("starter-sales-analysis", workspace)
        document = json.loads(notebook.read_text(encoding="utf-8"))
        self.assertEqual(document["nbformat"], 4)
        self.assertTrue(any(cell["cell_type"] == "code" for cell in document["cells"]))
        execution = jupyter.validate_template_execution()
        self.assertEqual((execution["code_cells"], execution["rows_loaded"]), (2, 6))

    def test_notebook_creation_never_overwrites_a_learner_copy(self):
        workspace = Path(self.temp.name) / "workspace"
        notebook = jupyter.generate_notebook("starter-sales-analysis", workspace)
        notebook.write_text('{"learner_work": true}', encoding="utf-8")
        with self.assertRaises(jupyter.NotebookAlreadyExistsError) as raised:
            jupyter.generate_notebook("starter-sales-analysis", workspace)
        self.assertIn("It was not changed", str(raised.exception))
        self.assertEqual(notebook.read_text(encoding="utf-8"), '{"learner_work": true}')

    def test_jupyter_launch_uses_local_executable_and_notebook_workspace(self):
        workspace = Path(self.temp.name) / "workspace"
        with mock.patch("backend.jupyter.shutil.which", return_value="C:/Tools/jupyter.exe"), mock.patch("backend.jupyter.subprocess.Popen") as launch:
            launch.return_value.pid = 42
            result = jupyter.launch(workspace)
        self.assertEqual(result["pid"], 42)
        command = launch.call_args.args[0]
        self.assertEqual(command[:2], ["C:/Tools/jupyter.exe", "notebook"])
        self.assertIn(str(workspace / "notebooks"), command[2])
        self.assertIn("--ip=127.0.0.1", command)
        self.assertEqual(launch.call_args.kwargs["creationflags"], getattr(jupyter.subprocess, "CREATE_NEW_CONSOLE", 0))
        self.assertIn("own local command window", result["message"])

    def test_solution_requires_attempts(self):
        self.assertFalse(services.can_reveal_solution(self.connection, "python-net-sales"))
        services.submit_exercise(self.connection, "python-net-sales", "print(0)")
        self.assertFalse(services.can_reveal_solution(self.connection, "python-net-sales"))
        services.submit_exercise(self.connection, "python-net-sales", "print(0)")
        self.assertTrue(services.can_reveal_solution(self.connection, "python-net-sales"))

    def test_real_python_attempt_creates_limited_mastery_evidence(self):
        result = services.submit_exercise(self.connection, "python-net-sales", "monthly_sales = 12500\nrefunds = 430\nprint(monthly_sales - refunds)")
        self.assertTrue(result["correct"])
        mastery = self.connection.execute("SELECT score, evidence_count FROM skill_mastery WHERE skill_id='run-script'").fetchone()
        self.assertEqual((mastery["score"], mastery["evidence_count"]), (100, 1))
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM mastery_evidence WHERE skill_id='run-script'").fetchone()[0], 1)
        summary = next(item for item in services.mastery_summary(self.connection) if item["skill_id"] == "run-script")
        self.assertEqual(summary["band"], "High evidence — qualification pending")
        self.assertFalse(summary["qualified"])

    def test_new_python_conditionals_and_loops_are_graded(self):
        conditional = services.submit_exercise(self.connection, "python-revenue-label", "revenue = 800\nif revenue >= 1000:\n    print('high revenue')\nelse:\n    print('standard revenue')")
        loop = services.submit_exercise(self.connection, "python-loop-order-target", "orders = [8, 12, 10, 5, 14]\ncount = 0\nfor order in orders:\n    if order >= 10:\n        count = count + 1\nprint(count)")
        function = services.submit_exercise(self.connection, "python-function-net-sales", "def net_sales(sales, refunds):\n    return sales - refunds\n\nprint(net_sales(200, 25))")
        debugged = services.submit_exercise(self.connection, "python-debug-total", "total = 0\nfor sale in [10, 20, 30]:\n    total = total + sale\nprint(total)")
        independent_function = services.submit_exercise(self.connection, "python-function-independent", "def average(first, second):\n    return (first + second) / 2\n\nprint(average(14, 22))")
        self.assertTrue(conditional["correct"])
        self.assertTrue(loop["correct"])
        self.assertTrue(function["correct"])
        self.assertTrue(debugged["correct"])
        self.assertTrue(independent_function["correct"])
        proficiency = self.connection.execute("SELECT score, evidence_count FROM tool_proficiencies WHERE tool_id='python' AND skill_id='loops'").fetchone()
        self.assertEqual((proficiency["score"], proficiency["evidence_count"]), (100, 1))

    def test_analyst_path_lessons_and_practice_are_locally_graded(self):
        lessons, catalog = validate_content(CONTENT_DIR)
        available = {level["id"] for level in catalog["levels"] if level["status"] == "available"}
        self.assertTrue({"mathematics", "statistics", "analysis", "visualization", "sql"} <= available)
        self.assertEqual({lesson["id"] for lesson in lessons["lessons"] if 13 <= lesson["sequence"] <= 19},
                         {"math-rates-and-averages", "stats-variation-and-samples", "analysis-cleaning-and-kpis", "viz-honest-chart-choice", "sql-group-and-summarize", "sql-having-and-validate", "sql-join-relational-tables"})
        self.assertTrue(services.submit_exercise(self.connection, "math-mean-shifts", "sales = [18, 24, 30]\nprint(sum(sales) / len(sales))")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "stats-sample-claim", "a")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "analysis-kpi-definition", "sum")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "viz-category-chart-choice", "a")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "sql-group-products-by-category", "SELECT category, COUNT(*) AS product_count FROM products GROUP BY category ORDER BY category")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "sql-having-category-threshold", "SELECT category, COUNT(*) AS product_count FROM products GROUP BY category HAVING COUNT(*) >= 2 ORDER BY category")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "sql-join-customer-orders", "SELECT c.customer_name, p.name AS product FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id JOIN products AS p ON p.product_id = o.product_id ORDER BY c.customer_name, p.name")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "analysis-starter-sales-grain", "a")["correct"])

    def test_ml_foundations_path_is_locally_graded(self):
        available = {level["id"] for level in validate_content(CONTENT_DIR)[1]["levels"] if level["status"] == "available"}
        self.assertIn("machine-learning", available)
        self.assertIn("classical-machine-learning", available)
        self.assertIn("machine-learning-evaluation", available)
        linked = {item["id"]: item for item in validate_exercises(CONTENT_DIR) if item.get("lesson_id") == "ml-frame-a-learning-problem"}
        self.assertEqual(linked["ml-identify-leakage"].get("tool_id"), None)
        self.assertEqual(linked["ml-prioritise-safety-error"].get("tool_id"), None)
        prerequisite_lessons = ("fnd-files-and-directories", "fnd-terminal", "py-install-and-run", "py-variables", "py-conditionals", "py-loops", "py-functions", "py-debugging", "vscode-first-project", "git-first-repository", "sql-select-and-filter", "math-rates-and-averages", "stats-variation-and-samples", "analysis-cleaning-and-kpis", "viz-honest-chart-choice", "sql-group-and-summarize", "sql-having-and-validate", "sql-join-relational-tables")
        self.connection.executemany("INSERT INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, 'test', 'test')", ((lesson_id,) for lesson_id in prerequisite_lessons))
        self.connection.commit()
        self.assertTrue(services.submit_exercise(self.connection, "ml-identify-leakage", "b")["correct"])
        self.assertFalse(services.complete_lesson(self.connection, "ml-frame-a-learning-problem"))
        self.assertTrue(services.submit_exercise(self.connection, "ml-prioritise-safety-error", "b")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "fraud-review-human-boundary", "a")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "credit-risk-responsible-boundary", "a")["correct"])
        self.assertTrue(services.complete_lesson(self.connection, "ml-frame-a-learning-problem"))
        self.assertFalse(services.get_exercise(self.connection, "ml-task-type-baseline").get("locked", False))
        self.assertTrue(services.submit_exercise(self.connection, "ml-build-majority-baseline", "counts = {'yes': 3, 'no': 2}\nmajority = 'yes' if counts['yes'] > counts['no'] else 'no'\nprint(majority)")["correct"])
        self.assertTrue(services.get_exercise(self.connection, "ml-calculate-accuracy")["locked"])
        self.connection.execute("INSERT INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES ('ml-classical-model-choice', 'test', 'test')")
        self.connection.commit()
        self.assertTrue(services.submit_exercise(self.connection, "ml-calculate-accuracy", "true_positive = 8\ntrue_negative = 9\nfalse_positive = 2\nfalse_negative = 1\nprint((true_positive + true_negative) / (true_positive + true_negative + false_positive + false_negative))")["correct"])
        self.assertTrue(services.submit_exercise(self.connection, "ml-evaluate-frozen-rule", "held_out = [(3, 'no'), (9, 'yes'), (6, 'yes'), (1, 'no')]\nthreshold = 5\ncorrect = 0\nfor value, actual in held_out:\n    prediction = 'yes' if value >= threshold else 'no'\n    if prediction == actual:\n        correct = correct + 1\nprint(correct / len(held_out))")["correct"])

    def test_assessment_requires_declared_practical_questions_to_pass(self):
        for lesson_id in ("git-first-repository", "sql-select-and-filter"):
            self.connection.execute("INSERT INTO lesson_progress(lesson_id, completed_at) VALUES (?, ?)", (lesson_id, "2026-01-01T00:00:00+00:00"))
        result = services.submit_assessment(self.connection, "foundations-tool-checkpoint", {
            "terminal-command": "a", "python-script": "python", "git-offline": "true",
            "python-independent-total": "print(0)", "sql-independent-filter": "SELECT name FROM products",
        })
        self.assertEqual(result["score"], 60)
        self.assertFalse(result["passed"])

    def test_safe_runner_rejects_file_access_but_runs_basic_code(self):
        self.assertEqual(run("print(2 + 3)"), (True, "5"))
        accepted, message = run("open('danger.txt', 'w')")
        self.assertFalse(accepted)
        self.assertIn("Only basic", message)

    def test_safe_runner_enforces_resource_learning_limits(self):
        accepted, message = run("for number in range(1001):\n    print(number)")
        self.assertFalse(accepted)
        self.assertIn("Loop limit", message)
        accepted, message = run("print(2 ** 11)")
        self.assertFalse(accepted)
        self.assertIn("Exponents", message)
        accepted, message = run("print('x' * 1001)")
        self.assertFalse(accepted)
        self.assertIn("Large repeated", message)
        accepted, message = run("count = 1000000\nprint('x' * count)")
        self.assertFalse(accepted)
        self.assertIn("Dynamic string", message)
        accepted, message = run("power = 20\nprint(2 ** power)")
        self.assertFalse(accepted)
        self.assertIn("Dynamic exponent", message)

    def test_sql_lab_is_read_only_and_disposable(self):
        succeeded, result = run_sql("SELECT name, price FROM products WHERE category = 'Stationery' ORDER BY price")
        self.assertTrue(succeeded)
        self.assertEqual(result["rows"], [["Notebook", 35.0], ["Pen set", 48.5]])
        succeeded, result = run_sql("DROP TABLE products")
        self.assertFalse(succeeded)
        self.assertIn("read-only", result["message"])
        succeeded, result = run_sql("SELECT COUNT(*) FROM products")
        self.assertTrue(succeeded)
        self.assertEqual(result["rows"], [[4]])

    def test_sql_exercise_grades_real_query(self):
        result = services.submit_exercise(self.connection, "sql-stationery-products", "SELECT name, price FROM products WHERE category = 'Stationery' ORDER BY price")
        self.assertTrue(result["correct"])
        self.assertEqual(result["output"]["rows"], [["Notebook", 35.0], ["Pen set", 48.5]])

    def test_backup_and_restore_round_trip(self):
        services.complete_lesson(self.connection, "fnd-files-and-directories")
        workspace = Path(self.temp.name) / "workspace"
        (workspace / "notebooks").mkdir(parents=True)
        (workspace / "notebooks" / "learner-work.ipynb").write_text('{"nbformat": 4}', encoding="utf-8")
        project_artifact = workspace / "projects" / "beginner-sales-analysis" / "analysis.md"
        project_artifact.parent.mkdir(parents=True)
        project_artifact.write_text("learner analysis with reproducible regional revenue notes", encoding="utf-8")
        submitted = services.submit_project(self.connection, "beginner-sales-analysis", ["analysis.md"], "The analysis identifies a small revenue pattern. A limitation is that the supplied data is synthetic and has a short time range.", workspace)
        self.assertEqual(submitted["status"], "submitted")
        archive = create_backup(self.path, Path(self.temp.name) / "backups", workspace)
        target = Path(self.temp.name) / "restored" / "academy.db"
        restored_workspace = Path(self.temp.name) / "restored-workspace"
        self.assertIsNone(restore_backup(archive, target, restored_workspace))
        restored = connect(target)
        try:
            self.assertEqual(restored.execute("SELECT COUNT(*) FROM lesson_progress WHERE completed_at IS NOT NULL").fetchone()[0], 1)
            manifest = json.loads(restored.execute("SELECT artifact_manifest_json FROM project_submissions").fetchone()[0])
            self.assertEqual(manifest[0]["sha256"], submitted["artifacts"][0]["sha256"])
        finally:
            restored.close()
        self.assertEqual((restored_workspace / "notebooks" / "learner-work.ipynb").read_text(encoding="utf-8"), '{"nbformat": 4}')
        self.assertEqual((restored_workspace / "projects" / "beginner-sales-analysis" / "analysis.md").read_text(encoding="utf-8"), "learner analysis with reproducible regional revenue notes")

    def test_backups_same_second_get_distinct_archive_names(self):
        class FixedDateTime:
            @classmethod
            def now(cls, _timezone):
                return datetime(2026, 9, 9, 12, 0, 0, tzinfo=UTC)

        destination = Path(self.temp.name) / "backups"
        with mock.patch.object(backup_module, "datetime", FixedDateTime):
            first = create_backup(self.path, destination)
            second = create_backup(self.path, destination)
        self.assertNotEqual(first, second)
        self.assertTrue(first.is_file())
        self.assertTrue(second.is_file())

    def test_restore_replaces_managed_workspace_snapshot_and_preserves_safety_archive(self):
        source_workspace = Path(self.temp.name) / "source-workspace"
        (source_workspace / "notebooks").mkdir(parents=True)
        (source_workspace / "notebooks" / "saved.ipynb").write_text("saved", encoding="utf-8")
        archive = create_backup(self.path, Path(self.temp.name) / "backups", source_workspace)
        restored_workspace = Path(self.temp.name) / "restored-workspace"
        (restored_workspace / "notebooks").mkdir(parents=True)
        (restored_workspace / "notebooks" / "newer.ipynb").write_text("newer", encoding="utf-8")
        (restored_workspace / "projects" / "new-project").mkdir(parents=True)
        (restored_workspace / "projects" / "new-project" / "notes.md").write_text("newer", encoding="utf-8")
        restore_backup(archive, Path(self.temp.name) / "restored.db", restored_workspace)
        self.assertEqual((restored_workspace / "notebooks" / "saved.ipynb").read_text(encoding="utf-8"), "saved")
        self.assertFalse((restored_workspace / "notebooks" / "newer.ipynb").exists())
        self.assertFalse((restored_workspace / "projects" / "new-project").exists())
        safety_archives = list(restored_workspace.parent.glob("academy.pre-restore-workspace-*.zip"))
        self.assertEqual(len(safety_archives), 1)
        with zipfile.ZipFile(safety_archives[0]) as bundle:
            self.assertEqual(bundle.read("notebooks/newer.ipynb"), b"newer")

    def test_capstone_backup_roundtrip_and_legacy_restore_preservation(self):
        workspace = Path(self.temp.name) / "capstone-workspace"
        artifact = workspace / "capstones" / "decision-brief" / "brief.md"
        artifact.parent.mkdir(parents=True)
        artifact.write_bytes(b"original capstone evidence")
        archive = create_backup(self.path, Path(self.temp.name) / "backups", workspace)
        artifact.write_bytes(b"newer capstone evidence")
        restore_backup(archive, Path(self.temp.name) / "restored.db", workspace)
        self.assertEqual(artifact.read_bytes(), b"original capstone evidence")
        safety = list(workspace.parent.glob("academy.pre-restore-workspace-*.zip"))
        with zipfile.ZipFile(safety[0]) as bundle:
            self.assertEqual(bundle.read("capstones/decision-brief/brief.md"), b"newer capstone evidence")
        legacy = Path(self.temp.name) / "legacy.zip"
        with zipfile.ZipFile(legacy, "w") as bundle:
            bundle.write(self.path, "academy.db")
            bundle.writestr("manifest.json", json.dumps({"format": "offline-data-science-academy-backup", "version": 4, "workspace_files": []}))
        restore_backup(legacy, Path(self.temp.name) / "legacy.db", workspace)
        self.assertEqual(artifact.read_bytes(), b"original capstone evidence")

    def test_corrupt_capstone_backup_preserves_active_data(self):
        workspace = Path(self.temp.name) / "capstone-source"
        artifact = workspace / "capstones" / "decision" / "brief.md"
        artifact.parent.mkdir(parents=True)
        artifact.write_bytes(b"saved evidence")
        archive = create_backup(self.path, Path(self.temp.name) / "backups", workspace)
        damaged = Path(self.temp.name) / "damaged.zip"
        with zipfile.ZipFile(archive) as source, zipfile.ZipFile(damaged, "w") as output:
            for name in source.namelist():
                output.writestr(name, b"broken evidence" if name.endswith("brief.md") else source.read(name))
        target = Path(self.temp.name) / "active.db"
        target.write_bytes(b"active database must survive")
        artifact.write_bytes(b"active capstone must survive")
        with self.assertRaisesRegex(ValueError, "integrity"):
            restore_backup(damaged, target, workspace)
        self.assertEqual(target.read_bytes(), b"active database must survive")
        self.assertEqual(artifact.read_bytes(), b"active capstone must survive")

    def test_restore_rejects_non_sqlite_database_before_replacement(self):
        archive = Path(self.temp.name) / "bad-backup.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("manifest.json", json.dumps({"format":"offline-data-science-academy-backup", "version":1}))
            bundle.writestr("academy.db", b"not a sqlite database")
        target = Path(self.temp.name) / "existing.db"
        target.write_bytes(b"keep this learner data")
        with self.assertRaises(ValueError):
            restore_backup(archive, target)
        self.assertEqual(target.read_bytes(), b"keep this learner data")

    def test_restore_rejects_tampered_workspace_before_database_replacement(self):
        workspace = Path(self.temp.name) / "workspace"
        artifact = workspace / "projects" / "beginner-sales-analysis" / "analysis.md"
        artifact.parent.mkdir(parents=True); artifact.write_text("valid learner artifact with enough bytes", encoding="utf-8")
        archive = create_backup(self.path, Path(self.temp.name) / "backups", workspace)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(archive, "a") as bundle:
                bundle.writestr("workspace/projects/beginner-sales-analysis/analysis.md", b"tampered")
        target = Path(self.temp.name) / "existing.db"; target.write_bytes(b"keep this learner data")
        with self.assertRaises(ValueError): restore_backup(archive, target, Path(self.temp.name) / "restored-workspace")
        self.assertEqual(target.read_bytes(), b"keep this learner data")


class StartupTests(unittest.TestCase):
    def test_notebook_api_reports_existing_copy_as_recoverable_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(0, Path(temp) / "academy.db")
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            conflict = jupyter.NotebookAlreadyExistsError("A learner notebook already exists. It was not changed. Open it or rename it.")
            try:
                with mock.patch("backend.app.jupyter.generate_notebook", side_effect=conflict):
                    request = Request(f"http://127.0.0.1:{server.server_port}/api/jupyter/notebooks/starter-sales-analysis",
                                      data=b"", method="POST")
                    with self.assertRaises(HTTPError) as raised:
                        urlopen(request, timeout=3)
                error = raised.exception
                self.assertEqual(error.code, 409)
                payload = json.loads(error.read())
                error.close()
                self.assertTrue(payload["recoverable"])
                self.assertIn("not changed", payload["error"])
            finally:
                server.shutdown(); server.server_close(); thread.join()

    def test_api_accepts_released_ml_exercise_after_prerequisites_are_complete(self):
        with tempfile.TemporaryDirectory() as temp:
            database_path = Path(temp) / "academy.db"
            server = create_server(0, database_path)
            connection = connect(database_path)
            try:
                connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) SELECT id, 'test', 'test' FROM lessons")
                connection.commit()
            finally:
                connection.close()
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                request = Request(f"http://127.0.0.1:{server.server_port}/api/exercises/ml-task-type-baseline/submit",
                                  data=json.dumps({"answer": "a"}).encode("utf-8"),
                                  headers={"Content-Type": "application/json"}, method="POST")
                response = json.loads(urlopen(request, timeout=3).read())
                self.assertTrue(response["correct"])
                connection = connect(database_path)
                try:
                    self.assertEqual(connection.execute("SELECT COUNT(*) FROM exercise_attempts WHERE exercise_id='ml-task-type-baseline'").fetchone()[0], 1)
                finally:
                    connection.close()
            finally:
                server.shutdown(); server.server_close(); thread.join()

    def test_health_check_exercises_core_learner_routes(self):
        self.assertEqual(health_check(), [])

    def test_server_serves_dashboard_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            server = create_server(0, Path(temp) / "academy.db")
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                payload = json.loads(urlopen(f"http://127.0.0.1:{server.server_port}/api/dashboard", timeout=3).read())
                authored, catalog = validate_content(CONTENT_DIR)
                available = {level["id"] for level in catalog["levels"] if level["status"] == "available"}
                self.assertEqual(payload["total_lessons"], sum(lesson["level_id"] in available for lesson in authored["lessons"]))
            finally:
                server.shutdown(); server.server_close(); thread.join()

if __name__ == "__main__": unittest.main()
