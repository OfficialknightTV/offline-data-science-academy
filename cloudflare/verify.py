"""Read-only cloud verification using this PC's ignored device credential."""
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.cloud_snapshot import capture, curriculum_digest, inspect
from backend.config import CONTENT_DIR, DATABASE_PATH, LEARNER_WORKSPACE

config = json.loads((ROOT / ".academy-sync/device.json").read_text(encoding="utf-8"))


def request(path, payload=None, authenticated=True):
    headers = {"User-Agent": "OfflineDataScienceAcademy/1.0", "Content-Type": "application/json"}
    if authenticated:
        headers["Authorization"] = "Bearer " + config["token"]
    for attempt in range(3):
        try:
            body = json.dumps(payload).encode() if payload is not None else None
            with urlopen(Request(config["url"] + path, data=body, headers=headers), timeout=15) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            value = error.read().decode()
            try: value = json.loads(value)
            except ValueError: value = {"error": value[:300]}
            return error.code, value
        except (URLError, OSError):
            if attempt == 2: raise
            time.sleep(1)


if __name__ == "__main__":
    code, health = request("/api/sync/health")
    assert code == 200, (code, health)
    assert health["python_ok"] and health["python_output"] == "22", health
    assert health["sql_ok"], health
    videos = json.loads((CONTENT_DIR/"videos/catalog.json").read_text(encoding="utf-8"))
    assert health["video_support"]["lessons"] == len(videos["lessons"]) and health["video_support"]["sources"] == len(videos["resources"]), health["video_support"]
    assert health["content_hash"] == curriculum_digest(CONTENT_DIR), "Curriculum versions differ."
    code, remote = request("/api/sync/snapshot")
    assert code == 200, (code, remote)
    local = capture(DATABASE_PATH, LEARNER_WORKSPACE, curriculum_digest(CONTENT_DIR))
    assert remote["snapshot"] is not None, "The first learner sync has not completed."
    assert remote["snapshot"]["digest"] == local["digest"], "Local and cloud progress differ."
    recovered, _ = inspect(remote["snapshot"], local["content_hash"])
    recovered.close()
    # Revision is rejected before reading a snapshot. Keep this probe small so
    # a slow connection does not upload a complete learner database needlessly.
    code, _ = request("/api/sync/snapshot", {"expected_revision": -1})
    assert code == 409, "A stale upload was not rejected."
    code, _ = request("/api/sync/snapshot", authenticated=False)
    assert code == 401, "An unauthenticated snapshot request was not rejected."
    print(json.dumps({"url": config["url"], "cloud_python": "passed", "cloud_sql": "passed",
        "curriculum": "matches", "progress": "matches", "completed_lessons": health["dashboard"]["completed_lessons"],
        "cloud_revision": remote["revision"], "video_support": health["video_support"],
        "stale_upload": "rejected", "unauthenticated_sync": "rejected"}, indent=2))
