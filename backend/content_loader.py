import json
import sqlite3
import csv
import math
from backend.grading import validate_contract
from pathlib import Path


class ContentValidationError(ValueError):
    """Raised when authored Academy content cannot safely be loaded."""


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ContentValidationError(f"Cannot read {path.name}: {error}") from error


def _unique_ids(items: list[dict], label: str) -> set[str]:
    identifiers = [item.get("id") for item in items]
    if any(not isinstance(identifier, str) or not identifier for identifier in identifiers):
        raise ContentValidationError(f"Every {label} must have a non-empty string id.")
    if len(identifiers) != len(set(identifiers)):
        raise ContentValidationError(f"Duplicate {label} ids found.")
    return set(identifiers)


def validate_content(content_dir: Path) -> tuple[dict, dict]:
    """Validate the authored curriculum graph before it reaches learner data."""
    curriculum = _read_json(content_dir / "curriculum" / "curriculum.json")
    catalog = _read_json(content_dir / "curriculum" / "catalog.json")
    for document, keys in ((curriculum, ("lessons",)), (catalog, ("levels", "modules", "units"))):
        if not all(isinstance(document.get(key), list) for key in keys):
            raise ContentValidationError("Curriculum content has a missing or invalid collection.")

    level_ids = _unique_ids(catalog["levels"], "level")
    module_ids = _unique_ids(catalog["modules"], "module")
    unit_ids = _unique_ids(catalog["units"], "unit")
    lesson_ids = _unique_ids(curriculum["lessons"], "lesson")
    if {level.get("number") for level in catalog["levels"]} != set(range(len(catalog["levels"]))):
        raise ContentValidationError("Levels must use unique consecutive numbers starting at 0.")
    if any(level.get("status") not in {"available", "planned"} for level in catalog["levels"]):
        raise ContentValidationError("Levels must have an available or planned status.")
    module_levels = {module["id"]: module.get("level_id") for module in catalog["modules"]}
    unit_levels: dict[str, str | None] = {}
    for module in catalog["modules"]:
        if module.get("level_id") not in level_ids:
            raise ContentValidationError(f"Module {module['id']} references an unknown level.")
    for unit in catalog["units"]:
        if unit.get("module_id") not in module_ids:
            raise ContentValidationError(f"Unit {unit['id']} references an unknown module.")
        unit_levels[unit["id"]] = module_levels[unit["module_id"]]
    for group, label in ((catalog["modules"], "module"), (catalog["units"], "unit")):
        parent_key = "level_id" if label == "module" else "module_id"
        seen: set[tuple[str, int]] = set()
        for item in group:
            if not isinstance(item.get("sequence"), int) or item["sequence"] <= 0:
                raise ContentValidationError(f"{label.title()} {item['id']} has an invalid sequence.")
            key = (item[parent_key], item["sequence"])
            if key in seen: raise ContentValidationError(f"Duplicate {label} sequence under {item[parent_key]}.")
            seen.add(key)
    graph: dict[str, list[str]] = {}
    for lesson in curriculum["lessons"]:
        required = ("level_id", "unit_id", "title", "summary", "estimated_minutes", "objectives", "prerequisites", "body_path", "sequence")
        if any(key not in lesson for key in required):
            raise ContentValidationError(f"Lesson {lesson['id']} is missing required metadata.")
        if lesson["level_id"] not in level_ids or lesson["unit_id"] not in unit_ids:
            raise ContentValidationError(f"Lesson {lesson['id']} references an unknown level or unit.")
        if unit_levels[lesson["unit_id"]] != lesson["level_id"]:
            raise ContentValidationError(f"Lesson {lesson['id']} is assigned to a unit in another level.")
        if not isinstance(lesson["objectives"], list) or not lesson["objectives"] or not isinstance(lesson["prerequisites"], list):
            raise ContentValidationError(f"Lesson {lesson['id']} has invalid objectives or prerequisites.")
        if not isinstance(lesson["estimated_minutes"], int) or lesson["estimated_minutes"] <= 0 or not isinstance(lesson["sequence"], int) or lesson["sequence"] <= 0:
            raise ContentValidationError(f"Lesson {lesson['id']} has an invalid estimated time.")
        body_path = (content_dir / lesson["body_path"]).resolve()
        if content_dir.resolve() not in body_path.parents or not body_path.is_file():
            raise ContentValidationError(f"Lesson {lesson['id']} has a missing or unsafe body path.")
        unknown = set(lesson["prerequisites"]) - lesson_ids
        if unknown:
            raise ContentValidationError(f"Lesson {lesson['id']} has unknown prerequisites: {sorted(unknown)}")
        graph[lesson["id"]] = lesson["prerequisites"]

    visiting: set[str] = set(); visited: set[str] = set()
    def visit(lesson_id: str) -> None:
        if lesson_id in visiting:
            raise ContentValidationError(f"Prerequisite cycle includes {lesson_id}.")
        if lesson_id not in visited:
            visiting.add(lesson_id)
            for prerequisite in graph[lesson_id]: visit(prerequisite)
            visiting.remove(lesson_id); visited.add(lesson_id)
    for lesson_id in graph: visit(lesson_id)
    if len({lesson["sequence"] for lesson in curriculum["lessons"]}) != len(curriculum["lessons"]):
        raise ContentValidationError("Lesson sequences must be unique.")
    lessons_by_level = {lesson["level_id"] for lesson in curriculum["lessons"]}
    missing_available = [level["id"] for level in catalog["levels"] if level["status"] == "available" and level["id"] not in lessons_by_level]
    if missing_available:
        raise ContentValidationError(f"Available levels require authored lessons: {missing_available}")
    return curriculum, catalog


def seed_curriculum(connection: sqlite3.Connection, content_dir: Path) -> None:
    curriculum, catalog = validate_content(content_dir)
    for level in catalog["levels"]:
        connection.execute(
            """INSERT INTO curriculum_levels(id, number, title, description, status) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET number=excluded.number, title=excluded.title,
               description=excluded.description, status=excluded.status""",
            (level["id"], level["number"], level["title"], level["description"], level["status"]),
        )
    for module in catalog["modules"]:
        connection.execute("""INSERT INTO modules(id, level_id, title, description, sequence) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET level_id=excluded.level_id, title=excluded.title,
            description=excluded.description, sequence=excluded.sequence""",
            (module["id"], module["level_id"], module["title"], module["description"], module["sequence"]))
    for unit in catalog["units"]:
        connection.execute("""INSERT INTO units(id, module_id, title, description, sequence) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET module_id=excluded.module_id, title=excluded.title,
            description=excluded.description, sequence=excluded.sequence""",
            (unit["id"], unit["module_id"], unit["title"], unit["description"], unit["sequence"]))
    connection.execute("DELETE FROM curriculum_levels WHERE id = 'advanced'")
    for lesson in curriculum["lessons"]:
        connection.execute(
            """INSERT INTO lessons
            (id, level_id, title, summary, estimated_minutes, objectives_json, prerequisites_json, body_path, sequence, unit_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET level_id=excluded.level_id, title=excluded.title,
            summary=excluded.summary, estimated_minutes=excluded.estimated_minutes,
            objectives_json=excluded.objectives_json, prerequisites_json=excluded.prerequisites_json,
            body_path=excluded.body_path, sequence=excluded.sequence, unit_id=excluded.unit_id""",
            (lesson["id"], lesson["level_id"], lesson["title"], lesson["summary"], lesson["estimated_minutes"],
             json.dumps(lesson["objectives"]), json.dumps(lesson["prerequisites"]), lesson["body_path"], lesson["sequence"], lesson.get("unit_id")),
        )
    connection.commit()


def seed_exercises(connection: sqlite3.Connection, content_dir: Path) -> None:
    exercises = validate_exercises(content_dir)
    for exercise in exercises:
        connection.execute(
            """INSERT INTO exercises (id, lesson_id, title, type, guidance_level, difficulty, prompt,
               metadata_json, hints_json, solution, explanation, skill_id, tool_id, mastery_weight, active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
               ON CONFLICT(id) DO UPDATE SET title=excluded.title, type=excluded.type,
               guidance_level=excluded.guidance_level, difficulty=excluded.difficulty, prompt=excluded.prompt,
               metadata_json=excluded.metadata_json, hints_json=excluded.hints_json, solution=excluded.solution,
               explanation=excluded.explanation, skill_id=excluded.skill_id, tool_id=excluded.tool_id,
               mastery_weight=excluded.mastery_weight, active=1""",
            (exercise["id"], exercise.get("lesson_id"), exercise["title"], exercise["type"],
             exercise["guidance_level"], exercise["difficulty"], exercise["prompt"],
             json.dumps(exercise["metadata"]), json.dumps(exercise["hints"]), exercise["solution"],
             exercise["explanation"], exercise["skill_id"], exercise.get("tool_id"), exercise.get("mastery_weight", 1)),
        )
    identifiers = [exercise["id"] for exercise in exercises]
    placeholders = ",".join("?" for _ in identifiers)
    connection.execute(f"UPDATE exercises SET active=0 WHERE id NOT IN ({placeholders})", identifiers)
    connection.commit()


def validate_exercises(content_dir: Path) -> list[dict]:
    exercises = []
    paths = sorted((content_dir / "exercises").glob("*.json"))
    if not paths:
        raise ContentValidationError("Exercise content has no exercise files.")
    for path in paths:
        document = _read_json(path)
        items = document.get("exercises")
        if not isinstance(items, list):
            raise ContentValidationError(f"Exercise content in {path.name} has a missing or invalid exercises collection.")
        exercises.extend(items)
    _unique_ids(exercises, "exercise")
    supported = {"multiple_choice", "true_false", "fill_blank", "python_code", "sql"}
    curriculum, _ = validate_content(content_dir)
    lesson_ids = {lesson["id"] for lesson in curriculum["lessons"]}
    for exercise in exercises:
        required = ("title", "type", "guidance_level", "difficulty", "prompt", "metadata", "hints", "solution", "explanation", "skill_id")
        if any(field not in exercise for field in required):
            raise ContentValidationError(f"Exercise {exercise['id']} is missing required metadata.")
        if exercise["type"] not in supported or exercise["guidance_level"] not in {"guided", "partially_guided", "independent", "professional"} or exercise["difficulty"] not in {"beginner", "intermediate", "advanced"}:
            raise ContentValidationError(f"Exercise {exercise['id']} has an unsupported type.")
        if not isinstance(exercise["title"], str) or not exercise["title"].strip() or not isinstance(exercise["prompt"], str) or not exercise["prompt"].strip() or not isinstance(exercise["skill_id"], str) or not exercise["skill_id"].strip() or not isinstance(exercise["solution"], str) or not exercise["solution"].strip() or not isinstance(exercise["explanation"], str) or not exercise["explanation"].strip() or not isinstance(exercise["metadata"], dict) or not isinstance(exercise["hints"], list) or not exercise["hints"] or not all(isinstance(hint, str) and hint.strip() for hint in exercise["hints"]):
            raise ContentValidationError(f"Exercise {exercise['id']} has invalid metadata or hints.")
        lesson_id = exercise.get("lesson_id")
        if "optional" in exercise["metadata"] and not isinstance(exercise["metadata"]["optional"], bool):
            raise ContentValidationError(f"Exercise {exercise['id']} has an invalid optional-practice flag.")
        if lesson_id is None:
            if exercise.get("standalone") is not True:
                raise ContentValidationError(f"Standalone exercise {exercise['id']} must explicitly set standalone to true.")
        elif not isinstance(lesson_id, str) or not lesson_id.strip() or lesson_id not in lesson_ids:
            raise ContentValidationError(f"Exercise {exercise['id']} references an unknown lesson.")
        elif exercise.get("standalone", False):
            raise ContentValidationError(f"Lesson-linked exercise {exercise['id']} cannot be standalone.")
        if exercise.get("tool_id") is not None and (not isinstance(exercise["tool_id"], str) or not exercise["tool_id"].strip()):
            raise ContentValidationError(f"Exercise {exercise['id']} has an invalid tool id.")
        weight = exercise.get("mastery_weight", 1)
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight <= 0:
            raise ContentValidationError(f"Exercise {exercise['id']} has an invalid mastery weight.")
        if exercise["type"] == "multiple_choice":
            options = exercise["metadata"].get("options"); answer = exercise["metadata"].get("correct_option")
            option_ids = [option.get("id") for option in options] if isinstance(options, list) else []
            if not isinstance(options, list) or len(options) < 2 or not all(isinstance(option, dict) and isinstance(option.get("id"), str) and option["id"].strip() and isinstance(option.get("text"), str) and option["text"].strip() for option in options) or len(option_ids) != len(set(option_ids)) or answer not in set(option_ids):
                raise ContentValidationError(f"Multiple-choice exercise {exercise['id']} has invalid options or answer.")
        if exercise["type"] in {"true_false", "fill_blank"}:
            answers = exercise["metadata"].get("accepted_answers")
            if not isinstance(answers, list) or not answers or not all(isinstance(answer, str) and answer.strip() for answer in answers):
                raise ContentValidationError(f"Exercise {exercise['id']} is missing accepted answers.")
        if exercise["type"] == "python_code" and not isinstance(exercise["metadata"].get("expected_output"), str):
            raise ContentValidationError(f"Python exercise {exercise['id']} is missing expected output.")
        if exercise["type"] == "python_code" and "function_contract" in exercise["metadata"]:
            try:
                validate_contract(exercise["metadata"]["function_contract"])
            except ValueError as error:
                raise ContentValidationError(f"Exercise {exercise['id']}: {error}") from error
        if exercise["type"] == "sql":
            columns = exercise["metadata"].get("expected_columns"); rows = exercise["metadata"].get("expected_rows")
            if not isinstance(columns, list) or not all(isinstance(column, str) and column.strip() for column in columns) or len(columns) != len(set(columns)) or not isinstance(rows, list) or not all(isinstance(row, list) and len(row) == len(columns) for row in rows):
                raise ContentValidationError(f"SQL exercise {exercise['id']} has invalid expected result metadata.")
    return exercises


def seed_assessments(connection: sqlite3.Connection, content_dir: Path) -> None:
    assessments = validate_assessments(content_dir)
    for assessment in assessments:
        metadata = {"prerequisite_lesson_ids": assessment["prerequisite_lesson_ids"], "required_question_ids": assessment["required_question_ids"], "duration_minutes": assessment["duration_minutes"], "bank_version": assessment.get("bank_version", 1)}
        connection.execute("""INSERT INTO assessments(id, title, scope, passing_score, questions_json, instructions, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET title=excluded.title, scope=excluded.scope,
            passing_score=excluded.passing_score, questions_json=excluded.questions_json, instructions=excluded.instructions, metadata_json=excluded.metadata_json""",
            (assessment["id"], assessment["title"], assessment["scope"], assessment["passing_score"],
             json.dumps(assessment["questions"]), assessment["instructions"], json.dumps(metadata)))
    connection.commit()


def validate_assessments(content_dir: Path) -> list[dict]:
    document = _read_json(content_dir / "assessments" / "starter_assessments.json")
    assessments = document.get("assessments")
    if not isinstance(assessments, list):
        raise ContentValidationError("Assessment content has a missing or invalid assessments collection.")
    _unique_ids(assessments, "assessment")
    curriculum, _ = validate_content(content_dir)
    lesson_ids = {lesson["id"] for lesson in curriculum["lessons"]}
    for assessment in assessments:
        required = ("title", "scope", "passing_score", "duration_minutes", "instructions", "questions", "prerequisite_lesson_ids", "required_question_ids")
        if any(field not in assessment for field in required) or not isinstance(assessment["questions"], list) or not assessment["questions"]:
            raise ContentValidationError(f"Assessment {assessment['id']} has invalid metadata or no questions.")
        if type(assessment.get("bank_version", 1)) is not int or assessment.get("bank_version", 1) < 1:
            raise ContentValidationError("Invalid assessment bank version.")
        if not isinstance(assessment["passing_score"], int) or not 0 <= assessment["passing_score"] <= 100:
            raise ContentValidationError(f"Assessment {assessment['id']} has an invalid passing score.")
        if not isinstance(assessment["duration_minutes"], int) or not 1 <= assessment["duration_minutes"] <= 180:
            raise ContentValidationError(f"Assessment {assessment['id']} has an invalid duration.")
        if not isinstance(assessment["prerequisite_lesson_ids"], list) or not set(assessment["prerequisite_lesson_ids"]) <= lesson_ids:
            raise ContentValidationError(f"Assessment {assessment['id']} has invalid prerequisite lessons.")
        _unique_ids(assessment["questions"], f"question in {assessment['id']}")
        question_ids = {question["id"] for question in assessment["questions"]}
        if "knowledge_only" in assessment and type(assessment["knowledge_only"]) is not bool:
            raise ContentValidationError("knowledge_only must be a boolean")
        required_question_ids = assessment["required_question_ids"]
        if (not isinstance(required_question_ids, list) or not set(required_question_ids) <= question_ids
                or (not required_question_ids and not assessment.get("knowledge_only", False))):
            raise ContentValidationError(f"Assessment {assessment['id']} has invalid required practical questions.")
        practical_question_ids = {
            question["id"] for question in assessment["questions"]
            if question.get("type") in {"python_code", "sql_query"}
        }
        if not set(required_question_ids) <= practical_question_ids:
            raise ContentValidationError(
                f"Assessment {assessment['id']} requires a non-practical question for passing."
            )
        for question in assessment["questions"]:
            if question.get("type") not in {"multiple_choice", "true_false", "fill_blank", "python_code", "sql_query"} or not isinstance(question.get("prompt"), str) or not question["prompt"].strip() or not isinstance(question.get("skill_id"), str) or not question["skill_id"].strip() or not isinstance(question.get("correct_answers"), list) or not question["correct_answers"]:
                raise ContentValidationError(f"Assessment {assessment['id']} has an unsupported or ungradable question.")
            if question["type"] == "multiple_choice":
                options = question.get("options")
                if not isinstance(options, list) or len(options) < 2 or not all(isinstance(option, dict) and isinstance(option.get("id"), str) and isinstance(option.get("text"), str) for option in options):
                    raise ContentValidationError(f"Assessment {assessment['id']} has invalid multiple-choice options.")
                option_ids = [option["id"] for option in options]
                if len(option_ids) != len(set(option_ids)) or not set(question["correct_answers"]) <= set(option_ids):
                    raise ContentValidationError(f"Assessment {assessment['id']} has invalid multiple-choice answers.")
            if question["type"] == "python_code" and (not isinstance(question.get("metadata"), dict) or not isinstance(question["metadata"].get("expected_output"), str)):
                raise ContentValidationError(f"Assessment {assessment['id']} has invalid Python assessment metadata.")
            if question["type"] == "python_code" and "function_contract" in question.get("metadata", {}):
                try:
                    validate_contract(question["metadata"]["function_contract"])
                except ValueError as error:
                    raise ContentValidationError(f"Question {question['id']}: {error}") from error
            if question["type"] == "sql_query" and (not isinstance(question.get("metadata"), dict) or not isinstance(question["metadata"].get("expected_columns"), list) or not isinstance(question["metadata"].get("expected_rows"), list)):
                raise ContentValidationError(f"Assessment {assessment['id']} has invalid SQL assessment metadata.")
    return assessments


def validate_datasets(content_dir: Path) -> list[dict]:
    document = _read_json(content_dir / "datasets" / "catalog.json")
    datasets = document.get("datasets")
    if not isinstance(datasets, list):
        raise ContentValidationError("Dataset catalog has a missing or invalid datasets collection.")
    _unique_ids(datasets, "dataset")
    for dataset in datasets:
        required = ("title", "category", "path", "readme_path", "license", "source", "description", "schema", "suggested_exercises", "suggested_projects")
        if any(field not in dataset for field in required) or not dataset["schema"]:
            raise ContentValidationError(f"Dataset {dataset['id']} is missing required metadata.")
        data_path = (content_dir / dataset["path"]).resolve(); readme_path = (content_dir / dataset["readme_path"]).resolve()
        if content_dir.resolve() not in data_path.parents or not data_path.is_file() or not readme_path.is_file():
            raise ContentValidationError(f"Dataset {dataset['id']} has a missing or unsafe data/readme path.")
        with data_path.open(encoding="utf-8", newline="") as stream:
            headers = next(csv.reader(stream), [])
        if headers != [column["name"] for column in dataset["schema"]]:
            raise ContentValidationError(f"Dataset {dataset['id']} schema does not match CSV headers.")
    return datasets


def validate_career_content(content_dir: Path) -> dict:
    """Validate local portfolio guidance and professional case-practice content."""
    document = _read_json(content_dir / "career" / "catalog.json")
    assets = document.get("assets")
    practice = document.get("practice")
    if not isinstance(assets, list) or not isinstance(practice, list) or not assets or not practice:
        raise ContentValidationError("Career content must include non-empty assets and practice collections.")
    asset_ids = _unique_ids(assets, "career asset")
    _unique_ids(practice, "career practice")
    asset_kinds = {"guide", "template"}
    for asset in assets:
        if asset.get("kind") not in asset_kinds or not isinstance(asset.get("title"), str) or not asset["title"].strip() or not isinstance(asset.get("path"), str) or not asset["path"].strip():
            raise ContentValidationError(f"Career asset {asset['id']} has invalid metadata.")
        path = (content_dir / asset["path"]).resolve()
        if content_dir.resolve() not in path.parents or not path.is_file() or not path.read_text(encoding="utf-8").strip():
            raise ContentValidationError(f"Career asset {asset['id']} has a missing, unsafe, or empty path.")
    for item in practice:
        required = ("title", "type", "difficulty", "estimated_minutes", "prompt", "skills", "deliverables", "evaluation_criteria", "asset_ids")
        if any(key not in item for key in required):
            raise ContentValidationError(f"Career practice {item['id']} is missing required metadata.")
        if item["type"] not in {"interview", "case"} or item["difficulty"] not in {"intermediate", "advanced", "professional"}:
            raise ContentValidationError(f"Career practice {item['id']} has invalid type or difficulty.")
        if not isinstance(item["estimated_minutes"], int) or item["estimated_minutes"] <= 0 or not isinstance(item["prompt"], str) or not item["prompt"].strip():
            raise ContentValidationError(f"Career practice {item['id']} has invalid duration or prompt.")
        if not all(isinstance(item[key], list) and item[key] and all(isinstance(value, str) and value.strip() for value in item[key]) for key in ("skills", "deliverables", "evaluation_criteria", "asset_ids")):
            raise ContentValidationError(f"Career practice {item['id']} has invalid lists.")
        if not set(item["asset_ids"]) <= asset_ids:
            raise ContentValidationError(f"Career practice {item['id']} references an unknown asset.")
    return document


def validate_projects(content_dir: Path) -> list[dict]:
    document = _read_json(content_dir / "projects" / "catalog.json")
    projects = document.get("projects")
    if not isinstance(projects, list):
        raise ContentValidationError("Project catalog has a missing or invalid projects collection.")
    _unique_ids(projects, "project")
    human_review_rubric = _validate_human_review_rubric(
        document.get("human_review_rubric"), "Project catalog"
    )
    _, catalog = validate_content(content_dir)
    level_ids = {item["id"] for item in catalog["levels"]}
    dataset_ids = {item["id"] for item in validate_datasets(content_dir)}
    for project in projects:
        # Use the catalog rubric by default; validate an authored per-project
        # override against the same five human-only criteria and anchors.
        project["human_review_rubric"] = _validate_human_review_rubric(project.get("human_review_rubric", human_review_rubric), "Project " + project["id"])
        required = ("title", "level_id", "guidance_level", "estimated_hours", "skill_ids", "difficulty", "prerequisite_project_ids", "business_problem", "dataset_ids", "requirements", "deliverables", "required_artifacts", "rubric", "checklist")
        if any(field not in project for field in required):
            raise ContentValidationError(f"Project {project['id']} is missing required metadata.")
        if project["level_id"] not in level_ids or project["guidance_level"] not in {"guided", "partially_guided", "independent", "professional"} or project["difficulty"] not in {"beginner", "intermediate", "advanced"}:
            raise ContentValidationError(f"Project {project['id']} has invalid level or guidance.")
        if "optional_extension" in project and type(project["optional_extension"]) is not bool:
            raise ContentValidationError(f"Project {project['id']} has an invalid optional-extension flag.")
        if not isinstance(project["estimated_hours"], int) or project["estimated_hours"] <= 0:
            raise ContentValidationError(f"Project {project['id']} has invalid estimated hours.")
        if not set(project["dataset_ids"]) <= dataset_ids or not all(isinstance(project[key], list) and project[key] for key in ("skill_ids", "requirements", "deliverables", "required_artifacts", "rubric", "checklist")):
            raise ContentValidationError(f"Project {project['id']} has invalid datasets or project lists.")
        if not all(isinstance(item, dict) and {"name", "extensions", "minimum_bytes", "maximum_bytes"} <= set(item) and isinstance(item["extensions"], list) and item["minimum_bytes"] >= 0 and item["maximum_bytes"] >= item["minimum_bytes"] for item in project["required_artifacts"]):
            raise ContentValidationError(f"Project {project['id']} has invalid artifact requirements.")
        if not all(isinstance(item, dict) and {"id", "label", "weight", "minimum", "evidence_required"} <= set(item) and isinstance(item["weight"], int) and isinstance(item["minimum"], int) for item in project["rubric"]):
            raise ContentValidationError(f"Project {project['id']} has an invalid rubric.")
        if not isinstance(project["prerequisite_project_ids"], list) or not all(isinstance(item, str) for item in project["prerequisite_project_ids"]):
            raise ContentValidationError(f"Project {project['id']} has invalid prerequisites.")
    project_ids = {project["id"] for project in projects}
    for project in projects:
        if project["id"] in project["prerequisite_project_ids"] or not set(project["prerequisite_project_ids"]) <= project_ids:
            raise ContentValidationError(f"Project {project['id']} has unknown or self-referencing prerequisites.")
    return projects


def seed_projects(connection: sqlite3.Connection, content_dir: Path) -> None:
    for project in validate_projects(content_dir):
        metadata = {key: value for key, value in project.items() if key not in {"id", "title", "level_id", "guidance_level", "estimated_hours"}}
        connection.execute("""INSERT INTO projects(id, title, level_id, guidance_level, estimated_hours, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, level_id=excluded.level_id,
            guidance_level=excluded.guidance_level, estimated_hours=excluded.estimated_hours, metadata_json=excluded.metadata_json""",
            (project["id"], project["title"], project["level_id"], project["guidance_level"], project["estimated_hours"], json.dumps(metadata)))
    connection.commit()


def validate_capstones(content_dir: Path) -> list[dict]:
    document = _read_json(content_dir / "capstones" / "catalog.json")
    capstones = document.get("capstones")
    if not isinstance(capstones, list) or not capstones:
        raise ContentValidationError("Capstone catalog has a missing or invalid capstones collection.")
    _unique_ids(capstones, "capstone")
    human_review_rubric = _validate_human_review_rubric(
        document.get("human_review_rubric"), "Capstone catalog"
    )
    project_ids = {project["id"] for project in validate_projects(content_dir)}
    assessment_ids = {assessment["id"] for assessment in validate_assessments(content_dir)}
    required = ("title", "scope", "estimated_hours", "prerequisite_project_ids", "prerequisite_assessment_ids",
                "skill_ids", "requirements", "evidence_requirements")
    for capstone in capstones:
        capstone["human_review_rubric"] = _validate_human_review_rubric(capstone.get("human_review_rubric", human_review_rubric), "Capstone " + capstone["id"])
        if any(field not in capstone for field in required):
            raise ContentValidationError(f"Capstone {capstone['id']} is missing required metadata.")
        if not isinstance(capstone["title"], str) or not capstone["title"].strip() or not isinstance(capstone["scope"], str) or not capstone["scope"].strip() or not isinstance(capstone["estimated_hours"], int) or capstone["estimated_hours"] <= 0:
            raise ContentValidationError(f"Capstone {capstone['id']} has invalid core metadata.")
        if not all(isinstance(capstone[key], list) and capstone[key] for key in ("prerequisite_project_ids", "prerequisite_assessment_ids", "skill_ids", "requirements", "evidence_requirements")):
            raise ContentValidationError(f"Capstone {capstone['id']} has invalid lists.")
        if not set(capstone["prerequisite_project_ids"]) <= project_ids or not set(capstone["prerequisite_assessment_ids"]) <= assessment_ids:
            raise ContentValidationError(f"Capstone {capstone['id']} references an unknown prerequisite.")
        evidence = capstone["evidence_requirements"]
        if not all(isinstance(item, dict) and {"name", "extensions", "minimum_bytes", "maximum_bytes"} <= set(item)
                   and isinstance(item["name"], str) and item["name"].strip()
                   and isinstance(item["extensions"], list) and item["extensions"]
                   and all(isinstance(extension, str) and extension.startswith(".") for extension in item["extensions"])
                   and isinstance(item["minimum_bytes"], int) and isinstance(item["maximum_bytes"], int)
                   and 0 <= item["minimum_bytes"] <= item["maximum_bytes"] for item in evidence):
            raise ContentValidationError(f"Capstone {capstone['id']} has invalid evidence requirements.")
    return capstones


def _validate_human_review_rubric(rubric: object, catalog_label: str) -> list[dict]:
    """Validate the bounded, human-only analytical review standard.

    This is deliberately authored content, not an automated score.  Every
    criterion has four anchored levels (0--3); the boundary criterion is called
    out so reviewers cannot overlook safety, scope, or recommendation limits.
    """
    expected_ids = (
        "reproducibility",
        "metric-correctness",
        "evidence-and-interpretation",
        "recommendation-boundaries",
        "communication",
    )
    if not isinstance(rubric, list) or len(rubric) != len(expected_ids):
        raise ContentValidationError(f"{catalog_label} must define the five-criterion human review rubric.")
    identifiers = [item.get("id") for item in rubric if isinstance(item, dict)]
    if tuple(identifiers) != expected_ids:
        raise ContentValidationError(f"{catalog_label} human review criteria must use the required ordered ids.")
    for item in rubric:
        anchors = item.get("anchors")
        if (
            not isinstance(item.get("label"), str) or not item["label"].strip()
            or not isinstance(item.get("reviewer_guidance"), str) or not item["reviewer_guidance"].strip()
            or not isinstance(item.get("critical_boundary"), bool)
            or not isinstance(anchors, dict)
            or set(anchors) != {"0", "1", "2", "3"}
            or not all(isinstance(anchors[score], str) and anchors[score].strip() for score in anchors)
        ):
            raise ContentValidationError(f"{catalog_label} has an invalid human review criterion.")
    if not next(item for item in rubric if item["id"] == "recommendation-boundaries")["critical_boundary"]:
        raise ContentValidationError(f"{catalog_label} must mark recommendation boundaries as critical.")
    return rubric


def seed_capstones(connection: sqlite3.Connection, content_dir: Path) -> None:
    for capstone in validate_capstones(content_dir):
        metadata = {key: value for key, value in capstone.items() if key not in {"id", "title", "scope", "estimated_hours"}}
        connection.execute("""INSERT INTO capstones(id, title, scope, estimated_hours, metadata_json)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, scope=excluded.scope,
            estimated_hours=excluded.estimated_hours, metadata_json=excluded.metadata_json""",
            (capstone["id"], capstone["title"], capstone["scope"], capstone["estimated_hours"], json.dumps(metadata)))
    connection.commit()
