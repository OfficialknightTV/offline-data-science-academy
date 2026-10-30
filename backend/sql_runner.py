"""Isolated, read-only SQLite practice execution.

Each query receives a newly-created temporary lab database. The Academy database is
never passed to this module, and the SQL authorizer rejects schema, write, attach,
transaction, pragma, and extension operations.
"""
from pathlib import Path
import re
import sqlite3
import tempfile

from backend.config import CONTENT_DIR

MAX_QUERY_BYTES = 4_000
MAX_RESULT_ROWS = 100
MAX_PROGRESS_STEPS = 100_000
_READ_ONLY_START = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)


def validate(query: str) -> str | None:
    if len(query.encode("utf-8")) > MAX_QUERY_BYTES:
        return "Query is too long for this practice lab."
    stripped = query.strip().rstrip(";").strip()
    if not stripped:
        return "Write a SQL query before running it."
    if ";" in stripped:
        return "Run one SQL statement at a time in this practice lab."
    if not _READ_ONLY_START.match(stripped):
        return "This lab permits only read-only SELECT or WITH queries."
    return None


def _authorizer(action: int, param1: str | None, param2: str | None, database: str | None, source: str | None) -> int:
    permitted = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
    return sqlite3.SQLITE_OK if action in permitted else sqlite3.SQLITE_DENY


def run(query: str, template_sql: Path | None = None) -> tuple[bool, dict]:
    issue = validate(query)
    if issue:
        return False, {"message": issue, "columns": [], "rows": []}
    template_sql = template_sql or CONTENT_DIR / "sql" / "retail_lab.sql"
    with tempfile.TemporaryDirectory(prefix="academy-sql-") as directory:
        lab_path = Path(directory) / "lab.db"
        connection = sqlite3.connect(lab_path)
        try:
            connection.executescript(template_sql.read_text(encoding="utf-8"))
            # Some Python runtimes compile SQLite without extension loading.
            # Those omit this method and cannot load extensions in the first place.
            if hasattr(connection, "enable_load_extension"):
                connection.enable_load_extension(False)
            connection.set_authorizer(_authorizer)
            steps = 0
            def progress() -> int:
                nonlocal steps
                steps += 1
                return 1 if steps > MAX_PROGRESS_STEPS else 0
            connection.set_progress_handler(progress, 1_000)
            cursor = connection.execute(query)
            rows = cursor.fetchmany(MAX_RESULT_ROWS + 1)
            if len(rows) > MAX_RESULT_ROWS:
                return False, {"message": "Query returned more than 100 rows. Add a filter or LIMIT.", "columns": [], "rows": []}
            return True, {"message": "Query ran successfully.", "columns": [item[0] for item in cursor.description], "rows": [list(row) for row in rows]}
        except sqlite3.DatabaseError as error:
            message = "Query stopped because it was too expensive." if "interrupted" in str(error).lower() else f"SQLite says: {error}"
            return False, {"message": message, "columns": [], "rows": []}
        finally:
            connection.close()
