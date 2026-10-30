"""Restore a learner database from an Academy backup ZIP."""
import argparse
import hashlib
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import DATABASE_PATH, LEARNER_WORKSPACE


MAX_BACKUP_MEMBER_BYTES = 100 * 1024 * 1024


def _validate_backup_database(database_path: Path) -> None:
    try:
        connection = sqlite3.connect(f"file:{database_path.as_posix()}?mode=ro", uri=True)
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            version = connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0]
        finally:
            connection.close()
    except sqlite3.DatabaseError as error:
        raise ValueError(f"Backup database is not a valid Academy SQLite database: {error}") from error
    if integrity != "ok":
        raise ValueError(f"Backup database integrity check failed: {integrity}")
    if not isinstance(version, int) or version < 1:
        raise ValueError("Backup database does not contain a valid Academy schema history.")


def _save_workspace_safety_archive(workspace: Path, stamp: str) -> Path | None:
    files = [item for folder in ("notebooks", "projects", "capstones") for item in (workspace / folder).rglob("*")
             if item.is_file() and not item.is_symlink()] if workspace.is_dir() else []
    if not files:
        return None
    archive = workspace.parent / f"academy.pre-restore-workspace-{stamp}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for item in files:
            bundle.write(item, item.relative_to(workspace).as_posix())
    return archive


def _restore_workspace_exactly(bundle: zipfile.ZipFile, members: set[str], workspace: Path, version: int) -> None:
    """Replace only Academy-managed workspace folders with their backup snapshot."""
    workspace.mkdir(parents=True, exist_ok=True)
    folders = ("notebooks", "projects", "capstones") if version >= 5 else ("notebooks", "projects")
    for folder in folders:
        destination = workspace / folder
        if destination.exists():
            shutil.rmtree(destination)
    for member in members:
        relative = Path(member).relative_to("workspace")
        destination = (workspace / relative).resolve()
        if workspace.resolve() not in destination.parents:
            raise ValueError("Backup contains an unsafe workspace path.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(bundle.read(member))


def restore_backup(archive: Path, target: Path, workspace: Path | None = None) -> Path | None:
    if not archive.is_file():
        raise FileNotFoundError(f"Backup file not found: {archive}")
    with zipfile.ZipFile(archive) as bundle:
        members = set(bundle.namelist())
        if len(members) != len(bundle.namelist()):
            raise ValueError("Backup contains duplicate archive paths.")
        permitted = {"academy.db", "manifest.json"}
        workspace_members = {name for name in members if name.startswith("workspace/") and len(Path(name).parts) >= 3 and ".." not in Path(name).parts and Path(name).parts[1] in {"notebooks", "projects"}}
        workspace_members |= {name for name in members if name.startswith("workspace/capstones/") and ".." not in Path(name).parts}
        if members - permitted - workspace_members or not permitted.issubset(members):
            raise ValueError("This is not a valid Academy backup (unexpected or required files are missing).")
        if any(item.file_size > MAX_BACKUP_MEMBER_BYTES for item in bundle.infolist()):
            raise ValueError("Backup contains a file that is too large to restore safely.")
        manifest = json.loads(bundle.read("manifest.json"))
        if manifest.get("format") != "offline-data-science-academy-backup" or manifest.get("version") not in {1, 2, 3, 4, 5}:
            raise ValueError("This archive is not an Offline Data Science Academy backup.")
        if manifest["version"] < 5 and any(name.startswith("workspace/capstones/") for name in workspace_members):
            raise ValueError("Legacy backups cannot contain capstone workspace files.")
        expected_workspace = {item["path"]: item for item in manifest.get("workspace_files", [])} if manifest.get("version") in {4, 5} and isinstance(manifest.get("workspace_files"), list) and all(isinstance(item, dict) and {"path", "bytes", "sha256"} <= set(item) for item in manifest["workspace_files"]) else None
        if manifest.get("version") in {4, 5} and (expected_workspace is None or set(expected_workspace) != {name.removeprefix("workspace/") for name in workspace_members}):
            raise ValueError("Backup workspace manifest does not match its archived files.")
        if expected_workspace:
            for member in workspace_members:
                relative = Path(member).relative_to("workspace").as_posix()
                content = bundle.read(member); expected = expected_workspace[relative]
                if len(content) != expected["bytes"] or hashlib.sha256(content).hexdigest() != expected["sha256"]:
                    raise ValueError("Backup workspace file integrity check failed.")
        with tempfile.TemporaryDirectory(prefix="academy-restore-") as temp:
            extracted = Path(temp) / "academy.db"
            extracted.write_bytes(bundle.read("academy.db"))
            if extracted.stat().st_size == 0:
                raise ValueError("The backup database is empty.")
            _validate_backup_database(extracted)
            target.parent.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
            safety_copy = None
            if target.exists():
                safety_copy = target.with_name(f"academy.pre-restore-{stamp}.db")
                shutil.copy2(target, safety_copy)
            if workspace and manifest.get("version") in {2, 3, 4, 5}:
                _save_workspace_safety_archive(workspace, stamp)
            staged = target.with_name(f".{target.name}.restore-staging")
            shutil.copy2(extracted, staged)
            os.replace(staged, target)
            if workspace and manifest.get("version") in {2, 3, 4, 5}:
                _restore_workspace_exactly(bundle, workspace_members, workspace, manifest["version"])
    return safety_copy


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Restore Offline Data Science Academy learner progress.")
    parser.add_argument("backup", type=Path, help="Path to an academy-backup-*.zip file")
    parser.add_argument("--database", type=Path, default=DATABASE_PATH, help="Database to restore")
    parser.add_argument("--workspace", type=Path, default=LEARNER_WORKSPACE, help="Learner workspace to restore")
    args = parser.parse_args()
    previous = restore_backup(args.backup, args.database, args.workspace)
    print(f"Restored learner data to: {args.database}")
    if previous: print(f"Safety copy of the replaced database: {previous}")
