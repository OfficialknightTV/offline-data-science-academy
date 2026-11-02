"""Automatic desktop sync with optimistic concurrency and retained backups."""
from datetime import UTC, datetime
import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend.cloud_snapshot import canonical, capture, curriculum_digest, restore, MAX_SNAPSHOT_BYTES


class SyncManager:
    def __init__(self, database: Path, workspace: Path, content: Path, directory: Path):
        self.database, self.workspace, self.content = database, workspace, content
        self.directory = directory
        self.config = json.loads((directory / "device.json").read_text(encoding="utf-8"))
        self.content_hash = curriculum_digest(content)
        self.lock = threading.RLock()
        self.sync_lock = threading.Lock()
        self.stop = threading.Event()
        self.metadata_path = directory / "checkpoint.json"
        self.metadata = json.loads(self.metadata_path.read_text()) if self.metadata_path.exists() else {}
        self.state = {"mode": "local", "configured": True, "state": "connecting", "message": "Checking cloud progress.", "url": self.config["url"]}

    def _remote(self, method="GET", payload=None):
        body = canonical(payload) if payload is not None else None
        request = Request(self.config["url"].rstrip("/") + "/api/sync/snapshot", data=body, method=method,
            headers={"Authorization": "Bearer " + self.config["token"], "Content-Type": "application/json",
                     "User-Agent": "OfflineDataScienceAcademy/1.0"})
        try:
            with urlopen(request, timeout=20) as response:
                raw = response.read(MAX_SNAPSHOT_BYTES + 100_000)
            return json.loads(raw)
        except HTTPError as error:
            if error.code == 409:
                raise ValueError("Cloud progress changed during sync. Both copies were kept; retry sync.") from None
            raise ValueError(f"Cloud sync returned HTTP {error.code}.") from None

    def _checkpoint(self, revision, digest):
        self.metadata = {"revision": revision, "digest": digest, "synced_at": datetime.now(UTC).isoformat()}
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = self.metadata_path.with_suffix(".tmp")
        temporary.write_bytes(canonical(self.metadata))
        temporary.replace(self.metadata_path)
        self.state.update(state="synced", message="PC and cloud progress are synced.", last_synced=self.metadata["synced_at"])

    def _keep(self, label, snapshot):
        folder = self.directory / "backups"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        path = folder / f"{stamp}-{label}.json"
        path.write_bytes(canonical(snapshot))
        return path

    def status(self):
        return dict(self.state)

    def sync_once(self, choice=None):
        if (self.directory / 'upgrade-paused').is_file():
            self.state.update(state='upgrade', message='Sync is paused for the curriculum upgrade. Both copies are retained. It will resume after both versions and learner records have been verified.')
            return self.status()
        if not self.sync_lock.acquire(blocking=False):
            return self.status()
        try:
            remote = self._remote()
            with self.lock:
                local = capture(self.database, self.workspace, self.content_hash)
            cloud = remote.get("snapshot")
            if cloud and cloud.get("content_hash") != self.content_hash:
                raise ValueError("The PC and cloud curriculum versions differ. Update both copies before syncing.")
            base = self.metadata.get("digest")
            if cloud and local["digest"] == cloud["digest"]:
                self._checkpoint(remote["revision"], local["digest"])
                return self.status()
            if choice not in {None, "local", "cloud"}:
                raise ValueError("Choose the PC copy or the cloud copy.")
            if cloud is None or choice == "local" or (cloud and cloud["digest"] == base):
                self._keep("before-cloud-upload", cloud) if cloud else None
                result = self._remote("POST", {"expected_revision": remote["revision"], "snapshot": local})
                self._checkpoint(result["revision"], local["digest"])
            elif choice == "cloud" or local["digest"] == base:
                with self.lock:
                    if capture(self.database, self.workspace, self.content_hash)["digest"] != local["digest"]:
                        raise ValueError("PC progress changed during sync. Both copies were kept; retry sync.")
                    self._keep("before-cloud-download", local)
                    restore(cloud, self.database, self.workspace, self.content_hash)
                self._checkpoint(remote["revision"], cloud["digest"])
            else:
                # Save each distinct conflict only once while the background loop runs.
                pair = [local["digest"], cloud["digest"]]
                if self.state.get("conflict_digests") != pair:
                    self._keep("conflict-pc", local)
                    self._keep("conflict-cloud", cloud)
                self.state.update(state="conflict", conflict_digests=pair,
                    message="Both copies changed. Backups of both are saved. Choose which copy to continue with on the Cloud sync page.")
        except Exception as error:
            self.state.update(state="offline", message=f"Progress is safe on this PC. {str(error)[:220]}")
        finally:
            self.sync_lock.release()
        return self.status()

    def start(self):
        def loop():
            while not self.stop.is_set():
                self.sync_once()
                self.stop.wait(15)
        threading.Thread(target=loop, name="academy-cloud-sync", daemon=True).start()
