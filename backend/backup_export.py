"""Portable, consistent backup exports compatible with the existing restore CLI."""
from datetime import UTC, datetime
import hashlib
import io
import json
import sqlite3
import zipfile

from backend.cloud_snapshot import workspace_files
import base64


def export_backup(database, workspace):
    connection = sqlite3.connect(database)
    try:
        connection.execute("BEGIN")
        image = connection.serialize()
    finally:
        connection.close()
    files = {name: base64.b64decode(body) for name, body in workspace_files(workspace).items()}
    manifest = {"format": "offline-data-science-academy-backup", "version": 5,
                "created_at": datetime.now(UTC).isoformat(), "database": "academy.db",
                "workspace_files": [{"path": name, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
                                    for name, body in files.items()]}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("academy.db", image)
        for name, body in files.items():
            archive.writestr("workspace/" + name, body)
        archive.writestr("manifest.json", json.dumps(manifest, indent=2))
    return stream.getvalue()
