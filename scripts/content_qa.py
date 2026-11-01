"""Offline release checks for authored Academy learning content.

This deliberately checks relationships that a JSON schema alone cannot prove:
local Markdown links, released prerequisite paths, project prerequisite cycles, and
optional dataset references attached to exercises. It never accesses the network.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import CONTENT_DIR, FRONTEND_DIR
from backend.content_loader import (ContentValidationError, validate_content,
                                    validate_datasets, validate_exercises,
                                    validate_projects)

MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def _read_exercises(content_dir: Path) -> list[dict]:
    exercises: list[dict] = []
    for path in sorted((content_dir / "exercises").glob("*.json")):
        exercises.extend(json.loads(path.read_text(encoding="utf-8"))["exercises"])
    return exercises


def _local_link_target(body_path: Path, content_dir: Path, target: str) -> Path | None:
    """Return a safe local Markdown target, or None for anchors and external URLs."""
    target = target.strip().strip("<>")
    parsed = urlparse(target)
    if re.fullmatch(r'/assets/learning/[a-z0-9-]+\.svg', target):
        # The lesson renderer supports this narrow static-diagram namespace.
        # Resolve it against the served frontend, not a lesson's content folder.
        return FRONTEND_DIR / target.lstrip('/')
    if not target or target.startswith("#") or parsed.scheme or parsed.netloc:
        return None
    path_text = unquote(parsed.path)
    if not path_text:
        return None
    target_path = ((content_dir / path_text.lstrip("/")) if path_text.startswith("/") else (body_path.parent / path_text)).resolve()
    if content_dir.resolve() not in target_path.parents:
        raise ContentValidationError(f"Unsafe local Markdown link: {target}")
    return target_path


def _project_cycle_issues(projects: list[dict]) -> list[str]:
    by_id = {project["id"]: project for project in projects}
    visiting: set[str] = set()
    visited: set[str] = set()
    issues: list[str] = []

    def visit(project_id: str) -> None:
        if project_id in visiting:
            issues.append(f"Project prerequisite cycle includes {project_id}.")
            return
        if project_id in visited:
            return
        visiting.add(project_id)
        for prerequisite in by_id[project_id]["prerequisite_project_ids"]:
            visit(prerequisite)
        visiting.remove(project_id)
        visited.add(project_id)

    for project_id in by_id:
        visit(project_id)
    return issues


def check(content_dir: Path = CONTENT_DIR) -> tuple[list[str], dict[str, int]]:
    """Return release-blocking content issues and a small offline coverage report."""
    issues: list[str] = []
    metrics = {"lessons": 0, "markdown_links": 0, "exercises": 0, "exercise_dataset_links": 0, "datasets": 0, "projects": 0}
    try:
        curriculum, catalog = validate_content(content_dir)
        exercises = validate_exercises(content_dir)
        datasets = validate_datasets(content_dir)
        projects = validate_projects(content_dir)
    except (OSError, json.JSONDecodeError, ContentValidationError) as error:
        return [f"Structured content validation failed: {error}"], metrics

    metrics.update(lessons=len(curriculum["lessons"]), exercises=len(exercises), datasets=len(datasets), projects=len(projects))
    content_root = content_dir.resolve()
    lesson_ids = {lesson["id"] for lesson in curriculum["lessons"]}
    level_status = {level["id"]: level["status"] for level in catalog["levels"]}
    dataset_ids = {dataset["id"] for dataset in datasets}

    for lesson in curriculum["lessons"]:
        if level_status[lesson["level_id"]] == "available":
            unreleased = [lesson_id for lesson_id in lesson["prerequisites"]
                          if level_status[next(item["level_id"] for item in curriculum["lessons"] if item["id"] == lesson_id)] != "available"]
            if unreleased:
                issues.append(f"Available lesson {lesson['id']} depends on unreleased lessons: {', '.join(unreleased)}.")
        body_path = (content_dir / lesson["body_path"]).resolve()
        try:
            body = body_path.read_text(encoding="utf-8")
        except OSError as error:
            issues.append(f"Cannot read lesson body for {lesson['id']}: {error}")
            continue
        if not body.strip():
            issues.append(f"Lesson body is empty: {lesson['id']}.")
        for target in MARKDOWN_LINK.findall(body):
            metrics["markdown_links"] += 1
            try:
                local_target = _local_link_target(body_path, content_root, target)
            except ContentValidationError as error:
                issues.append(f"Lesson {lesson['id']}: {error}")
                continue
            if local_target is not None and not local_target.is_file():
                issues.append(f"Lesson {lesson['id']} has broken local Markdown link: {target}")

    for exercise in _read_exercises(content_dir):
        # validate_exercises already proves a lesson_id exists; this explicit check
        # keeps the QA report useful if the validator contract changes later.
        if exercise.get("lesson_id") and exercise["lesson_id"] not in lesson_ids:
            issues.append(f"Exercise {exercise['id']} references missing lesson {exercise['lesson_id']}.")
        referenced = exercise.get("dataset_ids", [])
        if referenced is None:
            referenced = []
        if not isinstance(referenced, list) or not all(isinstance(item, str) for item in referenced):
            issues.append(f"Exercise {exercise['id']} has invalid dataset_ids metadata.")
            continue
        metrics["exercise_dataset_links"] += len(referenced)
        unknown = sorted(set(referenced) - dataset_ids)
        if unknown:
            issues.append(f"Exercise {exercise['id']} references unknown datasets: {', '.join(unknown)}.")

    issues.extend(_project_cycle_issues(projects))
    return issues, metrics


if __name__ == "__main__":
    failures, coverage = check()
    if failures:
        print("ACADEMY CONTENT QA: NEEDS ATTENTION")
        print("\n".join(f"- {failure}" for failure in failures))
        raise SystemExit(1)
    print("ACADEMY CONTENT QA: OK")
    print("Coverage: " + ", ".join(f"{name}={value}" for name, value in coverage.items()))
