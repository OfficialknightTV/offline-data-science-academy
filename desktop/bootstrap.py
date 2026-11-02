"""Start the installed Academy using bundled resources and private learner data."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import threading


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--ready-file", type=Path)
    parser.add_argument("--restore", type=Path)
    args = parser.parse_args()
    app = Path(__file__).resolve().parents[1]
    data = args.data_dir.resolve()
    if data == app or app in data.parents:
        raise ValueError("Learner data must be outside the installed application files.")
    data.mkdir(parents=True, exist_ok=True)
    os.environ["ACADEMY_APP_ROOT"] = str(app)
    os.environ["ACADEMY_DATA_ROOT"] = str(data)
    os.environ["ACADEMY_PROJECT_ROOT"] = str(app)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(app))
    from backend.config import DATABASE_PATH, LEARNER_WORKSPACE
    if args.restore:
        from scripts.restore_learner_data import restore_backup
        restore_backup(args.restore.resolve(), DATABASE_PATH, LEARNER_WORKSPACE)
        print("Progress restored. Any previous installed progress was backed up.", flush=True)
        return 0
    if not args.ready_file:
        parser.error("--ready-file is required when starting the app")
    from backend.app import create_server
    server = create_server(port=0)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    ready = args.ready_file.resolve()
    if ready.parent != data:
        raise ValueError("The session file must be inside the selected learner folder.")
    session = {"pid": os.getpid(), "url": "http://127.0.0.1:%d" % server.server_port,
               "data_dir": str(data), "app_root": str(app)}
    temp = ready.with_suffix(".tmp")
    temp.write_text(json.dumps(session), encoding="utf-8")
    temp.replace(ready)
    print(json.dumps(session), flush=True)
    try:
        # Closing the launcher closes this pipe, including after a launcher crash.
        for command in sys.stdin:
            if command.strip() == "quit":
                break
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)
        if ready.exists():
            try:
                if json.loads(ready.read_text(encoding="utf-8")).get("pid") == os.getpid():
                    ready.unlink()
            except (OSError, ValueError):
                pass
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        import traceback
        traceback.print_exc()
        raise SystemExit(1)
