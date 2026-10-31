"""Versioned learning paths over the existing canonical lessons and learner data."""
import hashlib
import json
from pathlib import Path

PATH_IDS = {"data-science", "data-analytics", "ai-masterclass"}


def definition(content: Path):
    return json.loads((content / "paths/catalog.json").read_text(encoding="utf-8"))


def validate(connection, content):
    document = definition(content)
    if document.get("version") != 1 or {p.get("id") for p in document.get("paths", [])} != PATH_IDS or len(document["paths"]) != 3:
        raise ValueError("The path catalogue must define the three MBANI programmes.")
    lessons = {r[0]: json.loads(r[1]) for r in connection.execute("SELECT id,prerequisites_json FROM lessons")}
    assessments = {r[0] for r in connection.execute("SELECT id FROM assessments")}
    capstones = {r[0] for r in connection.execute("SELECT id FROM capstones")}
    released = {r[0] for r in connection.execute("SELECT l.id FROM lessons l JOIN curriculum_levels c ON c.id=l.level_id WHERE c.status='available'")}
    for path in document["paths"]:
        if path.get("status") not in {"available", "planned"} or type(path.get("video_enabled")) is not bool:
            raise ValueError("Invalid path release or video policy.")
        ids = lesson_ids(path)
        if len(ids) != sum(len(m["lesson_ids"]) for m in path["modules"]) or not set(ids) <= set(lessons):
            raise ValueError("Path lessons must exist and occur once within a path.")
        if any(not set(lessons[item]) <= set(ids) for item in ids):
            raise ValueError("A path is missing a required foundation lesson.")
        if path["status"] == "available":
            if not set(ids) <= released:
                raise ValueError("A path cannot release before its lessons are released.")
            checks = assessment_ids(path)
            if not ids or not path.get("final_assessment_id") or not path["capstone_ids"] or not set(checks) <= assessments or not set(path["capstone_ids"]) <= capstones:
                raise ValueError("Released paths require authored lessons, checkpoints and capstones.")
            if any(not m["lesson_ids"] or not m.get("assessment_id") for m in path["modules"]):
                raise ValueError("Every released path module requires lessons and a checkpoint.")
            if len({m['id'] for m in path['modules']}) != len(path['modules']) or len(set(checks)) != len(checks):
                raise ValueError("Path modules and checkpoints require unique IDs.")
            projects = {r[0] for r in connection.execute('SELECT id FROM projects')}
            if not set(path.get('project_ids', [])) <= projects:
                raise ValueError('Unknown path project.')
    return document


def lesson_ids(path):
    return [item for module in path["modules"] for item in module["lesson_ids"]]


def assessment_ids(path):
    return [m["assessment_id"] for m in path["modules"] if m.get("assessment_id")] + ([path["final_assessment_id"]] if path.get("final_assessment_id") else []) + path.get('additional_assessment_ids', [])


def get_definition(content, path_id):
    if path_id not in PATH_IDS:
        raise ValueError("Choose Data Science, Data Analytics or AI Masterclass.")
    return next(p for p in definition(content)["paths"] if p["id"] == path_id)


def manifest_ready(value):
    try:
        items = json.loads(value)
        return bool(items) and isinstance(items, list) and all(isinstance(x, dict) and isinstance(x.get('path'), str) and x['path'] and type(x.get('bytes')) is int and x['bytes'] > 0 and isinstance(x.get('sha256'), str) and len(x['sha256']) == 64 and all(c in '0123456789abcdef' for c in x['sha256']) for x in items)
    except (ValueError, TypeError):
        return False


def reviewed_capstone(connection, target):
    row = connection.execute("SELECT id,status,artifact_manifest_json FROM capstone_submissions WHERE capstone_id=? ORDER BY id DESC LIMIT 1", (target,)).fetchone()
    if not row or row["status"] != "submitted" or not manifest_ready(row["artifact_manifest_json"]):
        return None
    try:
        manifest = json.loads(row["artifact_manifest_json"])
        if not manifest or any(not isinstance(x, dict) or not x.get("path") or not x.get("bytes") or len(x.get("sha256", "")) != 64 for x in manifest):
            return None
        digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    except (ValueError, TypeError):
        return None
    review = connection.execute("SELECT id,artifact_manifest_sha256,decision,self_attested,reviewer_name,reviewer_role,rubric_json,notes,reviewed_at FROM human_submission_reviews WHERE target_type='capstone' AND target_id=? AND submission_id=? ORDER BY id DESC LIMIT 1", (target, row["id"])).fetchone()
    if review and review["decision"] == "meets_rubric" and review["artifact_manifest_sha256"] == digest:
        return {"capstone_id": target, "submission_id": row["id"], "review_id": review["id"], "self_attested": bool(review["self_attested"]), "reviewer_name":review["reviewer_name"], "reviewer_role":review["reviewer_role"], "rubric":json.loads(review["rubric_json"]), "notes":review["notes"], "reviewed_at":review["reviewed_at"], "artifact_manifest_sha256":digest}
    return None


def status(connection, content, path_id):
    path = get_definition(content, path_id)
    ids = lesson_ids(path)
    completed = {r[0] for r in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    correct = {r[0] for r in connection.execute("SELECT DISTINCT exercise_id FROM exercise_attempts WHERE correct=1")}
    scores = dict(connection.execute("SELECT assessment_id,MAX(score) FROM assessment_attempts WHERE passed=1 AND status='submitted' GROUP BY assessment_id"))
    titles = dict(connection.execute("SELECT id,title FROM lessons"))
    prerequisites = {r[0]: json.loads(r[1]) for r in connection.execute("SELECT id,prerequisites_json FROM lessons")}
    id_set = set(ids)
    required_exercises = [r[0] for r in connection.execute("SELECT id,lesson_id,metadata_json FROM exercises WHERE active=1") if (r[1] in id_set or (r[1] is None and path.get('require_standalone_practice'))) and not json.loads(r[2]).get("optional", False)]
    missing_exercises = [item for item in required_exercises if item not in correct]
    missing_checks = [item for item in assessment_ids(path) if scores.get(item, 0) < 80]
    capstones = [reviewed_capstone(connection, item) for item in path["capstone_ids"]]
    missing_capstones = [target for target, evidence in zip(path["capstone_ids"], capstones) if evidence is None]
    missing_projects = []
    for target in path.get('project_ids', []):
        row = connection.execute("SELECT status,artifact_manifest_json FROM project_submissions WHERE project_id=? ORDER BY id DESC LIMIT 1", (target,)).fetchone()
        if not row or row[0] not in {'submitted','passed'} or not manifest_ready(row[1]):
            missing_projects.append(target)
    modules = [{**m, "lessons_completed": sum(i in completed for i in m["lesson_ids"]), "checkpoint_score": scores.get(m.get("assessment_id"), 0),
        "lessons": [{"id": item, "title": titles[item], "completed": item in completed, "missing_prerequisites": [p for p in prerequisites[item] if p not in completed]} for item in m["lesson_ids"]]} for m in path["modules"]]
    next_id = next((i for i in ids if i not in completed and set(prerequisites[i]) <= completed), None) if path["status"] == "available" else None
    return {**path, "modules": modules, "lessons_total": len(ids), "lessons_completed": sum(i in completed for i in ids),
        "progress_percent": round(100 * sum(i in completed for i in ids) / len(ids)) if ids else 0,
        "next_lesson": {"id": next_id, "title": titles[next_id]} if next_id else None,
        "missing_lessons": [i for i in ids if i not in completed], "missing_exercises": missing_exercises, "required_exercise_ids": required_exercises,
        "missing_assessments": missing_checks, "missing_capstones": missing_capstones,
        "capstone_evidence": [item for item in capstones if item],
        "missing_projects": missing_projects, "exercises_total": len(required_exercises), "exercises_completed": len(required_exercises)-len(missing_exercises),
        "eligible": path["status"] == "available" and bool(ids) and all(i in completed for i in ids) and not (missing_exercises or missing_checks or missing_capstones or missing_projects),
        "scope_key": "path:" + path_id, "kind": "path"}


def catalog(connection, content):
    return {"version": 1, "paths": [status(connection, content, p["id"]) for p in definition(content)["paths"]]}


def video_lessons(content):
    return {item for p in definition(content)["paths"] if p["video_enabled"] for item in lesson_ids(p)}
