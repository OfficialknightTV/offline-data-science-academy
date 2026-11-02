"""Curated video references and optional viewing records, independent of mastery."""
from datetime import UTC, date, datetime
import json
import re


def validate_catalog(content, lesson_ids):
    catalog = json.loads((content / "videos/catalog.json").read_text(encoding="utf-8"))
    from backend.learning_paths import video_lessons
    expected = video_lessons(content) if (content / "paths/catalog.json").is_file() else set(lesson_ids)
    if catalog.get("version") != 1 or set(catalog.get("lessons", {})) != expected or not expected <= set(lesson_ids):
        raise ValueError("The video catalogue must cover each video-eligible lesson exactly once.")
    resources = catalog.get("resources", {})
    for key, video in resources.items():
        if (not re.fullmatch(r"[a-z0-9-]{1,80}", key)
                or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video.get("video_id", ""))
                or any(not isinstance(video.get(field), str) or not video[field].strip() for field in ("title", "creator", "metadata_source", "review_basis"))):
            raise ValueError("A video reference has invalid identity or provenance.")
        date.fromisoformat(video["metadata_checked_on"])
        if not video["metadata_source"].startswith("https://"):
            raise ValueError("Video provenance needs an HTTPS source.")
    references = set()
    for lesson_id, items in catalog["lessons"].items():
        if not isinstance(items, list) or not 1 <= len(items) <= 2:
            raise ValueError("Each lesson needs one or two focused video references.")
        for item in items:
            start, end = item.get("start_seconds"), item.get("end_seconds")
            if (item.get("resource") not in resources or not re.fullmatch(r"[a-z0-9-]{1,150}", item.get("id", ""))
                    or item["id"] in references or type(start) is not int or not 0 <= start < 86400
                    or (end is not None and (type(end) is not int or not start < end <= 86400))
                    or any(not isinstance(item.get(field), str) or not item[field].strip() for field in ("focus", "practice_prompt", "compatibility_note"))):
                raise ValueError("A lesson video has invalid timing, focus or practice guidance.")
            references.add(item["id"])
    return catalog


def _catalog(connection, content):
    return validate_catalog(content, {row[0] for row in connection.execute("SELECT id FROM lessons")})


def _check_access(connection, lesson_id):
    row = connection.execute("SELECT l.prerequisites_json,c.status FROM lessons l JOIN curriculum_levels c ON c.id=l.level_id WHERE l.id=?", (lesson_id,)).fetchone()
    if not row:
        raise LookupError("Lesson not found.")
    completed = {item[0] for item in connection.execute("SELECT lesson_id FROM lesson_progress WHERE completed_at IS NOT NULL")}
    if row[1] != "available" or not set(json.loads(row[0])) <= completed:
        raise PermissionError("Complete the lesson prerequisites before opening its video support.")


def for_lesson(connection, content, lesson_id, path_id=None):
    _check_access(connection, lesson_id)
    catalog = _catalog(connection, content)
    if path_id is not None:
        from backend.learning_paths import get_definition, lesson_ids
        path = get_definition(content, path_id)
        if lesson_id not in lesson_ids(path):
            raise LookupError("This lesson does not belong to the selected path.")
        if not path["video_enabled"]:
            return {"lesson_id": lesson_id, "videos": [], "video_enabled": False}
    items = []
    for reference in catalog["lessons"].get(lesson_id, []):
        video = catalog["resources"][reference["resource"]]
        progress = connection.execute("SELECT position_seconds,watched,updated_at FROM video_progress WHERE lesson_id=? AND reference_id=?", (lesson_id, reference["id"])).fetchone()
        items.append({**video, **reference, "watch_url": "https://www.youtube.com/watch?v=" + video["video_id"] + "&t=" + str(reference["start_seconds"]),
            "progress": {"position_seconds": progress[0], "watched": bool(progress[1]), "updated_at": progress[2]} if progress else
                {"position_seconds": reference["start_seconds"], "watched": False, "updated_at": None}})
    return {"lesson_id": lesson_id, "videos": items}


def save_progress(connection, content, lesson_id, payload):
    if not isinstance(payload, dict) or set(payload) != {"reference_id", "position_seconds", "watched"}:
        raise ValueError("Save a video reference, bookmark time and watched marker.")
    position, watched = payload["position_seconds"], payload["watched"]
    if type(position) is not int or type(watched) is not bool or not isinstance(payload["reference_id"], str):
        raise ValueError("The bookmark time must be a whole number and the watched marker a boolean.")
    available = for_lesson(connection, content, lesson_id)
    reference = next((item for item in available["videos"] if item["id"] == payload["reference_id"]), None)
    if not reference or not reference["start_seconds"] <= position <= (reference["end_seconds"] or 86400):
        raise ValueError("Choose a bookmark within this lesson's video segment.")
    old = reference["progress"]
    if old["updated_at"] and old["position_seconds"] == position and old["watched"] == watched:
        return old
    updated = datetime.now(UTC).isoformat()
    connection.execute("INSERT INTO video_progress VALUES (?,?,?,?,?) ON CONFLICT(lesson_id,reference_id) DO UPDATE SET position_seconds=excluded.position_seconds,watched=excluded.watched,updated_at=excluded.updated_at",
        (lesson_id, reference["id"], position, int(watched), updated))
    connection.commit()
    return {"position_seconds": position, "watched": watched, "updated_at": updated}
