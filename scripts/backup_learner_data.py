"""Create a portable backup of the learner's local Academy progress."""
import argparse
import hashlib
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import DATABASE_PATH, LEARNER_WORKSPACE


def create_backup(source: Path, destination: Path, workspace: Path | None = None) -> Path:
    if not source.is_file():
        raise FileNotFoundError(f"No learner database found at {source}. Start the Academy once before backing up.")
    destination.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    # A learner may take two backups in quick succession (for example before
    # and after an update).  Keep both snapshots instead of silently replacing
    # the first one when the clock has only one-second resolution.
    archive = destination / f"academy-backup-{timestamp}.zip"
    suffix = 1
    while archive.exists():
        archive = destination / f"academy-backup-{timestamp}-{suffix}.zip"
        suffix += 1
    workspace_files = []
    if workspace and workspace.is_dir():
        for folder in ("notebooks", "projects", "capstones"):
            root = workspace / folder
            if root.is_dir():
                workspace_files.extend(item for item in root.rglob("*") if item.is_file() and not item.is_symlink())
    manifest = {"format": "offline-data-science-academy-backup", "version": 5,
                "created_at": datetime.now(UTC).isoformat(), "database": "academy.db",
                "workspace_files": [{"path": str(item.relative_to(workspace)).replace("\\", "/"), "bytes": item.stat().st_size,
                                     "sha256": hashlib.sha256(item.read_bytes()).hexdigest()} for item in workspace_files] if workspace else []}
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(source, "academy.db")
        for item in workspace_files:
            bundle.write(item, f"workspace/{item.relative_to(workspace).as_posix()}")
        bundle.writestr("manifest.json", json.dumps(manifest, indent=2))
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Back up Offline Data Science Academy learner progress.")
    parser.add_argument("--output", type=Path, default=Path.cwd() / "academy-backups", help="Folder for the backup ZIP")
    parser.add_argument("--database", type=Path, default=DATABASE_PATH, help="Learner database to back up")
    parser.add_argument("--workspace", type=Path, default=LEARNER_WORKSPACE, help="Learner workspace to include")
    args = parser.parse_args()
    print(f"Backup created: {create_backup(args.database, args.output, args.workspace)}")
