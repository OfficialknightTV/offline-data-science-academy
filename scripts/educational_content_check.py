"""Structural screen for the released learner path; not a pedagogy certification."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"


def check() -> list[str]:
    catalog = json.loads((CONTENT / "curriculum" / "catalog.json").read_text(encoding="utf-8"))
    curriculum = json.loads((CONTENT / "curriculum" / "curriculum.json").read_text(encoding="utf-8"))
    available = {item["id"] for item in catalog["levels"] if item["status"] == "available"}
    issues: list[str] = []
    for lesson in curriculum["lessons"]:
        if lesson["level_id"] not in available:
            continue
        path = CONTENT / "lessons" / lesson["body_path"].split("lessons/", 1)[-1]
        if not path.is_file():
            issues.append(f"{lesson['id']}: lesson body is missing")
            continue
        body = path.read_text(encoding="utf-8").casefold()
        if len(body) < 400:
            issues.append(f"{lesson['id']}: lesson body is too short")
        if "##" not in body:
            issues.append(f"{lesson['id']}: missing structured section headings")
        if not any(term in body for term in ("step", "workflow", "practice", "try this", "how to")):
            issues.append(f"{lesson['id']}: missing procedural guidance")
        if not any(term in body for term in ("check yourself", "your turn", "exercise", "practice")):
            issues.append(f"{lesson['id']}: missing learner self-check or practice cue")
    return issues


if __name__ == "__main__":
    problems = check()
    if problems:
        print("ACADEMY EDUCATIONAL CONTENT QA: FAILED")
        print("\n".join(f"- {item}" for item in problems))
        raise SystemExit(1)
    print("ACADEMY EDUCATIONAL CONTENT QA: OK - released lesson structure passed.")
