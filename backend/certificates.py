"""Evidence-bound, immutable completion records. No external service required."""
from datetime import UTC, datetime
import hashlib
import json
import unicodedata
import uuid

from backend.cloud_snapshot import canonical, curriculum_digest
from backend.services import _manifest_digest
from backend import learning_paths
from backend.grading import current_assessment_scores


def _manifest_ready(value):
    try:
        items = json.loads(value)
        return bool(items) and isinstance(items, list) and all(isinstance(item, dict)
            and isinstance(item.get("path"), str) and item["path"]
            and isinstance(item.get("bytes"), int) and item["bytes"] > 0
            and isinstance(item.get("sha256"), str) and len(item["sha256"]) == 64
            and all(char in "0123456789abcdef" for char in item["sha256"]) for item in items)
    except (ValueError, TypeError):
        return False


def policy(connection, content):
    result = json.loads((content / "certificates/policy.json").read_text(encoding="utf-8"))
    levels = {row[0] for row in connection.execute("SELECT id FROM curriculum_levels")}
    assessments = {row[0] for row in connection.execute("SELECT id FROM assessments")}
    mapping = result.get("course_assessments", {})
    if (result.get("version") not in {1, 2, 3} or result.get("issuer") != "MBANI Data Academy"
            or set(mapping) != levels or any(not isinstance(items, list) or not set(items) <= assessments for items in mapping.values())
            or result.get("academy_projects") != "all" or result.get("academy_capstones") != "all_with_recorded_rubric_review"):
        raise ValueError("The certificate completion policy does not match the authored curriculum.")
    return result


def eligibility(connection, content):
    rules = policy(connection, content)
    lessons = [dict(row) for row in connection.execute("SELECT id,level_id,title FROM lessons ORDER BY sequence")]
    completed = {row[0] for row in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    correct = {row[0] for row in connection.execute("SELECT DISTINCT exercise_id FROM exercise_attempts WHERE correct=1")}
    passed = {key for key, score in current_assessment_scores(connection).items() if score >= 80}
    exercises = [dict(row) for row in connection.execute("SELECT id,lesson_id,title,metadata_json FROM exercises WHERE active=1")]
    assessment_titles = dict(connection.execute("SELECT id,title FROM assessments"))
    courses = []
    for level in connection.execute("SELECT id,title FROM curriculum_levels WHERE status='available' AND id NOT IN ('data-analytics','ai-masterclass') ORDER BY number"):
        items = [item for item in lessons if item["level_id"] == level["id"]]
        ids = {item["id"] for item in items}
        tasks = [item for item in exercises if item["lesson_id"] in ids and not json.loads(item["metadata_json"]).get("optional", False)]
        missing_lessons = [{"id": item["id"], "title": item["title"]} for item in items if item["id"] not in completed]
        missing_exercises = [{"id": item["id"], "title": item["title"]} for item in tasks if item["id"] not in correct]
        missing_assessments = [{"id": item, "title": assessment_titles[item]} for item in rules["course_assessments"][level["id"]] if item not in passed]
        courses.append({"kind": "course", "scope_key": level["id"], "title": level["title"],
            "eligible": bool(items) and not (missing_lessons or missing_exercises or missing_assessments),
            "lessons_total": len(items), "lessons_completed": len(items)-len(missing_lessons),
            "exercises_total": len(tasks), "exercises_completed": len(tasks)-len(missing_exercises),
            "assessments_total": len(rules["course_assessments"][level["id"]]),
            "missing_lessons": missing_lessons, "missing_exercises": missing_exercises,
            "missing_assessments": missing_assessments})
    missing_projects, missing_capstones = [], []
    for project in connection.execute("SELECT id,title,metadata_json FROM projects ORDER BY id"):
        if json.loads(project["metadata_json"]).get("optional_extension", False) is True:
            continue
        latest = connection.execute("SELECT status,artifact_manifest_json FROM project_submissions WHERE project_id=? ORDER BY id DESC LIMIT 1", (project["id"],)).fetchone()
        if not latest or latest[0] not in {"submitted", "passed"} or not _manifest_ready(latest[1]):
            missing_projects.append({"id": project["id"], "title": project["title"]})
    for capstone in connection.execute("SELECT id,title FROM capstones ORDER BY id"):
        latest = connection.execute("SELECT id,status,artifact_manifest_json FROM capstone_submissions WHERE capstone_id=? ORDER BY id DESC LIMIT 1", (capstone["id"],)).fetchone()
        reviewed = False
        if latest and latest["status"] == "submitted" and _manifest_ready(latest["artifact_manifest_json"]):
            digest = _manifest_digest(latest["artifact_manifest_json"])
            review = connection.execute("SELECT decision,artifact_manifest_sha256 FROM human_submission_reviews WHERE target_type='capstone' AND target_id=? AND submission_id=? ORDER BY id DESC LIMIT 1", (capstone["id"], latest["id"])).fetchone()
            reviewed = bool(review and review[0] == "meets_rubric" and review[1] == digest)
        if not reviewed:
            missing_capstones.append(dict(capstone))
    missing_standalone = [{"id": item["id"], "title": item["title"]} for item in exercises if item["lesson_id"] is None and item["id"] not in correct and not json.loads(item["metadata_json"]).get("optional", False)]
    academy = {"kind": "academy", "scope_key": "academy", "title": "Data Science Academy Programme",
        "eligible": bool(courses) and all(item["eligible"] for item in courses) and not missing_projects and not missing_capstones and not missing_standalone,
        "courses_total": len(courses), "courses_completed": sum(item["eligible"] for item in courses),
        "missing_projects": missing_projects, "missing_capstones": missing_capstones, "missing_standalone_exercises": missing_standalone}
    paths = learning_paths.catalog(connection, content)["paths"]
    academy.update({"title": "MBANI Data Academy", "paths_total": 3,
        "paths_completed": sum(p["eligible"] for p in paths), "missing_paths": [{"id":p["id"],"title":p["title"]} for p in paths if not p["eligible"]]})
    academy["eligible"] = academy["eligible"] and all(p["eligible"] for p in paths)
    return {"courses": courses, "paths": paths, "academy": academy}


def read(connection, record_id):
    row = connection.execute("SELECT payload_json,digest FROM certificates WHERE id=?", (record_id,)).fetchone()
    if not row:
        return None
    payload = json.loads(row[0])
    if hashlib.sha256(canonical(payload)).hexdigest() != row[1]:
        raise ValueError("This certificate record failed its integrity check.")
    return {"certificate": payload, "digest": row[1]}


def catalog(connection, content):
    result = eligibility(connection, content)
    result["issued"] = [read(connection, row[0]) for row in connection.execute("SELECT id FROM certificates ORDER BY issued_at DESC,id")]
    return result


def issue(connection, content, scope, learner_name):
    if not isinstance(scope, str) or not isinstance(learner_name, str):
        raise ValueError("Choose a course or Academy certificate and enter the learner's name.")
    name = " ".join(unicodedata.normalize("NFC", learner_name).split())
    if not 2 <= len(name) <= 100 or any(unicodedata.category(char).startswith("C") for char in name):
        raise ValueError("Enter a learner name between 2 and 100 characters.")
    # Reserve the write lock through evidence checks and immutable record insertion.
    connection.execute("BEGIN IMMEDIATE")
    try:
        content_hash = curriculum_digest(content)
        previous = connection.execute("SELECT id FROM certificates WHERE scope_key=? AND learner_name=? AND content_hash=?", (scope, name, content_hash)).fetchone()
        if previous:
            result = read(connection, previous[0]); connection.commit(); return result
        status = eligibility(connection, content)
        selected = status["academy"] if scope == "academy" else next((item for item in status["courses"] + status["paths"] if item["scope_key"] == scope), None)
        if not selected or not selected["eligible"]:
            raise ValueError("Complete the listed lessons, required practice, current assessments and practical evidence/review requirements before issuing this certificate.")
        is_path = scope.startswith("path:")
        level_ids = {scope} if scope != "academy" else {row[0] for row in connection.execute("SELECT id FROM curriculum_levels WHERE status='available'")}
        lesson_ids = set(learning_paths.lesson_ids(selected)) if is_path else {row[0] for row in connection.execute("SELECT id,level_id FROM lessons") if row[1] in level_ids}
        lesson_evidence = [dict(row) for row in connection.execute("SELECT lesson_id,completed_at FROM lesson_progress WHERE completed_at IS NOT NULL ORDER BY lesson_id") if row["lesson_id"] in lesson_ids]
        exercises = {row[0] for row in connection.execute("SELECT id,lesson_id,metadata_json FROM exercises WHERE active=1") if row[1] in lesson_ids and not json.loads(row[2]).get("optional", False)}
        if scope == "academy" or (is_path and selected.get("require_standalone_practice")):
            exercises.update(row[0] for row in connection.execute("SELECT id,metadata_json FROM exercises WHERE active=1 AND lesson_id IS NULL") if not json.loads(row[1]).get("optional", False))
        exercise_evidence = [dict(row) for row in connection.execute("SELECT exercise_id,MAX(id) AS attempt_id FROM exercise_attempts WHERE correct=1 GROUP BY exercise_id ORDER BY exercise_id") if row["exercise_id"] in exercises]
        rules = policy(connection, content)
        assessments = set(learning_paths.assessment_ids(selected)) if is_path else {item for level in level_ids for item in rules["course_assessments"][level]}
        if scope == "academy":
            assessments.update(item for path in status["paths"] for item in learning_paths.assessment_ids(path))
        assessment_evidence = []
        for assessment_id in sorted(assessments):
            required_bank = json.loads(connection.execute("SELECT metadata_json FROM assessments WHERE id=?", (assessment_id,)).fetchone()[0]).get("bank_version", 1)
            for row in connection.execute("SELECT id,assessment_id,score,submitted_at,assessment_snapshot_json FROM assessment_attempts WHERE assessment_id=? AND passed=1 AND score>=80 AND status='submitted' ORDER BY id DESC", (assessment_id,)):
                snapshot = json.loads(row["assessment_snapshot_json"] or "{}")
                if snapshot.get("bank_version", 1) >= required_bank:
                    assessment_evidence.append({key:row[key] for key in ("id","assessment_id","score","submitted_at")} | {"bank_version":snapshot.get("bank_version",1),"required_bank_version":required_bank,"snapshot_sha256":hashlib.sha256(canonical(snapshot)).hexdigest()})
                    break
            else:
                raise ValueError("Current assessment evidence changed; complete the current bank before issuing.")
        evidence = {"lessons": lesson_evidence, "exercises": exercise_evidence, "assessments": assessment_evidence}
        if is_path or scope == "academy":
            path_items = [selected] if is_path else status["paths"]
            evidence["path_requirements"] = [{"id":p["id"], "lesson_ids":learning_paths.lesson_ids(p), "required_exercise_ids":p["required_exercise_ids"], "modules":[{"id":m["id"], "title":m["title"], "lesson_ids":m["lesson_ids"], "assessment_id":m["assessment_id"]} for m in p["modules"]], "assessment_ids":learning_paths.assessment_ids(p), "capstone_ids":p["capstone_ids"], "project_ids":p.get("project_ids", []), "require_standalone_practice":p.get("require_standalone_practice", False), "passing_score":80} for p in path_items]
            evidence["capstone_reviews"] = [item for p in path_items for item in p["capstone_evidence"]]
        if scope == "academy" or is_path:
            evidence["projects"] = [dict(row) for row in connection.execute("SELECT project_id,MAX(id) AS submission_id FROM project_submissions WHERE status IN ('submitted','passed') GROUP BY project_id ORDER BY project_id") if scope == "academy" or row["project_id"] in selected.get("project_ids", [])]
            evidence["capstones"] = [dict(row) for row in connection.execute("SELECT capstone_id,MAX(id) AS submission_id FROM capstone_submissions WHERE status='submitted' GROUP BY capstone_id ORDER BY capstone_id") if scope == "academy" or row["capstone_id"] in selected["capstone_ids"]]
            evidence["reviews"] = [dict(row) for row in connection.execute("SELECT id,target_id,submission_id,artifact_manifest_sha256,decision,reviewed_at FROM human_submission_reviews WHERE target_type='capstone' ORDER BY id") if scope == "academy" or row["target_id"] in selected["capstone_ids"]]
        issued_at = datetime.now(UTC).isoformat()
        payload = {"format": "mbani-completion-certificate-v2", "id": "MBANI-" + uuid.uuid4().hex.upper(),
            "kind": selected["kind"], "scope_key": scope, "title": selected["title"], "learner_name": name,
            "issuer": rules["issuer"], "issued_at": issued_at, "content_hash": content_hash,
            "policy_version": rules["version"], "evidence": evidence}
        from backend.certificate_verification import verification_url
        payload["verification_url"] = verification_url(payload["id"])
        digest = hashlib.sha256(canonical(payload)).hexdigest()
        connection.execute("INSERT INTO certificates VALUES (?,?,?,?,?,?,?)", (payload["id"], scope, name, content_hash, issued_at, canonical(payload).decode("utf-8"), digest))
        connection.commit()
        return {"certificate": payload, "digest": digest}
    except Exception:
        connection.rollback()
        raise
