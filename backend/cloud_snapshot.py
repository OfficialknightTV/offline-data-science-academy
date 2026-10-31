"""Portable learner snapshots shared by the desktop and Cloudflare runtimes."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import sqlite3
import zlib

MAX_SNAPSHOT_BYTES = 5_000_000
MAX_DATABASE_BYTES = 32_000_000
MAX_WORKSPACE_BYTES = 8_000_000
CONTENT_TABLES = {"schema_migrations", "curriculum_levels", "modules", "units", "lessons",
                  "exercises", "assessments", "projects", "capstones"}


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def curriculum_digest(content: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted((item for item in content.rglob("*") if item.is_file() and "__pycache__" not in item.parts and item.suffix != ".pyc"),
                       key=lambda item: item.relative_to(content).as_posix()):
        digest.update(path.relative_to(content).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def learner_rows(connection) -> dict:
    tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return {name: sorted([list(row) for row in connection.execute(f'SELECT * FROM "{name}"')], key=canonical)
            for name in tables if name not in CONTENT_TABLES and not name.startswith(("sqlite_", "content_search"))}


def workspace_files(workspace: Path) -> dict:
    result = {}
    size = 0
    if workspace.exists():
        for path in sorted(workspace.rglob("*")):
            if not path.is_file():
                continue
            if path.is_symlink() or workspace.resolve() not in path.resolve().parents:
                raise ValueError("A workspace file escapes the learner workspace.")
            relative = path.relative_to(workspace).as_posix()
            if relative.split("/")[0] not in {"notebooks", "projects", "capstones"}:
                continue
            body = path.read_bytes()
            size += len(body)
            if size > MAX_WORKSPACE_BYTES:
                raise ValueError("The synced learner workspace exceeds 8 MB. Keep large datasets outside it.")
            result[relative] = base64.b64encode(body).decode("ascii")
    return result


def capture(database: Path, workspace: Path, content_hash: str) -> dict:
    connection = sqlite3.connect(database)
    try:
        # A read transaction keeps the rows and SQLite image at the same point.
        connection.execute("BEGIN")
        rows = learner_rows(connection)
        image = connection.serialize()
    finally:
        connection.close()
    files = workspace_files(workspace)
    state = {"format": 1, "content_hash": content_hash,
             "digest": hashlib.sha256(canonical({"rows": rows, "files": files})).hexdigest(),
             "database": base64.b64encode(zlib.compress(image)).decode("ascii"), "files": files}
    if len(canonical(state)) > MAX_SNAPSHOT_BYTES:
        raise ValueError("The learner snapshot exceeds the 5 MB sync limit.")
    return state


def inspect(state: dict, content_hash: str):
    if not isinstance(state, dict) or state.get("format") != 1 or state.get("content_hash") != content_hash:
        raise ValueError("Both Academy copies must use the same curriculum version before syncing.")
    if len(canonical(state)) > MAX_SNAPSHOT_BYTES:
        raise ValueError("The learner snapshot is too large.")
    compressed = base64.b64decode(state["database"], validate=True)
    inflater = zlib.decompressobj()
    image = inflater.decompress(compressed, MAX_DATABASE_BYTES + 1)
    if len(image) > MAX_DATABASE_BYTES or not inflater.eof or inflater.unused_data or not image.startswith(b"SQLite format 3\0"):
        raise ValueError("The synced learner database is invalid or too large.")
    files = {}
    size = 0
    for name, encoded in state["files"].items():
        path = PurePosixPath(name)
        if (not name or "\\" in name or ":" in name or path.is_absolute() or ".." in path.parts
                or path.as_posix() != name or path.parts[0] not in {"notebooks", "projects", "capstones"}):
            raise ValueError("An incoming workspace path is unsafe.")
        body = base64.b64decode(encoded, validate=True)
        size += len(body)
        if size > MAX_WORKSPACE_BYTES:
            raise ValueError("The incoming workspace is too large.")
        files[name] = body
    incoming = sqlite3.connect(":memory:")
    try:
        incoming.deserialize(image)
        if incoming.execute("PRAGMA quick_check").fetchone()[0] != "ok" or incoming.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("The incoming database failed its integrity checks.")
        digest = hashlib.sha256(canonical({"rows": learner_rows(incoming), "files": state["files"]})).hexdigest()
        if digest != state.get("digest"):
            raise ValueError("The incoming progress digest does not match its contents.")
        return incoming, files
    except Exception:
        incoming.close()
        raise


def restore(state: dict, database: Path, workspace: Path, content_hash: str, *, trusted_bootstrap=False) -> None:
    incoming, files = inspect(state, content_hash)
    try:
        # Trusted internal recovery uses already saved or captured state.
        # Network sync always checks schemas and preserves immutable records.
        if database.exists() and not trusted_bootstrap:
            existing = sqlite3.connect(database)
            try:
                old_schema = existing.execute("SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name").fetchall()
                new_schema = incoming.execute("SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name").fetchall()
                if old_schema != new_schema:
                    raise ValueError("The two learner database schemas differ. Update both Academy copies first.")
                old_reviews = existing.execute("SELECT * FROM human_submission_reviews").fetchall()
                incoming_reviews = {row[0]: row for row in incoming.execute("SELECT * FROM human_submission_reviews")}
                if any(incoming_reviews.get(row[0]) != row for row in old_reviews):
                    raise ValueError("Sync cannot remove or alter an existing append-only human review.")
                old_certificates = existing.execute("SELECT * FROM certificates").fetchall()
                incoming_certificates = {row[0]: row for row in incoming.execute("SELECT * FROM certificates")}
                if any(incoming_certificates.get(row[0]) != row for row in old_certificates):
                    raise ValueError("Sync cannot remove or alter an issued certificate record.")
            finally:
                existing.close()
        # Validate every destination before changing any data.
        root = workspace.resolve()
        for name in files:
            target = (workspace / name).resolve()
            if root not in target.parents:
                raise ValueError("An incoming workspace file escapes the workspace.")
        database.parent.mkdir(parents=True, exist_ok=True)
        destination = sqlite3.connect(database)
        try:
            incoming.backup(destination)
        finally:
            destination.close()
        current = workspace_files(workspace)
        for name in current:
            if name not in files:
                (workspace / name).unlink()
        for name, body in files.items():
            target = workspace / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
    finally:
        incoming.close()


def hydrate_saved(state, database, workspace, content_hash, initialise):
    """Load a trusted durable snapshot before reseeding a newer curriculum.

    The caller retains the original durable payload until this fully succeeds.
    Device uploads must continue to use restore() with the current content hash.
    """
    restore(state, database, workspace, state["content_hash"], trusted_bootstrap=True)
    connection = initialise(database)
    connection.close()
    return capture(database, workspace, content_hash)
