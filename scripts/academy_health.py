"""Check that the offline Academy can load its local content and start its API."""
import json
from pathlib import Path
import sys
import tempfile
import threading
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import create_server
from backend.config import CONTENT_DIR
from backend.database import connect
from backend import jupyter
from backend.content_loader import ContentValidationError, validate_assessments, validate_content, validate_datasets, validate_exercises, validate_projects
from scripts.content_qa import check as content_qa_check
from scripts.accessibility_check import check as accessibility_check


def _post_json(url: str, payload: dict) -> dict:
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urlopen(request, timeout=3).read())


def check() -> list[str]:
    issues: list[str] = []
    issues.extend(accessibility_check())
    required = [PROJECT_ROOT / "frontend" / "index.html", PROJECT_ROOT / "frontend" / "app.js", CONTENT_DIR / "curriculum" / "curriculum.json",
                CONTENT_DIR / "exercises" / "starter_exercises.json", CONTENT_DIR / "notebooks" / "starter_sales_analysis.ipynb"]
    for path in required:
        if not path.is_file(): issues.append(f"Missing required file: {path.relative_to(PROJECT_ROOT)}")
    if issues: return issues
    try:
        validate_content(CONTENT_DIR)
        validate_exercises(CONTENT_DIR)
        validate_assessments(CONTENT_DIR)
        validate_datasets(CONTENT_DIR)
        validate_projects(CONTENT_DIR)
        notebook_validation = jupyter.validate_template_execution()
        if notebook_validation["rows_loaded"] < 1 or notebook_validation["code_cells"] < 2:
            issues.append("Notebook execution validation found no usable local analysis output.")
    except (OSError, json.JSONDecodeError, ContentValidationError) as error:
        issues.append(f"Content validation failed: {error}")
        return issues
    qa_issues, _ = content_qa_check(CONTENT_DIR)
    if qa_issues:
        return [f"Content QA failed: {issue}" for issue in qa_issues]
    with tempfile.TemporaryDirectory(prefix="academy-health-") as temp:
        database_path = Path(temp) / "academy.db"
        server = create_server(0, database_path)
        # The full lesson/practice progression is validated in its own
        # lifecycle tests.  This temporary setup moves the HTTP smoke journey
        # to its assessment boundary without altering real learner data.
        connection = connect(database_path)
        try:
            connection.execute("INSERT OR REPLACE INTO lesson_progress(lesson_id, completed_at, last_opened_at) SELECT id, 'health', 'health' FROM lessons")
            connection.commit()
        finally:
            connection.close()
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            base_url = f"http://127.0.0.1:{server.server_port}/api"
            data = json.loads(urlopen(f"{base_url}/dashboard", timeout=3).read())
            if data.get("total_lessons", 0) < 1: issues.append("Startup check found no lessons.")
            lessons = json.loads(urlopen(f"{base_url}/lessons", timeout=3).read())
            exercises = json.loads(urlopen(f"{base_url}/exercises", timeout=3).read())
            assessments = json.loads(urlopen(f"{base_url}/assessments", timeout=3).read())
            datasets = json.loads(urlopen(f"{base_url}/datasets", timeout=3).read())
            projects = json.loads(urlopen(f"{base_url}/projects", timeout=3).read())
            capstones = json.loads(urlopen(f"{base_url}/capstones", timeout=3).read())
            career = json.loads(urlopen(f"{base_url}/career", timeout=3).read())
            index = urlopen(f"http://127.0.0.1:{server.server_port}/", timeout=3).read().decode("utf-8")
            static = urlopen(f"http://127.0.0.1:{server.server_port}/app.js", timeout=3).read().decode("utf-8")
            styles = urlopen(f"http://127.0.0.1:{server.server_port}/styles.css", timeout=3).read().decode("utf-8")
            if 'id="app"' not in index or 'app.js' not in index or 'styles.css' not in index:
                issues.append("Startup shell is missing its app mount or static assets.")
            if not all(isinstance(items, list) and items for items in (lessons, exercises, assessments, datasets, projects, capstones)):
                issues.append("Startup check found an empty or invalid learner content API response.")
            if not isinstance(career, dict) or not career.get("assets") or not career.get("practice"):
                issues.append("Startup check found invalid local career content.")
            if "async function capstone(id)" not in static:
                issues.append("Frontend is missing the local capstone learner route.")
            if "<aside" not in index or "nav aria-label=" not in index or "nav a:focus-visible" not in styles:
                issues.append("Frontend is missing the supported accessible desktop sidebar navigation.")
            if "reviews/due" not in static or "masteryProgressWithReviews" not in static:
                issues.append("Frontend is missing the persisted spaced-review progress view.")
            if "showRuntimeError" not in static:
                issues.append("Frontend is missing its offline runtime error state.")
            if "Review rubric" not in static or "human review" not in static:
                issues.append("Frontend is missing project rubric review guidance.")
            if "Skills practised:" not in static or "Evaluation criteria:" not in static:
                issues.append("Frontend is missing career-practice self-review guidance.")
            if "note-tag-filter" not in static or "note-type-filter" not in static:
                issues.append("Frontend is missing local note filter controls.")
            # A minimal, real learner journey against the HTTP surface.  This
            # runs only in the temporary database above and therefore cannot
            # change the learner's actual progress.
            started = _post_json(f"{base_url}/assessments/foundations-tool-checkpoint/start", {})
            if not started.get("attempt_id") or started.get("assessment", {}).get("duration_minutes") != 45:
                issues.append("Learner journey could not open the timed foundations assessment.")
            else:
                answers = {"terminal-command": "a", "python-script": "python", "git-offline": "true",
                           "python-independent-total": "def solve(values):\n    return sum(values)",
                           "sql-independent-filter": "SELECT name FROM products WHERE category = 'Stationery' ORDER BY name"}
                submitted = _post_json(f"{base_url}/assessments/foundations-tool-checkpoint/submit", {"attempt_id": started["attempt_id"], "answers": answers})
                if not submitted.get("passed"):
                    issues.append("Learner journey could not pass the supplied local assessment workflow.")
            post_assessment_projects = json.loads(urlopen(f"{base_url}/projects", timeout=3).read())
            project_by_id = {item["id"]: item for item in post_assessment_projects}
            if project_by_id.get("beginner-sales-analysis", {}).get("locked"):
                issues.append("Learner journey found the beginner project incorrectly locked.")
            if not project_by_id.get("intermediate-sql-sales-brief", {}).get("locked"):
                issues.append("Learner journey found an intermediate project unlocked before its project prerequisite.")
            post_assessment_capstones = json.loads(urlopen(f"{base_url}/capstones", timeout=3).read())
            if not all(item.get("locked") for item in post_assessment_capstones):
                issues.append("Learner journey found a capstone unlocked before its project evidence prerequisite.")
        except OSError as error:
            issues.append(f"Local startup/API check failed: {error}")
        finally:
            server.shutdown(); server.server_close(); thread.join()
    return issues


if __name__ == "__main__":
    failures = check()
    if failures:
        print("ACADEMY HEALTH: NEEDS ATTENTION")
        print("\n".join(f"- {item}" for item in failures))
        sys.exit(1)
    print("ACADEMY HEALTH: OK - local content and startup check passed.")
