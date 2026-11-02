import json
import csv
import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path
import sqlite3
from backend.safe_runner import run as run_python
from backend.sql_runner import run as run_sql
from backend.config import LEARNER_WORKSPACE
from backend.content_loader import validate_career_content
from backend import grading


def _now() -> str:
    return datetime.now(UTC).isoformat()


def learning_activity(connection):
    """History comes from persisted learner actions, never estimated study time."""
    rows = connection.execute("""SELECT l.title, p.completed_at AS happened_at, 'lesson' AS kind, l.id AS target
        FROM lesson_progress p JOIN lessons l ON l.id=p.lesson_id WHERE p.completed_at IS NOT NULL
        UNION ALL SELECT e.title, a.attempted_at, 'exercise', e.id
        FROM exercise_attempts a JOIN exercises e ON e.id=a.exercise_id
        UNION ALL SELECT a.title, aa.submitted_at, 'assessment', a.id
        FROM assessment_attempts aa JOIN assessments a ON a.id=aa.assessment_id WHERE aa.submitted_at IS NOT NULL
        ORDER BY happened_at DESC LIMIT 8""").fetchall()
    return {"recent": [dict(row) for row in rows],
            "practised_exercises": connection.execute("SELECT COUNT(DISTINCT exercise_id) FROM exercise_attempts WHERE correct=1").fetchone()[0],
            "submitted_projects": connection.execute("SELECT COUNT(DISTINCT project_id) FROM project_submissions WHERE status='submitted'").fetchone()[0],
            "mastery": mastery_summary(connection)}


def appearance_settings(connection):
    defaults = {"theme": "system", "reading_size": "standard", "motion": "system", "learning_path": "data-science", "profile_name": ""}
    for key, value in connection.execute("SELECT key,value FROM settings WHERE key IN ('appearance','reading_size','motion','learning_path','profile_name')"):
        defaults["theme" if key == "appearance" else key] = value
    return defaults


def dashboard(connection: sqlite3.Connection) -> dict:
    total = connection.execute("SELECT COUNT(*) FROM lessons l JOIN curriculum_levels cl ON cl.id=l.level_id WHERE cl.status='available'").fetchone()[0]
    completed = connection.execute("SELECT COUNT(*) FROM lesson_progress p JOIN lessons l ON l.id=p.lesson_id JOIN curriculum_levels cl ON cl.id=l.level_id WHERE p.completed_at IS NOT NULL AND cl.status='available'").fetchone()[0]
    current = connection.execute("""
        SELECT l.id, l.title, l.summary, l.estimated_minutes FROM lessons l
        JOIN curriculum_levels cl ON cl.id=l.level_id LEFT JOIN lesson_progress p ON p.lesson_id = l.id
        WHERE cl.status='available' AND (p.completed_at IS NULL OR p.lesson_id IS NULL) ORDER BY l.sequence LIMIT 1
    """).fetchone()
    levels = connection.execute("""
        SELECT cl.id, cl.number, cl.title, cl.description, cl.status, COUNT(l.id) lesson_count,
        SUM(CASE WHEN p.completed_at IS NOT NULL THEN 1 ELSE 0 END) completed_count
        FROM curriculum_levels cl LEFT JOIN lessons l ON l.level_id = cl.id
        LEFT JOIN lesson_progress p ON p.lesson_id = l.id
        GROUP BY cl.id ORDER BY cl.number
    """).fetchall()
    tool_count = connection.execute("SELECT COUNT(DISTINCT tool_id) FROM tool_proficiencies").fetchone()[0]
    weak_rows = connection.execute("SELECT skill_id, score FROM skill_mastery WHERE score < 60 ORDER BY score LIMIT 3").fetchall()
    return {"total_lessons": total, "completed_lessons": completed,
            "progress_percent": round((completed / total * 100) if total else 0),
            "current_lesson": dict(current) if current else None,
            "levels": [dict(level) for level in levels],
            "tool_proficiency": {"tracked_tools": tool_count, "message": "Tool proficiency begins with independent practical evidence."},
            "weak_areas": [f"{row['skill_id']}: {row['score']}% - needs review" for row in weak_rows] or ["No evidence yet — complete practical work to begin measuring mastery."]}


def list_lessons(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute("""
        SELECT l.*, p.completed_at, p.last_opened_at FROM lessons l LEFT JOIN lesson_progress p ON p.lesson_id = l.id
        ORDER BY l.sequence, l.id
    """).fetchall()
    completed_ids = {row["lesson_id"] for row in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    return [{**dict(row), "objectives": json.loads(row["objectives_json"]), "prerequisites": json.loads(row["prerequisites_json"]),
             "completed": row["completed_at"] is not None,
             "missing_prerequisites": [item for item in json.loads(row["prerequisites_json"]) if item not in completed_ids]} for row in rows]


def get_lesson(connection: sqlite3.Connection, content_dir: Path, lesson_id: str) -> dict | None:
    row = connection.execute("""SELECT l.*, cl.status AS level_status, p.completed_at FROM lessons l
                              JOIN curriculum_levels cl ON cl.id=l.level_id LEFT JOIN lesson_progress p ON p.lesson_id = l.id WHERE l.id = ?""", (lesson_id,)).fetchone()
    if row is None:
        return None
    if row["level_status"] != "available":
        return {"id": row["id"], "title": row["title"], "locked": True, "missing_prerequisites": [],
                "message": "This lesson is authored but not released yet. Continue with the available learning path."}
    prerequisites = json.loads(row["prerequisites_json"])
    completed_ids = {item["lesson_id"] for item in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    missing_prerequisites = [item for item in prerequisites if item not in completed_ids]
    if missing_prerequisites:
        return {"id": row["id"], "title": row["title"], "locked": True,
                "missing_prerequisites": missing_prerequisites,
                "message": "Complete the recommended prerequisite lessons before continuing."}
    body = (content_dir / row["body_path"]).read_text(encoding="utf-8")
    connection.execute("""INSERT INTO lesson_progress(lesson_id, last_opened_at) VALUES (?, ?)
                        ON CONFLICT(lesson_id) DO UPDATE SET last_opened_at = excluded.last_opened_at""", (lesson_id, _now()))
    connection.commit()
    from backend.lesson_sections import split_sections
    return {**dict(row), "objectives": json.loads(row["objectives_json"]), "prerequisites": prerequisites,
            "body": body, "sections": split_sections(body),
            "completed": row["completed_at"] is not None, "locked": False, "missing_prerequisites": []}


def complete_lesson(connection: sqlite3.Connection, lesson_id: str) -> bool:
    found = connection.execute("SELECT l.prerequisites_json, cl.status FROM lessons l JOIN curriculum_levels cl ON cl.id=l.level_id WHERE l.id = ?", (lesson_id,)).fetchone()
    if not found:
        return False
    if found["status"] != "available":
        return False
    completed_ids = {item["lesson_id"] for item in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    if any(item not in completed_ids for item in json.loads(found["prerequisites_json"])):
        return False
    linked_exercises = connection.execute("SELECT id,metadata_json FROM exercises WHERE lesson_id=? AND active=1", (lesson_id,)).fetchall()
    linked_exercises = [row for row in linked_exercises if not json.loads(row["metadata_json"]).get("optional", False)]
    if linked_exercises:
        successful = {row["exercise_id"] for row in connection.execute("SELECT DISTINCT exercise_id FROM exercise_attempts WHERE correct=1")}
        if any(row["id"] not in successful for row in linked_exercises):
            return False
    connection.execute("""INSERT INTO lesson_progress(lesson_id, completed_at, last_opened_at) VALUES (?, ?, ?)
                        ON CONFLICT(lesson_id) DO UPDATE SET completed_at = excluded.completed_at""", (lesson_id, _now(), _now()))
    connection.commit()
    return True


def list_exercises(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute("""SELECT e.*, COUNT(a.id) AS attempts, MAX(a.correct) AS ever_correct
        FROM exercises e LEFT JOIN exercise_attempts a ON a.exercise_id=e.id WHERE e.active=1 GROUP BY e.id ORDER BY e.id""").fetchall()
    result = []
    for row in rows:
        access = exercise_access(connection, dict(row))
        if access["reason"] == "unreleased":
            continue
        result.append({"id": row["id"], "title": row["title"], "type": row["type"], "guidance_level": row["guidance_level"],
                       "difficulty": row["difficulty"], "skill_id": row["skill_id"], "tool_id": row["tool_id"],
                       "lesson_id": row["lesson_id"],
                       "optional": bool(json.loads(row["metadata_json"]).get("optional", False)),
                       "attempts": row["attempts"], "ever_correct": bool(row["ever_correct"]), "locked": access["locked"],
                       "missing_prerequisites": access["missing_prerequisites"]})
    return result


def exercise_access(connection: sqlite3.Connection, exercise: dict) -> dict:
    """Exercises linked to a lesson inherit that lesson's prerequisite gate."""
    lesson_id = exercise.get("lesson_id")
    if not lesson_id:
        return {"locked": False, "missing_prerequisites": [], "reason": None, "message": ""}
    lesson = connection.execute("SELECT l.prerequisites_json, cl.status FROM lessons l JOIN curriculum_levels cl ON cl.id=l.level_id WHERE l.id=?", (lesson_id,)).fetchone()
    if lesson is None:
        return {"locked": True, "missing_prerequisites": [], "reason": "invalid", "message": "This practice has an invalid lesson link."}
    if lesson["status"] != "available":
        return {"locked": True, "missing_prerequisites": [], "reason": "unreleased", "message": "This practice belongs to a lesson that is not released yet."}
    completed = {row["lesson_id"] for row in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    missing = [item for item in json.loads(lesson["prerequisites_json"]) if item not in completed]
    return {"locked": bool(missing), "missing_prerequisites": missing, "reason": "prerequisites" if missing else None,
            "message": "Complete the lesson prerequisites before opening this practice." if missing else ""}


def get_exercise(connection: sqlite3.Connection, exercise_id: str, include_solution: bool = False, enforce_prerequisites: bool = True) -> dict | None:
    row = connection.execute("SELECT * FROM exercises WHERE id=? AND active=1", (exercise_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    access = exercise_access(connection, result)
    if access["locked"] and enforce_prerequisites:
        return {"id": result["id"], "title": result["title"], "locked": True,
                "missing_prerequisites": access["missing_prerequisites"], "message": access["message"]}
    result["metadata"] = json.loads(result.pop("metadata_json")); result["hints"] = json.loads(result.pop("hints_json"))
    if not include_solution:
        result.pop("solution")
        result["metadata"] = grading.public_metadata(result["metadata"])
    return result


def can_reveal_solution(connection: sqlite3.Connection, exercise_id: str) -> bool:
    """Require genuine effort before a non-assessment solution can be displayed."""
    row = connection.execute("SELECT COUNT(*) AS attempts FROM exercise_attempts WHERE exercise_id=?", (exercise_id,)).fetchone()
    return bool(row and row["attempts"] >= 2)


def mastery_band(score: int, qualified: bool = False) -> str:
    if score < 60: return "Needs review"
    if score < 75: return "Developing"
    if score < 90: return "Competent"
    return "Strong" if qualified else "High evidence — qualification pending"


def mastery_qualification(connection: sqlite3.Connection, skill_id: str, score: int | None = None) -> dict:
    """Keep a high average distinct from durable, spaced, independent competence."""
    rows = connection.execute("SELECT source_id, score, independent, metadata_json FROM mastery_evidence WHERE skill_id=?", (skill_id,)).fetchall()
    independent_tasks = set()
    for row in rows:
        if not row["independent"] or row["score"] < 75:
            continue
        metadata = json.loads(row["metadata_json"])
        independent_tasks.add(metadata.get("exercise_id") or metadata.get("question_id") or row["source_id"])
    recalled = connection.execute("SELECT 1 FROM review_items WHERE skill_id=? AND status='completed' LIMIT 1", (skill_id,)).fetchone() is not None
    if score is None:
        aggregate = connection.execute("SELECT ROUND(SUM(score * weight) / SUM(weight)) AS score FROM mastery_evidence WHERE skill_id=?", (skill_id,)).fetchone()
        score = int(aggregate["score"] or 0)
    return {"independent_tasks": len(independent_tasks), "review_recalled": recalled,
            "qualified": score >= 90 and len(independent_tasks) >= 2 and recalled}


def record_mastery_evidence(connection: sqlite3.Connection, skill_id: str, source_type: str, source_id: str, score: int, weight: float, independent: bool = False, metadata: dict | None = None) -> dict:
    """Store immutable evidence and derive - never infer - a skill score from it."""
    connection.execute("""INSERT INTO mastery_evidence(skill_id, source_type, source_id, score, weight, independent, recorded_at, metadata_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (skill_id, source_type, source_id, score, weight, independent, _now(), json.dumps(metadata or {})))
    aggregate = connection.execute("SELECT ROUND(SUM(score * weight) / SUM(weight)) AS score, COUNT(*) AS evidence_count FROM mastery_evidence WHERE skill_id=?", (skill_id,)).fetchone()
    mastery = int(aggregate["score"])
    connection.execute("""INSERT INTO skill_mastery(skill_id, score, evidence_count, updated_at) VALUES (?, ?, ?, ?)
        ON CONFLICT(skill_id) DO UPDATE SET score=excluded.score, evidence_count=excluded.evidence_count, updated_at=excluded.updated_at""",
        (skill_id, mastery, aggregate["evidence_count"], _now()))
    if score >= 75:
        due = (datetime.now(UTC) + timedelta(days=7)).isoformat()
        connection.execute("""INSERT OR IGNORE INTO review_items(skill_id, source_type, source_id, due_at)
            VALUES (?, ?, ?, ?)""", (skill_id, source_type, source_id, due))
    # A successful later attempt is evidence that a previously due skill was recalled.
    if score >= 75:
        connection.execute("""UPDATE review_items SET status='completed', completed_at=?
            WHERE id=(SELECT id FROM review_items WHERE skill_id=? AND status='due' AND due_at <= ? ORDER BY due_at LIMIT 1)""",
            (_now(), skill_id, _now()))
    qualification = mastery_qualification(connection, skill_id, mastery)
    return {"skill_id": skill_id, "score": mastery, "band": mastery_band(mastery, qualification["qualified"]),
            "evidence_count": aggregate["evidence_count"], **qualification}


def mastery_summary(connection: sqlite3.Connection) -> list[dict]:
    result = []
    for row in connection.execute("SELECT skill_id, score, evidence_count, updated_at FROM skill_mastery ORDER BY score, skill_id"):
        qualification = mastery_qualification(connection, row["skill_id"], row["score"])
        result.append({**dict(row), "band": mastery_band(row["score"], qualification["qualified"]), **qualification})
    return result


def recommendations(connection: sqlite3.Connection) -> list[dict]:
    """Return small, explainable next actions from persisted evidence and curriculum state."""
    actions: list[dict] = []
    now = _now()
    for review in connection.execute("SELECT skill_id, due_at FROM review_items WHERE status='due' AND due_at <= ? ORDER BY due_at LIMIT 3", (now,)):
        actions.append({"type":"review", "title":f"Review {review['skill_id']}", "reason":f"A practice review became due on {review['due_at'][:10]}.", "skill_id":review["skill_id"]})
    for skill in connection.execute("SELECT skill_id, score FROM skill_mastery WHERE score < 60 ORDER BY score LIMIT 3"):
        exercise = connection.execute("SELECT id, title FROM exercises WHERE skill_id=? ORDER BY guidance_level LIMIT 1", (skill["skill_id"],)).fetchone()
        if exercise:
            actions.append({"type":"practice", "title":f"Practise {skill['skill_id']}", "reason":f"Your current evidence score is {skill['score']}%, so this skill needs review.", "skill_id":skill["skill_id"], "exercise_id":exercise["id"]})
    completed = {row["lesson_id"] for row in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    for lesson in connection.execute("SELECT id, title, prerequisites_json FROM lessons ORDER BY sequence, id"):
        prereqs = json.loads(lesson["prerequisites_json"])
        if lesson["id"] not in completed and all(item in completed for item in prereqs):
            actions.append({"type":"lesson", "title":f"Continue: {lesson['title']}", "reason":"This is the next available lesson in your prerequisite path.", "lesson_id":lesson["id"]})
            break
    return actions[:5]


def due_reviews(connection: sqlite3.Connection) -> list[dict]:
    return [dict(row) for row in connection.execute("SELECT id, skill_id, due_at FROM review_items WHERE status='due' AND due_at <= ? ORDER BY due_at", (_now(),))]


def list_assessments(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute("""SELECT a.id, a.title, a.scope, a.passing_score, a.metadata_json, COUNT(aa.id) AS attempts,
        MAX(aa.score) AS best_score FROM assessments a LEFT JOIN assessment_attempts aa ON aa.assessment_id=a.id
        GROUP BY a.id ORDER BY a.id""").fetchall()
    result = []
    current_scores = grading.current_assessment_scores(connection, passed_only=False)
    for row in rows:
        item = dict(row); access = assessment_access(connection, item)
        item["best_score"] = current_scores.get(item["id"])
        item["bank_version"] = json.loads(item["metadata_json"] or "{}").get("bank_version", 1)
        result.append({key: value for key, value in item.items() if key != "metadata_json"} | access)
    return result


def assessment_access(connection: sqlite3.Connection, assessment: dict) -> dict:
    metadata = json.loads(assessment.get("metadata_json") or "{}")
    completed = {row["lesson_id"] for row in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    missing = [lesson_id for lesson_id in metadata.get("prerequisite_lesson_ids", []) if lesson_id not in completed]
    return {"locked": bool(missing), "missing_prerequisites": missing,
            "message": "Complete the assessment prerequisites before starting this checkpoint." if missing else ""}


def get_assessment(connection: sqlite3.Connection, assessment_id: str) -> dict | None:
    row = connection.execute("SELECT * FROM assessments WHERE id=?", (assessment_id,)).fetchone()
    if row is None: return None
    result = dict(row); access = assessment_access(connection, result)
    if access["locked"]:
        return {"id": result["id"], "title": result["title"], **access}
    metadata = json.loads(result.pop("metadata_json") or "{}")
    result["duration_minutes"] = metadata["duration_minutes"]
    result.pop("questions_json", None); questions = json.loads(row["questions_json"])
    result["bank_version"] = metadata.get("bank_version", 1)
    result["questions"] = [_public_question(question) for question in questions]
    return result


def _assessment_expiry(started_at: str, duration_minutes: int) -> tuple[bool, str]:
    """Return expiry state from the server clock, never a browser-provided time."""
    started = datetime.fromisoformat(started_at)
    if started.tzinfo is None:
        started = started.replace(tzinfo=UTC)
    expires_at = started + timedelta(minutes=duration_minutes)
    return datetime.now(UTC) >= expires_at, expires_at.isoformat()


def _public_question(question):
    public = {k: v for k, v in question.items() if k not in {"correct_answers", "answer_feedback", "explanation"}}
    if "metadata" in public:
        public["metadata"] = grading.public_metadata(public["metadata"])
    return public


def _public_assessment_snapshot(snapshot: dict) -> dict:
    """Strip answer keys from an immutable local attempt snapshot."""
    public = {key: value for key, value in snapshot.items() if key != "questions"}
    public["questions"] = [_public_question(question) for question in snapshot["questions"]]
    return public


def _assessment_snapshot(row: sqlite3.Row) -> dict:
    metadata = json.loads(row["metadata_json"] or "{}")
    return {"id": row["id"], "title": row["title"], "scope": row["scope"],
            "bank_version": metadata.get("bank_version", 1),
            "passing_score": row["passing_score"], "instructions": row["instructions"],
            "duration_minutes": metadata["duration_minutes"],
            "required_question_ids": metadata.get("required_question_ids", []),
            "questions": json.loads(row["questions_json"])}


def _expire_assessment_attempt(connection: sqlite3.Connection, attempt_id: int) -> str:
    submitted_at = _now()
    connection.execute("""UPDATE assessment_attempts SET score=0, passed=0, submitted_at=?, status='submitted'
        WHERE id=? AND status='in_progress'""", (submitted_at, attempt_id))
    connection.commit()
    return submitted_at


def start_assessment_attempt(connection: sqlite3.Connection, assessment_id: str) -> dict | None:
    """Create or resume the sole active local attempt for an assessment."""
    assessment = get_assessment(connection, assessment_id)
    if assessment is None:
        return None
    if assessment.get("locked"):
        raise ValueError(assessment["message"])
    source = connection.execute("SELECT * FROM assessments WHERE id=?", (assessment_id,)).fetchone()
    assert source is not None
    active = connection.execute("""SELECT id, started_at, assessment_snapshot_json FROM assessment_attempts
        WHERE assessment_id=? AND status='in_progress'""", (assessment_id,)).fetchone()
    expired_attempt_id = None
    if active is not None:
        active_snapshot = json.loads(active["assessment_snapshot_json"] or "{}")
        active_duration = active_snapshot.get("duration_minutes", assessment["duration_minutes"])
        expired, _ = _assessment_expiry(active["started_at"], active_duration)
        if expired:
            expired_attempt_id = active["id"]
            _expire_assessment_attempt(connection, active["id"])
            active = None
    if active is None:
        now = _now()
        snapshot = _assessment_snapshot(source)
        cursor = connection.execute("""INSERT INTO assessment_attempts
            (assessment_id, started_at, status, assessment_snapshot_json) VALUES (?, ?, 'in_progress', ?)""",
            (assessment_id, now, json.dumps(snapshot)))
        connection.commit()
        active = {"id": cursor.lastrowid, "started_at": now, "assessment_snapshot_json": json.dumps(snapshot)}
    snapshot = json.loads(active["assessment_snapshot_json"] or "{}") or _assessment_snapshot(source)
    _, expires_at = _assessment_expiry(active["started_at"], snapshot["duration_minutes"])
    return {"attempt_id": active["id"], "status": "in_progress", "started_at": active["started_at"],
            "expires_at": expires_at, "expired_attempt_id": expired_attempt_id,
            "assessment": _public_assessment_snapshot(snapshot)}


def _grade_assessment_question(question: dict, answer: str) -> tuple[bool, str | None, str]:
    """Return a grading record without exposing a solution before review exists."""
    if question["type"] == "python_code":
        return grading.grade_python(answer, question["metadata"], run_python)
    if question["type"] == "sql_query":
        ran, result = run_sql(answer)
        correct = ran and result["columns"] == question["metadata"]["expected_columns"] and result["rows"] == question["metadata"]["expected_rows"]
        return correct, json.dumps(result), "Practical answer accepted." if correct else "Practical query did not meet this checkpoint."
    correct = grading.matches_short_answer(answer, {**question.get("metadata", {}), "accepted_answers": question["correct_answers"]}) if question["type"] in {"fill_blank", "true_false"} else answer.strip().casefold() in {item.casefold() for item in question["correct_answers"]}
    feedback = question.get("answer_feedback", {}).get(answer.strip())
    return correct, None, feedback or ("Answer accepted." if correct else "Answer did not meet this checkpoint.")


def submit_assessment(connection: sqlite3.Connection, assessment_id: str, answers: dict[str, str], attempt_id: int | None = None) -> dict | None:
    """Submit exactly one active attempt and persist auditable question-level results."""
    if not isinstance(answers, dict) or not all(isinstance(key, str) and isinstance(value, str) for key, value in answers.items()):
        raise ValueError("Assessment answers must be an object of text values keyed by question id.")
    row = connection.execute("SELECT * FROM assessments WHERE id=?", (assessment_id,)).fetchone()
    if row is None:
        return None
    access = assessment_access(connection, dict(row))
    if access["locked"]:
        raise ValueError(access["message"])
    if attempt_id is None:
        started = start_assessment_attempt(connection, assessment_id)
        assert started is not None
        attempt_id = started["attempt_id"]
    if not isinstance(attempt_id, int) or attempt_id < 1:
        raise ValueError("Assessment attempt id is invalid.")
    attempt = connection.execute("SELECT * FROM assessment_attempts WHERE id=? AND assessment_id=?", (attempt_id, assessment_id)).fetchone()
    if attempt is None:
        raise ValueError("Assessment attempt was not found.")
    if attempt["status"] != "in_progress":
        raise ValueError("This assessment attempt has already been submitted.")
    snapshot = json.loads(attempt["assessment_snapshot_json"] or "{}") or _assessment_snapshot(row)
    questions = snapshot["questions"]
    unknown = set(answers) - {question["id"] for question in questions}
    if unknown:
        raise ValueError("Assessment contains answers for unknown questions.")
    expired, expires_at = _assessment_expiry(attempt["started_at"], snapshot["duration_minutes"])
    if expired:
        submitted_at = _expire_assessment_attempt(connection, attempt_id)
        return {"attempt_id": attempt_id, "status": "expired", "started_at": attempt["started_at"],
                "submitted_at": submitted_at, "expires_at": expires_at, "score": 0, "passed": False,
                "passing_score": snapshot["passing_score"],
                "message": "Time expired before this attempt was submitted. A new local attempt can now be started."}
    graded = []
    for question in questions:
        answer = answers.get(question["id"], "")
        correct, output, feedback = _grade_assessment_question(question, answer)
        graded.append((question, answer, correct, output, feedback))
    score = round(sum(item[2] for item in graded) / len(questions) * 100)
    required_questions = snapshot["required_question_ids"]
    result_map = {question["id"]: correct for question, _, correct, _, _ in graded}
    passed = score >= snapshot["passing_score"] and all(result_map.get(question_id, False) for question_id in required_questions)
    now = _now()
    updated = connection.execute("""UPDATE assessment_attempts SET answers_json=?, score=?, passed=?, submitted_at=?, status='submitted'
        WHERE id=? AND status='in_progress'""", (json.dumps(answers), score, passed, now, attempt_id)).rowcount
    if updated != 1:
        connection.rollback()
        raise ValueError("This assessment attempt has already been submitted.")
    for question, answer, correct, output, feedback in graded:
        connection.execute("""INSERT INTO assessment_attempt_question_results
            (assessment_attempt_id, question_id, question_type, skill_id, submitted_answer, correct, score, runtime_output, feedback)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (attempt_id, question["id"], question["type"], question["skill_id"], answer, correct, 100 if correct else 0, output, feedback))
        if question["type"] in {"python_code", "sql_query"}:
            record_mastery_evidence(connection, question["skill_id"], "assessment_practical", f"{attempt_id}:{question['id']}",
                                    100 if correct else 0, 2.0, True,
                                    {"assessment_id": assessment_id, "question_id": question["id"], "type": question["type"]})
    connection.commit()
    return {"attempt_id": attempt_id, "status": "submitted", "started_at": attempt["started_at"], "submitted_at": now,
            "score": score, "passed": passed, "passing_score": snapshot["passing_score"],
            "question_results": [{"question_id":q["id"],"prompt":q["prompt"],"correct":correct,"feedback":feedback,"runtime_output":output} for q,answer,correct,output,feedback in graded],
            "message": "Passed. You met the score and required practical checks." if passed else "Not passed yet. Meet the score and complete every required practical check correctly."}



def assessment_history(connection: sqlite3.Connection, assessment_id: str) -> list[dict]:
    history = []
    for row in connection.execute("SELECT id,score,passed,status,started_at,submitted_at,assessment_snapshot_json FROM assessment_attempts WHERE assessment_id=? AND status='submitted' ORDER BY id DESC LIMIT 20", (assessment_id,)):
        snapshot = json.loads(row["assessment_snapshot_json"] or "{}")
        history.append({key:row[key] for key in ("id","score","passed","status","started_at","submitted_at")} | {"bank_version":snapshot.get("bank_version",1),"title":snapshot.get("title",assessment_id)})
    return history


def _capstone_gate(connection: sqlite3.Connection, metadata: dict) -> dict:
    completed_projects = {row["project_id"] for row in connection.execute("SELECT DISTINCT project_id FROM project_submissions WHERE status='submitted'")}
    passed_assessments = {row["assessment_id"] for row in connection.execute("SELECT DISTINCT assessment_id FROM assessment_attempts WHERE passed=1 AND status='submitted'")}
    missing_projects = [item for item in metadata["prerequisite_project_ids"] if item not in completed_projects]
    missing_assessments = [item for item in metadata["prerequisite_assessment_ids"] if item not in passed_assessments]
    return {"locked": bool(missing_projects or missing_assessments), "missing_project_prerequisites": missing_projects,
            "missing_assessment_prerequisites": missing_assessments}


def list_capstones(connection: sqlite3.Connection) -> list[dict]:
    result = []
    for row in connection.execute("SELECT * FROM capstones ORDER BY id"):
        item = dict(row); metadata = json.loads(item.pop("metadata_json")); gate = _capstone_gate(connection, metadata)
        latest = connection.execute("SELECT status, submitted_at FROM capstone_submissions WHERE capstone_id=? ORDER BY id DESC LIMIT 1", (item["id"],)).fetchone()
        result.append({**item, "status": "locked" if gate["locked"] else (latest["status"] if latest else "not_started"), **gate})
    return result


def get_capstone(connection: sqlite3.Connection, capstone_id: str) -> dict | None:
    row = connection.execute("SELECT * FROM capstones WHERE id=?", (capstone_id,)).fetchone()
    if row is None:
        return None
    item = dict(row); metadata = json.loads(item.pop("metadata_json")); gate = _capstone_gate(connection, metadata)
    if gate["locked"]:
        return {"id": item["id"], "title": item["title"], **gate,
                "message": "Complete the listed project evidence and assessment checkpoint before starting this capstone."}
    latest = connection.execute("SELECT id, status, submitted_at FROM capstone_submissions WHERE capstone_id=? ORDER BY id DESC LIMIT 1", (capstone_id,)).fetchone()
    return {**item, **metadata, **gate, "status": latest["status"] if latest else "not_started",
            "latest_submission": dict(latest) if latest else None}


def submit_capstone(connection: sqlite3.Connection, capstone_id: str, artifact_paths: list[str], reflection: str, workspace: Path = LEARNER_WORKSPACE) -> dict | None:
    """Capture local, allowlisted capstone evidence without claiming rubric approval."""
    capstone = get_capstone(connection, capstone_id)
    if capstone is None:
        return None
    if capstone["locked"]:
        raise ValueError(capstone["message"])
    if not isinstance(artifact_paths, list) or not all(isinstance(path, str) for path in artifact_paths):
        raise ValueError("Artifact paths must be a list of capstone-workspace-relative file paths.")
    root = (workspace / "capstones" / capstone_id).resolve()
    manifest = []
    selected_paths = set()
    for requirement in capstone["evidence_requirements"]:
        selected = None
        for supplied in artifact_paths:
            candidate = (root / supplied).resolve()
            relative_path = str(candidate.relative_to(root)) if root in candidate.parents else None
            if (relative_path is None or relative_path in selected_paths or not candidate.is_file()
                    or candidate.suffix.lower() not in requirement["extensions"]):
                continue
            size = candidate.stat().st_size
            if requirement["minimum_bytes"] <= size <= requirement["maximum_bytes"]:
                selected = {"name": requirement["name"], "path": relative_path, "bytes": size,
                            "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()}
                break
        if selected is None:
            raise ValueError(f"Missing a distinct valid '{requirement['name']}' evidence file in workspace\\capstones\\{capstone_id}.")
        manifest.append(selected)
        selected_paths.add(selected["path"])
    reflection = reflection.strip()[:10_000]
    evidence_text = "\n".join(
        (root / item["path"]).read_text(encoding="utf-8", errors="replace")
        for item in manifest if Path(item["path"]).suffix.lower() in {".md", ".txt", ".sql", ".ipynb"}
    ).casefold()
    structural_review = all(marker in evidence_text for marker in ("finding", "recommend", "limitation"))
    ready = len(reflection) >= 150 and "limitation" in reflection.casefold() and "recommend" in reflection.casefold()
    status = "submitted" if ready else "needs_work"
    connection.execute("""INSERT INTO capstone_submissions(capstone_id, artifact_manifest_json, reflection, status, submitted_at)
        VALUES (?, ?, ?, ?, ?)""", (capstone_id, json.dumps(manifest), reflection, status, _now()))
    connection.commit()
    return {"status": status, "artifacts": manifest, "structural_review": structural_review,
            "message": ("Evidence captured locally. Structural evidence markers passed; this is not a capstone pass or portfolio certification. Analytical and human review remain required." if ready and structural_review else
                        "Evidence captured locally, but this is not a capstone pass or portfolio certification. Add explicit finding, recommendation, and limitation sections to the submitted files; analytical and human review remain required." if ready else
                        "Add a 150-character reflection that states a limitation and recommendation before submitting evidence.")}


def list_datasets(content_dir: Path) -> list[dict]:
    catalog = json.loads((content_dir / "datasets" / "catalog.json").read_text(encoding="utf-8"))
    return [{key: value for key, value in dataset.items() if key not in {"schema", "path", "readme_path"}} for dataset in catalog["datasets"]]


def get_dataset(content_dir: Path, dataset_id: str) -> dict | None:
    catalog = json.loads((content_dir / "datasets" / "catalog.json").read_text(encoding="utf-8"))
    dataset = next((item for item in catalog["datasets"] if item["id"] == dataset_id), None)
    if dataset is None: return None
    with (content_dir / dataset["path"]).open(encoding="utf-8", newline="") as stream:
        preview = list(csv.DictReader(stream))[:20]
    return {**dataset, "readme": (content_dir / dataset["readme_path"]).read_text(encoding="utf-8"), "preview": preview}


def career_content(content_dir: Path) -> dict:
    """Return validated, offline professional-practice assets and catalog entries."""
    catalog = validate_career_content(content_dir)
    assets = []
    for asset in catalog["assets"]:
        path = content_dir / asset["path"]
        assets.append({"id": asset["id"], "title": asset["title"], "kind": asset["kind"],
                       "body": path.read_text(encoding="utf-8")})
    return {"assets": assets, "practice": catalog["practice"]}


def _project_gate(connection: sqlite3.Connection, metadata: dict) -> list[str]:
    submitted = {row["project_id"] for row in connection.execute("SELECT DISTINCT project_id FROM project_submissions WHERE status='submitted'")}
    return [project_id for project_id in metadata.get("prerequisite_project_ids", []) if project_id not in submitted]


def list_projects(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute("""SELECT p.*, pp.status, pp.started_at, pp.completed_at FROM projects p
        LEFT JOIN project_progress pp ON pp.project_id=p.id ORDER BY p.id""").fetchall()
    result = []
    for row in rows:
        metadata = json.loads(row["metadata_json"]); missing = _project_gate(connection, metadata)
        result.append({"id": row["id"], "title": row["title"], "level_id": row["level_id"], "guidance_level": row["guidance_level"],
                       "difficulty": metadata["difficulty"], "estimated_hours": row["estimated_hours"],
                       "status": "locked" if missing else row["status"] or "not_started", "locked": bool(missing),
                       "missing_prerequisites": missing, "started_at": row["started_at"], "completed_at": row["completed_at"]})
    return result


def get_project(connection: sqlite3.Connection, project_id: str) -> dict | None:
    row = connection.execute("""SELECT p.*, pp.status, pp.checklist_json, pp.submission_notes, pp.started_at, pp.completed_at
        FROM projects p LEFT JOIN project_progress pp ON pp.project_id=p.id WHERE p.id=?""", (project_id,)).fetchone()
    if row is None: return None
    metadata = json.loads(row["metadata_json"]); checklist = json.loads(row["checklist_json"] or "{}")
    latest = connection.execute("SELECT id, status, score, submitted_at FROM project_submissions WHERE project_id=? ORDER BY id DESC LIMIT 1", (project_id,)).fetchone()
    missing = _project_gate(connection, metadata)
    return {"id": row["id"], "title": row["title"], "level_id": row["level_id"], "guidance_level": row["guidance_level"],
            "estimated_hours": row["estimated_hours"], **metadata, "status": "locked" if missing else row["status"] or "not_started", "locked": bool(missing), "missing_prerequisites": missing,
            "checklist_progress": checklist, "submission_notes": row["submission_notes"] or "", "started_at": row["started_at"], "completed_at": row["completed_at"], "latest_submission": dict(latest) if latest else None}


def update_project_progress(connection: sqlite3.Connection, project_id: str, checklist: dict[str, bool], submission_notes: str, complete: bool = False) -> dict | None:
    project = get_project(connection, project_id)
    if project is None: return None
    if project["locked"]:
        raise ValueError(f"Complete and submit these project prerequisites first: {', '.join(project['missing_prerequisites'])}.")
    if not isinstance(checklist, dict):
        raise ValueError("Project checklist must be an object.")
    allowed = set(project["checklist"])
    normalized = {item: bool(checklist.get(item, False)) for item in allowed}
    now = _now(); status = "in_progress"
    connection.execute("""INSERT INTO project_progress(project_id, status, checklist_json, submission_notes, started_at, completed_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(project_id) DO UPDATE SET status=excluded.status,
        checklist_json=excluded.checklist_json, submission_notes=excluded.submission_notes,
        completed_at=excluded.completed_at, updated_at=excluded.updated_at""",
        (project_id, status, json.dumps(normalized), submission_notes[:10_000], now, None, now))
    connection.commit()
    return get_project(connection, project_id)


def submit_project(connection: sqlite3.Connection, project_id: str, artifact_paths: list[str], reflection: str, workspace: Path = LEARNER_WORKSPACE) -> dict | None:
    """Snapshot allowlisted learner artifacts; never treat checkbox clicks as portfolio evidence."""
    project = get_project(connection, project_id)
    if project is None:
        return None
    if project["locked"]:
        raise ValueError(f"Complete and submit these project prerequisites first: {', '.join(project['missing_prerequisites'])}.")
    if not isinstance(artifact_paths, list) or not all(isinstance(path, str) for path in artifact_paths):
        raise ValueError("Artifact paths must be a list of workspace-relative file paths.")
    root = (workspace / "projects" / project_id).resolve()
    requirements = project["required_artifacts"]
    manifest = []
    selected_paths: set[Path] = set()
    for requirement in requirements:
        matches = []
        for supplied in artifact_paths:
            candidate = (root / supplied).resolve()
            if (root not in candidate.parents or candidate in selected_paths or not candidate.is_file()
                    or candidate.suffix.lower() not in requirement["extensions"]):
                continue
            size = candidate.stat().st_size
            if requirement["minimum_bytes"] <= size <= requirement["maximum_bytes"]:
                matches.append({"name": requirement["name"], "path": str(candidate.relative_to(root)), "bytes": size,
                                "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()})
        if not matches:
            raise ValueError(f"Missing a valid '{requirement['name']}' artifact in workspace\\projects\\{project_id}.")
        manifest.extend(matches[:1])
        selected_paths.add((root / matches[0]["path"]).resolve())
    reflection = reflection.strip()[:10_000]
    # This is intentionally a structural evidence check, not an automated
    # judgement of analytical correctness. Human review remains required for
    # the substantive analytical-quality rubric criterion.
    artifact_text = "\n".join(
        (root / item["path"]).read_text(encoding="utf-8", errors="replace")
        for item in manifest if Path(item["path"]).suffix.lower() in {".md", ".txt", ".py", ".sql", ".ipynb"}
    ).casefold()
    structure_markers = ("finding" in artifact_text, "recommend" in artifact_text, "limitation" in artifact_text)
    checks = {"artifact": bool(manifest), "reflection": len(reflection) >= 80 and "limitation" in reflection.casefold(),
              "brief-structure": all(structure_markers)}
    rubric = [{**criterion, "result": 100 if checks.get(criterion["id"], False) else None} for criterion in project["rubric"]]
    score = round(sum(item["weight"] * (item["result"] or 0) / 100 for item in rubric))
    status = "submitted" if all(checks.get(item["id"], False) for item in rubric if item["evidence_required"]) else "needs_work"
    connection.execute("""INSERT INTO project_submissions(project_id, artifact_manifest_json, reflection, rubric_json, score, status, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)""", (project_id, json.dumps(manifest), reflection, json.dumps(rubric), score, status, _now()))
    connection.commit()
    message = ("Evidence submitted. File and reflection checks passed. Brief sections were found; analytical quality is not graded automatically and still requires recorded review." if checks["brief-structure"] else
               "Evidence submitted. Add finding, recommendation and limitation sections to help a reviewer. Analytical quality is not graded automatically.") if status == "submitted" else "Submission needs a valid artifact and a reflection of at least 80 characters that names a limitation."
    return {"status": status, "score": score, "artifacts": manifest, "rubric": rubric, "message": message, "score_basis": "file-and-reflection-checks-only", "structure_checks": {"brief_sections_found": all(structure_markers)}, "analysis_quality": "requires_recorded_review"}


_HUMAN_REVIEW_DECISIONS = {"meets_rubric", "needs_revision", "unable_to_review"}
_HUMAN_REVIEW_CRITERIA = {
    "reproducibility", "metric-correctness", "evidence-and-interpretation",
    "recommendation-boundaries", "communication",
}


def _manifest_digest(manifest_json: str) -> str:
    """Hash the canonical stored manifest rather than mutable workspace files."""
    try:
        manifest = json.loads(manifest_json)
    except json.JSONDecodeError as error:
        raise ValueError("The stored submission artifact manifest is invalid.") from error
    return hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _submission_for_review(connection: sqlite3.Connection, target_type: str, target_id: str, submission_id: int) -> sqlite3.Row | None:
    if target_type == "project":
        return connection.execute("""SELECT id, project_id AS target_id, artifact_manifest_json, submitted_at
            FROM project_submissions WHERE id=? AND project_id=?""", (submission_id, target_id)).fetchone()
    if target_type == "capstone":
        return connection.execute("""SELECT id, capstone_id AS target_id, artifact_manifest_json, submitted_at
            FROM capstone_submissions WHERE id=? AND capstone_id=?""", (submission_id, target_id)).fetchone()
    raise ValueError("Review target type must be 'project' or 'capstone'.")


def _verify_review_artifacts(manifest_json: str, workspace: Path, target_type: str, target_id: str) -> None:
    """Require the reviewed files to still be the captured submission evidence."""
    try:
        manifest = json.loads(manifest_json)
        if not isinstance(manifest, list) or not manifest:
            raise ValueError("The stored submission artifact manifest is empty or invalid.")
        workspace_root = workspace.resolve()
        root = (workspace_root / ("projects" if target_type == "project" else "capstones") / target_id).resolve()
        if workspace_root not in root.parents:
            raise ValueError("The submission artifact folder escapes the learner workspace.")
        for item in manifest:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not item["path"]:
                raise ValueError("The stored submission artifact path is invalid.")
            relative = Path(item["path"])
            candidate = (root / relative).resolve()
            if relative.is_absolute() or root not in candidate.parents:
                raise ValueError("A submission artifact path escapes its project or capstone folder.")
            if not candidate.is_file():
                raise ValueError("A submitted artifact is missing. Restore the captured files or submit the revised evidence before review.")
            if candidate.stat().st_size != item.get("bytes"):
                raise ValueError("A submitted artifact has changed. Submit the revised evidence before review.")
            digest = hashlib.sha256()
            with candidate.open("rb") as stream:
                for chunk in iter(lambda: stream.read(65536), b""):
                    digest.update(chunk)
            if digest.hexdigest() != item.get("sha256"):
                raise ValueError("A submitted artifact has changed. Submit the revised evidence before review.")
    except (OSError, RuntimeError) as error:
        raise ValueError("Submitted artifacts could not be verified. Restore access to the captured files before review.") from error


def submit_human_review(connection: sqlite3.Connection, target_type: str, target_id: str, submission_id: int,
                        reviewer_name: str, reviewer_role: str, self_attested: bool, decision: str,
                        rubric: list[dict], notes: str, workspace: Path = LEARNER_WORKSPACE) -> dict:
    """Append a local, self-attested human review without changing submission status.

    This deliberately records a reviewer's judgement as evidence. It neither
    certifies the work nor overwrites automated structural checks.
    """
    if not isinstance(submission_id, int) or submission_id <= 0:
        raise ValueError("A positive submission ID is required for human review.")
    submission = _submission_for_review(connection, target_type, target_id, submission_id)
    if submission is None:
        raise ValueError("That submission does not belong to the selected project or capstone.")
    reviewer_name = reviewer_name.strip()[:160]
    reviewer_role = reviewer_role.strip()[:160]
    notes = notes.strip()[:10_000]
    if len(reviewer_name) < 2:
        raise ValueError("Enter the reviewer's name (at least two characters).")
    if self_attested is not True:
        raise ValueError("The reviewer must self-attest that this is their own human review.")
    if decision not in _HUMAN_REVIEW_DECISIONS:
        raise ValueError("Choose a supported human-review decision.")
    if not isinstance(rubric, list) or len(rubric) != len(_HUMAN_REVIEW_CRITERIA):
        raise ValueError("Provide one anchored observation for each of the five human-review criteria.")
    normalized_rubric = []
    for item in rubric:
        if not isinstance(item, dict):
            raise ValueError("Each rubric observation must be an object.")
        criterion = str(item.get("criterion", "")).strip()
        comment = str(item.get("comment", "")).strip()[:2_000]
        rating = item.get("rating")
        if criterion not in _HUMAN_REVIEW_CRITERIA or not isinstance(rating, int) or rating not in range(4) or len(comment) < 10:
            raise ValueError("Each rubric observation needs a named 0-3 criterion rating and a 10-character comment.")
        normalized_rubric.append({"criterion": criterion, "rating": rating, "comment": comment})
    if {item["criterion"] for item in normalized_rubric} != _HUMAN_REVIEW_CRITERIA:
        raise ValueError("Submit every named human-review criterion exactly once.")
    if len(notes) < 30:
        raise ValueError("Add at least 30 characters of review notes explaining the decision.")
    digest = _manifest_digest(submission["artifact_manifest_json"])
    _verify_review_artifacts(submission["artifact_manifest_json"], workspace, target_type, target_id)
    reviewed_at = _now()
    cursor = connection.execute("""INSERT INTO human_submission_reviews
        (target_type, target_id, submission_id, artifact_manifest_sha256, reviewer_name, reviewer_role,
         self_attested, decision, rubric_json, notes, reviewed_at)
        VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)""",
        (target_type, target_id, submission_id, digest, reviewer_name, reviewer_role, decision,
         json.dumps(normalized_rubric), notes, reviewed_at))
    connection.commit()
    return {"id": cursor.lastrowid, "target_type": target_type, "target_id": target_id,
            "submission_id": submission_id, "artifact_manifest_sha256": digest,
            "reviewer_name": reviewer_name, "reviewer_role": reviewer_role,
            "self_attested": True, "decision": decision, "rubric": normalized_rubric,
            "notes": notes, "reviewed_at": reviewed_at,
            "message": "Human review recorded locally. It does not change submission status or certify analytical correctness."}


def list_human_reviews(connection: sqlite3.Connection, target_type: str, target_id: str,
                       submission_id: int | None = None) -> list[dict]:
    if target_type not in {"project", "capstone"}:
        raise ValueError("Review target type must be 'project' or 'capstone'.")
    query = """SELECT id, target_type, target_id, submission_id, artifact_manifest_sha256, reviewer_name,
        reviewer_role, self_attested, decision, rubric_json, notes, reviewed_at
        FROM human_submission_reviews WHERE target_type=? AND target_id=?"""
    parameters: list[object] = [target_type, target_id]
    if submission_id is not None:
        query += " AND submission_id=?"
        parameters.append(submission_id)
    query += " ORDER BY id"
    records = []
    for row in connection.execute(query, parameters):
        item = dict(row)
        item["self_attested"] = bool(item["self_attested"])
        item["rubric"] = json.loads(item.pop("rubric_json"))
        records.append(item)
    return records


def rebuild_search_index(connection: sqlite3.Connection, content_dir: Path) -> None:
    """Index authored local content. Learner notes are indexed on every note change."""
    connection.execute("DELETE FROM content_search")
    for lesson in connection.execute("SELECT id, title, summary, body_path FROM lessons"):
        body = (content_dir / lesson["body_path"]).read_text(encoding="utf-8")
        connection.execute("INSERT INTO content_search(kind, reference_id, title, body) VALUES ('lesson', ?, ?, ?)",
                           (lesson["id"], lesson["title"], f"{lesson['summary']}\n{body}"))
    for exercise in connection.execute("SELECT id, title, prompt FROM exercises"):
        connection.execute("INSERT INTO content_search(kind, reference_id, title, body) VALUES ('exercise', ?, ?, ?)",
                           (exercise["id"], exercise["title"], exercise["prompt"]))
    for project in connection.execute("SELECT id, title, metadata_json FROM projects"):
        connection.execute("INSERT INTO content_search(kind, reference_id, title, body) VALUES ('project', ?, ?, ?)",
                           (project["id"], project["title"], project["metadata_json"]))
    catalog = json.loads((content_dir / "datasets" / "catalog.json").read_text(encoding="utf-8"))
    for dataset in catalog["datasets"]:
        readme = (content_dir / dataset["readme_path"]).read_text(encoding="utf-8")
        connection.execute("INSERT INTO content_search(kind, reference_id, title, body) VALUES ('dataset', ?, ?, ?)",
                           (dataset["id"], dataset["title"], f"{dataset['description']}\n{readme}"))
    for note in connection.execute("SELECT id, title, body FROM notes"):
        connection.execute("INSERT INTO content_search(kind, reference_id, title, body) VALUES ('note', ?, ?, ?)",
                           (str(note["id"]), note["title"], note["body"]))
    connection.commit()


def _note(connection: sqlite3.Connection, note_id: int) -> dict | None:
    note = connection.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    if note is None: return None
    result = dict(note); result["tags"] = [row["tag"] for row in connection.execute("SELECT tag FROM note_tags WHERE note_id=? ORDER BY tag", (note_id,))]
    return result


def list_notes(connection: sqlite3.Connection) -> list[dict]:
    return [_note(connection, row["id"]) for row in connection.execute("SELECT id FROM notes ORDER BY updated_at DESC")]


def save_note(connection: sqlite3.Connection, content_dir: Path, note_id: int | None, title: str, body: str, target_type: str, target_id: str, tags: list[str]) -> dict:
    title = title.strip()[:200]; body = body.strip()[:20_000]; target_type = target_type.strip()[:40]; target_id = target_id.strip()[:120]
    if not title or not body or target_type not in {"general", "lesson", "exercise", "project", "dataset", "career_practice"}:
        raise ValueError("A note needs a title, body, and valid attachment type.")
    now = _now()
    if note_id is None:
        cursor = connection.execute("INSERT INTO notes(title, body, target_type, target_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)", (title, body, target_type, target_id, now, now))
        note_id = cursor.lastrowid
    elif connection.execute("SELECT 1 FROM notes WHERE id=?", (note_id,)).fetchone():
        connection.execute("UPDATE notes SET title=?, body=?, target_type=?, target_id=?, updated_at=? WHERE id=?", (title, body, target_type, target_id, now, note_id))
        connection.execute("DELETE FROM note_tags WHERE note_id=?", (note_id,))
    else: raise ValueError("Note not found.")
    clean_tags = sorted({tag.strip().lower()[:40] for tag in tags if tag.strip()})
    connection.executemany("INSERT INTO note_tags(note_id, tag) VALUES (?, ?)", [(note_id, tag) for tag in clean_tags])
    rebuild_search_index(connection, content_dir)
    return _note(connection, note_id)


def delete_note(connection: sqlite3.Connection, content_dir: Path, note_id: int) -> bool:
    deleted = connection.execute("DELETE FROM notes WHERE id=?", (note_id,)).rowcount > 0
    if deleted: rebuild_search_index(connection, content_dir)
    return deleted


def search(connection: sqlite3.Connection, query: str, kind: str | None = None) -> list[dict]:
    query = query.strip()
    if not query: return []
    if len(query) > 100: raise ValueError("Search query is too long.")
    # Quote individual tokens to make normal learner queries safe FTS literals.
    match = " AND ".join(f'"{token.replace(chr(34), "")}"' for token in query.split() if token)
    sql = "SELECT kind, reference_id, title, snippet(content_search, 3, '<mark>', '</mark>', '…', 16) AS snippet FROM content_search WHERE content_search MATCH ?"
    values: list[str] = [match]
    if kind:
        sql += " AND kind=?"; values.append(kind)
    sql += " ORDER BY rank LIMIT 30"
    return [dict(row) for row in connection.execute(sql, values)]


def submit_exercise(connection: sqlite3.Connection, exercise_id: str, answer: str, enforce_access: bool = False) -> dict | None:
    """Grade an attempt; HTTP callers opt into the learner availability boundary.

    The default preserves the internal grading service used by isolated grader
    tests. Learner-facing routes must pass ``enforce_access=True``.
    """
    exercise = get_exercise(connection, exercise_id, include_solution=True, enforce_prerequisites=enforce_access)
    if exercise is None:
        return None
    if exercise.get("locked"):
        return {"correct": False, "score": 0, "locked": True,
                "feedback": exercise["message"], "missing_prerequisites": exercise["missing_prerequisites"]}
    correct = False; output = ""; feedback = ""
    if exercise["type"] == "multiple_choice":
        correct = answer.strip() == exercise["metadata"]["correct_option"]
        feedback = "Correct — explain the choice in your own words." if correct else "Not yet. Review the question and try a hint before trying again."
    elif exercise["type"] in {"true_false", "fill_blank"}:
        correct = grading.matches_short_answer(answer, exercise["metadata"])
        feedback = "Correct — explain the idea in your own words." if correct else "Not yet. Check the wording carefully and use a hint before trying again."
    elif exercise["type"] == "python_code":
        correct, output, feedback = grading.grade_python(answer, exercise["metadata"], run_python)
    elif exercise["type"] == "sql":
        ran, result = run_sql(answer)
        output = json.dumps(result)
        expected_rows = exercise["metadata"]["expected_rows"]
        expected_columns = exercise["metadata"]["expected_columns"]
        correct = ran and result["columns"] == expected_columns and result["rows"] == expected_rows
        feedback = "Your query returned the expected result." if correct else result["message"]
    else:
        feedback = "This exercise type is not supported yet."
    if not correct:
        feedback = exercise["metadata"].get("answer_feedback", {}).get(answer.strip(), feedback)
    score = 100 if correct else 0
    cursor = connection.execute("""INSERT INTO exercise_attempts(exercise_id, submitted_answer, correct, score, feedback, attempted_at, runtime_output)
        VALUES (?, ?, ?, ?, ?, ?, ?)""", (exercise_id, answer, correct, score, feedback, _now(), output))
    guidance_weight = {"guided": 1.0, "partially_guided": 1.25, "independent": 1.5}.get(exercise["guidance_level"], 1.0)
    record_mastery_evidence(connection, exercise["skill_id"], "exercise_attempt", str(cursor.lastrowid), score,
                            exercise["mastery_weight"] * guidance_weight, exercise["guidance_level"] == "independent",
                            {"exercise_id": exercise_id, "correct": correct, "guidance_level": exercise["guidance_level"]})
    if correct and exercise.get("tool_id") and exercise["guidance_level"] == "independent":
        mastery = connection.execute("SELECT score, evidence_count FROM skill_mastery WHERE skill_id=?", (exercise["skill_id"],)).fetchone()
        connection.execute("""INSERT INTO tool_proficiencies(tool_id, skill_id, score, evidence_count, updated_at)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(tool_id, skill_id) DO UPDATE SET score=excluded.score,
            evidence_count=excluded.evidence_count, updated_at=excluded.updated_at""",
            (exercise["tool_id"], exercise["skill_id"], mastery["score"], mastery["evidence_count"], _now()))
    connection.commit()
    response_output = json.loads(output) if exercise["type"] == "sql" and output else output
    return {"correct": correct, "score": score, "feedback": feedback, "output": response_output,
            "explanation": exercise["explanation"] if correct else None}
