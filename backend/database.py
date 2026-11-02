"""SQLite setup and schema migrations."""
import sqlite3
from pathlib import Path

SCHEMA_VERSION = 18


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def migrate(connection: sqlite3.Connection) -> None:
    connection.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY)")
    applied = {row["version"] for row in connection.execute("SELECT version FROM schema_migrations")}
    if 1 not in applied:
        connection.executescript("""
            CREATE TABLE curriculum_levels (
                id TEXT PRIMARY KEY, number INTEGER NOT NULL, title TEXT NOT NULL,
                description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'planned'
            );
            CREATE TABLE lessons (
                id TEXT PRIMARY KEY, level_id TEXT NOT NULL REFERENCES curriculum_levels(id),
                title TEXT NOT NULL, summary TEXT NOT NULL, estimated_minutes INTEGER NOT NULL,
                objectives_json TEXT NOT NULL, prerequisites_json TEXT NOT NULL, body_path TEXT NOT NULL,
                sequence INTEGER NOT NULL
            );
            CREATE TABLE lesson_progress (
                lesson_id TEXT PRIMARY KEY REFERENCES lessons(id), completed_at TEXT,
                time_spent_seconds INTEGER NOT NULL DEFAULT 0, last_opened_at TEXT
            );
            CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (1)")
    if 2 not in applied:
        connection.executescript("""
            CREATE TABLE tool_proficiencies (
                tool_id TEXT NOT NULL,
                skill_id TEXT NOT NULL,
                score INTEGER NOT NULL DEFAULT 0 CHECK(score BETWEEN 0 AND 100),
                evidence_count INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT,
                PRIMARY KEY (tool_id, skill_id)
            );
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (2)")
    if 3 not in applied:
        connection.executescript("""
            CREATE TABLE exercises (
                id TEXT PRIMARY KEY, lesson_id TEXT REFERENCES lessons(id), title TEXT NOT NULL,
                type TEXT NOT NULL, guidance_level TEXT NOT NULL, difficulty TEXT NOT NULL,
                prompt TEXT NOT NULL, metadata_json TEXT NOT NULL, hints_json TEXT NOT NULL,
                solution TEXT NOT NULL, explanation TEXT NOT NULL, skill_id TEXT NOT NULL,
                tool_id TEXT, mastery_weight INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE exercise_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, exercise_id TEXT NOT NULL REFERENCES exercises(id),
                submitted_answer TEXT NOT NULL, correct INTEGER NOT NULL, score INTEGER NOT NULL,
                feedback TEXT NOT NULL, attempted_at TEXT NOT NULL, runtime_output TEXT
            );
            CREATE TABLE skill_mastery (
                skill_id TEXT PRIMARY KEY, score INTEGER NOT NULL DEFAULT 0 CHECK(score BETWEEN 0 AND 100),
                evidence_count INTEGER NOT NULL DEFAULT 0, updated_at TEXT
            );
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (3)")
    if 4 not in applied:
        connection.executescript("""
            CREATE TABLE modules (
                id TEXT PRIMARY KEY, level_id TEXT NOT NULL REFERENCES curriculum_levels(id),
                title TEXT NOT NULL, description TEXT NOT NULL, sequence INTEGER NOT NULL
            );
            CREATE TABLE units (
                id TEXT PRIMARY KEY, module_id TEXT NOT NULL REFERENCES modules(id),
                title TEXT NOT NULL, description TEXT NOT NULL, sequence INTEGER NOT NULL
            );
            ALTER TABLE lessons ADD COLUMN unit_id TEXT REFERENCES units(id);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (4)")
    if 5 not in applied:
        connection.executescript("""
            CREATE TABLE assessments (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, scope TEXT NOT NULL,
                passing_score INTEGER NOT NULL, questions_json TEXT NOT NULL,
                instructions TEXT NOT NULL
            );
            CREATE TABLE assessment_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, assessment_id TEXT NOT NULL REFERENCES assessments(id),
                answers_json TEXT NOT NULL, score INTEGER NOT NULL, passed INTEGER NOT NULL,
                submitted_at TEXT NOT NULL
            );
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (5)")
    if 6 not in applied:
        connection.executescript("""
            CREATE TABLE projects (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, level_id TEXT NOT NULL REFERENCES curriculum_levels(id),
                guidance_level TEXT NOT NULL, estimated_hours INTEGER NOT NULL, metadata_json TEXT NOT NULL
            );
            CREATE TABLE project_progress (
                project_id TEXT PRIMARY KEY REFERENCES projects(id), status TEXT NOT NULL DEFAULT 'not_started',
                checklist_json TEXT NOT NULL DEFAULT '{}', submission_notes TEXT NOT NULL DEFAULT '',
                started_at TEXT, completed_at TEXT, updated_at TEXT
            );
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (6)")
    if 7 not in applied:
        connection.executescript("""
            CREATE TABLE notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL,
                target_type TEXT NOT NULL, target_id TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE note_tags (
                note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                tag TEXT NOT NULL, PRIMARY KEY(note_id, tag)
            );
            CREATE VIRTUAL TABLE content_search USING fts5(kind UNINDEXED, reference_id UNINDEXED, title, body);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (7)")
    if 8 not in applied:
        connection.executescript("""
            CREATE TABLE mastery_evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT, skill_id TEXT NOT NULL,
                source_type TEXT NOT NULL, source_id TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100),
                weight REAL NOT NULL CHECK(weight > 0), independent INTEGER NOT NULL DEFAULT 0,
                recorded_at TEXT NOT NULL, metadata_json TEXT NOT NULL DEFAULT '{}'
            );
            CREATE INDEX idx_mastery_evidence_skill ON mastery_evidence(skill_id, recorded_at);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (8)")
    if 9 not in applied:
        connection.executescript("""
            CREATE TABLE review_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, skill_id TEXT NOT NULL,
                source_type TEXT NOT NULL, source_id TEXT NOT NULL, due_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'due' CHECK(status IN ('due','completed')),
                completed_at TEXT, UNIQUE(source_type, source_id, skill_id)
            );
            CREATE INDEX idx_review_items_due ON review_items(status, due_at);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (9)")
    if 10 not in applied:
        connection.executescript("""
            CREATE TABLE project_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id),
                artifact_manifest_json TEXT NOT NULL, reflection TEXT NOT NULL, rubric_json TEXT NOT NULL,
                score INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('submitted','passed','needs_work')),
                submitted_at TEXT NOT NULL
            );
            CREATE INDEX idx_project_submissions_project ON project_submissions(project_id, submitted_at);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (10)")
    if 11 not in applied:
        connection.execute("ALTER TABLE exercises ADD COLUMN active INTEGER NOT NULL DEFAULT 1")
        connection.execute("INSERT INTO schema_migrations(version) VALUES (11)")
    if 12 not in applied:
        connection.execute("ALTER TABLE assessments ADD COLUMN metadata_json TEXT NOT NULL DEFAULT '{}'")
        connection.execute("INSERT INTO schema_migrations(version) VALUES (12)")
    if 13 not in applied:
        # A submitted-at-only record cannot represent an assessment that has
        # been opened but not yet handed in.  Rebuild it additively so legacy
        # learner attempts remain valid historical evidence.
        connection.executescript("""
            ALTER TABLE assessment_attempts RENAME TO assessment_attempts_legacy;
            CREATE TABLE assessment_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_id TEXT NOT NULL REFERENCES assessments(id),
                answers_json TEXT NOT NULL DEFAULT '{}',
                score INTEGER NOT NULL DEFAULT 0,
                passed INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL,
                submitted_at TEXT,
                status TEXT NOT NULL CHECK(status IN ('in_progress', 'submitted'))
            );
            INSERT INTO assessment_attempts(id, assessment_id, answers_json, score, passed, started_at, submitted_at, status)
                SELECT id, assessment_id, answers_json, score, passed, submitted_at, submitted_at, 'submitted'
                FROM assessment_attempts_legacy;
            DROP TABLE assessment_attempts_legacy;
            CREATE UNIQUE INDEX idx_assessment_one_active_attempt
                ON assessment_attempts(assessment_id) WHERE status = 'in_progress';
            CREATE TABLE assessment_attempt_question_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_attempt_id INTEGER NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                question_id TEXT NOT NULL,
                question_type TEXT NOT NULL,
                skill_id TEXT NOT NULL,
                submitted_answer TEXT NOT NULL,
                correct INTEGER NOT NULL,
                score INTEGER NOT NULL,
                runtime_output TEXT,
                feedback TEXT NOT NULL,
                UNIQUE(assessment_attempt_id, question_id)
            );
            CREATE INDEX idx_assessment_question_results_attempt
                ON assessment_attempt_question_results(assessment_attempt_id);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (13)")
    if 14 not in applied:
        connection.executescript("""
            CREATE TABLE capstones (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, scope TEXT NOT NULL,
                estimated_hours INTEGER NOT NULL, metadata_json TEXT NOT NULL
            );
            CREATE TABLE capstone_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                capstone_id TEXT NOT NULL REFERENCES capstones(id),
                artifact_manifest_json TEXT NOT NULL, reflection TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('submitted', 'needs_work')),
                submitted_at TEXT NOT NULL
            );
            CREATE INDEX idx_capstone_submissions_capstone
                ON capstone_submissions(capstone_id, submitted_at);
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (14)")
    if 15 not in applied:
        # Preserve the exact authored assessment a learner opened.  The full
        # snapshot remains database-only: public API responses still remove
        # answer keys before delivery.
        connection.execute("ALTER TABLE assessment_attempts ADD COLUMN assessment_snapshot_json TEXT NOT NULL DEFAULT '{}'")
        connection.execute("INSERT INTO schema_migrations(version) VALUES (15)")
    if 16 not in applied:
        # Local reviewers may record a decision, but a review is deliberately
        # append-only and never changes the learner submission or its
        # structural-evidence status.  The manifest digest anchors the review
        # to the exact evidence snapshot that was seen.
        connection.executescript("""
            CREATE TABLE human_submission_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_type TEXT NOT NULL CHECK(target_type IN ('project', 'capstone')),
                target_id TEXT NOT NULL,
                submission_id INTEGER NOT NULL,
                artifact_manifest_sha256 TEXT NOT NULL,
                reviewer_name TEXT NOT NULL,
                reviewer_role TEXT NOT NULL DEFAULT '',
                self_attested INTEGER NOT NULL CHECK(self_attested = 1),
                decision TEXT NOT NULL CHECK(decision IN ('meets_rubric', 'needs_revision', 'unable_to_review')),
                rubric_json TEXT NOT NULL,
                notes TEXT NOT NULL,
                reviewed_at TEXT NOT NULL
            );
            CREATE INDEX idx_human_submission_reviews_target
                ON human_submission_reviews(target_type, target_id, submission_id, reviewed_at);
            CREATE TRIGGER human_submission_reviews_no_update
                BEFORE UPDATE ON human_submission_reviews
                BEGIN SELECT RAISE(ABORT, 'Human review records are append-only.'); END;
            CREATE TRIGGER human_submission_reviews_no_delete
                BEFORE DELETE ON human_submission_reviews
                BEGIN SELECT RAISE(ABORT, 'Human review records are append-only.'); END;
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (16)")
    if 17 not in applied:
        connection.executescript("""
            CREATE TABLE certificates (
                id TEXT PRIMARY KEY,
                scope_key TEXT NOT NULL,
                learner_name TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                digest TEXT NOT NULL,
                UNIQUE(scope_key, learner_name, content_hash)
            );
            CREATE TRIGGER certificates_no_update BEFORE UPDATE ON certificates
                BEGIN SELECT RAISE(ABORT, 'Certificate records are immutable.'); END;
            CREATE TRIGGER certificates_no_delete BEFORE DELETE ON certificates
                BEGIN SELECT RAISE(ABORT, 'Certificate records are immutable.'); END;
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (17)")
    if 18 not in applied:
        connection.executescript("""
            CREATE TABLE video_progress (
                lesson_id TEXT NOT NULL REFERENCES lessons(id),
                reference_id TEXT NOT NULL,
                position_seconds INTEGER NOT NULL CHECK(position_seconds BETWEEN 0 AND 86400),
                watched INTEGER NOT NULL CHECK(watched IN (0,1)),
                updated_at TEXT NOT NULL,
                PRIMARY KEY(lesson_id, reference_id)
            );
        """)
        connection.execute("INSERT INTO schema_migrations(version) VALUES (18)")
    connection.commit()
