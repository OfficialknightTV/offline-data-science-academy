"""Exercise the actual installer and bundled runtime using isolated learner files."""
from __future__ import annotations

import argparse
import ctypes
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def wait_until(check, timeout=35):
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        result = check()
        if result:
            return result
        time.sleep(.1)
    raise TimeoutError("Timed out waiting for the packaged app.")


def verify(setup: Path) -> dict:
    # A short dedicated per-user test root avoids protected Documents and
    # MSIX's much longer virtualised LOCALAPPDATA path. Never use real data.
    cache = Path.home() / "MBANI-App-Tests"
    cache.mkdir(parents=True, exist_ok=True)
    area = Path(tempfile.mkdtemp(prefix="verify-", dir=cache)).resolve()
    installed = area / "installed"
    data = area / "learner profile unicode-α"
    data.mkdir()
    for destination in (installed, data):
        assert cache.resolve() in destination.parents
    checks = []
    result = {"date": datetime.now(UTC).isoformat(), "setup": str(setup), "area": str(area),
              "checks": checks, "real_learner_data_used": False, "fresh_machine_test": "not performed"}
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("ACADEMY_") or key in {"PYTHONHOME", "PYTHONPATH"}:
            env.pop(key)
    env["PATH"] = str(Path(os.environ["WINDIR"]) / "System32")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    child = None
    native = None
    log = (area / "runtime.log").open("w", encoding="utf-8")

    def install():
        # NSIS requires /D= to be the final unquoted command-line portion,
        # including when the path contains spaces. list2cmdline quotes that
        # whole argument, which is not equivalent for NSIS' own parser.
        command = subprocess.list2cmdline([str(setup), "/S", "/TESTMODE", "/COREONLY"]) + " /D=" + str(installed)
        subprocess.run(command, env=env, check=True, timeout=60)

    def request(url, route, payload=None, raw=False):
        body = json.dumps(payload).encode() if payload is not None else None
        with opener.open(urllib.request.Request(url + route, data=body,
                         headers={"Content-Type": "application/json"}), timeout=15) as response:
            content = response.read()
            return content if raw else json.loads(content)

    def start():
        nonlocal child
        ready = data / "desktop-session.json"
        assert not ready.exists()
        child = subprocess.Popen([str(installed / "runtime/python.exe"), str(installed / "app/desktop/bootstrap.py"),
                                  "--data-dir", str(data), "--ready-file", str(ready)], env=env,
                                 stdin=subprocess.PIPE, stdout=log, stderr=log, text=True,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        def session():
            if child.poll() is not None:
                raise RuntimeError("Packaged runtime failed. Inspect " + str(area / "runtime.log"))
            try:
                return json.loads(ready.read_text(encoding="utf-8"))
            except (FileNotFoundError, json.JSONDecodeError):
                return None
        return wait_until(session)["url"]

    def stop():
        nonlocal child
        if child:
            child.stdin.write("quit\n"); child.stdin.flush()
            assert child.wait(timeout=15) == 0
            child.stdin.close(); child = None
            assert not (data / "desktop-session.json").exists()

    try:
        install()
        assert (installed / "MBANI Academy.exe").is_file()
        checks.append("Actual silent per-user installation without external Python on PATH")
        readiness=json.loads((installed/'dependency-report.json').read_text(encoding='utf-8-sig'))
        assert readiness['core_ready'] and len(readiness['tools'])==15
        assert readiness['user_choice'].startswith('unattended:')
        checks.append('Silent installation records checked prerequisites and explicit advanced-tool readiness')
        manifest = json.loads((installed / "package-manifest.json").read_text(encoding="utf-8"))
        for name, expected in manifest["files"].items():
            assert hashlib.sha256((installed / name).read_bytes()).hexdigest() == expected, name
            assert not any(part in {".git", ".academy-sync", "workspace", "database"} for part in Path(name).parts)
        assert manifest["learner_data_included"] is False and manifest["cloud_credentials_included"] is False
        checks.append("Installed payload hashes match; no learner database, workspace or device credentials")
        denied = subprocess.run([str(installed / "MBANI Academy.exe"), "--data-dir",
                                 str(installed / "README.txt/cannot-be-a-directory"), "--smoke-test"], env=env, timeout=20)
        assert denied.returncode == 1
        checks.append("Unavailable learner folder produces a handled launcher error")
        subprocess.run([str(installed / "MBANI Academy.exe"), "--data-dir", str(data), "--smoke-test"],
                       env=env, check=True, timeout=60)
        assert json.loads((data / "desktop-smoke.json").read_text())["passed"] is True
        checks.append("Compiled Windows launcher starts and stops bundled Python with Unicode/spaced data path")
        url = start()
        page = request(url, "/", raw=True)
        assert b"MBANI" in page
        paths = request(url, "/api/paths")
        assert len(paths["paths"] if isinstance(paths, dict) else paths) == 3
        runtime = request(url, "/api/runtime")
        assert runtime["mode"] == "local" and not runtime["configured"]
        checks.append("Installed app serves all three courses locally without login or cloud pairing")
        note = request(url, "/api/notes", {"title": "Installed learner note", "body": "Keep this note across updates and restores."})
        assert note
        lesson = request(url, "/api/lessons/fnd-files-and-directories")
        assert lesson.get("body") and lesson.get("sections")
        section = lesson["sections"][1]["id"]
        request(url, "/api/lessons/fnd-files-and-directories/reading-position", {"section_id": section})
        assert request(url, "/api/lessons/fnd-files-and-directories/reading-position")["section_id"] == section
        checks.append("Written lesson, guided sections, private Notes and saved reading position")
        for route in ["/api/external-labs/core-v1/bundle", "/api/case-packs/shop-revenue-v1/bundle"]:
            package = area / ("practice.zip" if "external-labs" in route else "case.zip")
            package.write_bytes(request(url, route, raw=True))
            with zipfile.ZipFile(package) as archive:
                assert archive.testzip() is None and len(archive.namelist()) > 5
        checks.append("Offline practice kit and applied-case downloads have valid complete ZIPs")
        probe = "from backend.safe_runner import run; import sqlite3; assert run('print(6 * 7)') == (True, '42'); assert not run('import os')[0]; c=sqlite3.connect(':memory:'); c.execute('create virtual table search using fts5(body)'); print(sqlite3.sqlite_version)"
        subprocess.run([str(installed / "runtime/python.exe"), "-c", probe], env=env,
                       stdout=log, stderr=log, check=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        checks.append("Bundled safe Python subprocess works; prohibited import rejected; SQLite/FTS5 available")
        backup = area / "progress-backup.zip"
        backup.write_bytes(request(url, "/api/backup", raw=True))
        with zipfile.ZipFile(backup) as archive:
            assert archive.testzip() is None and "academy.db" in archive.namelist()
        stop()
        original_db = hashlib.sha256((data / "database/academy.db").read_bytes()).hexdigest()
        install()
        assert hashlib.sha256((data / "database/academy.db").read_bytes()).hexdigest() == original_db
        url = start()
        assert any(n["title"] == "Installed learner note" for n in request(url, "/api/notes"))
        assert request(url, "/api/lessons/fnd-files-and-directories/reading-position")["section_id"] == section
        stop()
        checks.append("Reinstallation/update retains learner database, Notes and saved reading position")
        connection = sqlite3.connect(data / "database/academy.db")
        try:
            connection.execute("DELETE FROM notes")
            connection.commit()
        finally:
            connection.close()
        subprocess.run([str(installed / "runtime/python.exe"), str(installed / "app/desktop/bootstrap.py"),
                        "--data-dir", str(data), "--restore", str(backup)], env=env,
                       stdout=log, stderr=log, check=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
        url = start()
        assert any(n["title"] == "Installed learner note" for n in request(url, "/api/notes"))
        stop()
        assert list((data / "database").glob("academy.pre-restore-*.db"))
        checks.append("Portable progress backup restores into installed app, retaining a safety copy")
        # The desktop launcher must pass the setup-selected learning Python to
        # the backend, even when that interpreter is not on the app's PATH.
        (data/'dependencies.json').write_text(json.dumps(readiness),encoding='utf-8')
        native = subprocess.Popen([str(installed / "MBANI Academy.exe"), "--data-dir", str(data), "--no-open"], env=env)
        wait_until(lambda: (data / "desktop-session.json").exists())
        if readiness.get('selected_python'):
            native_session=json.loads((data/'desktop-session.json').read_text(encoding='utf-8'))
            notebook=request(native_session['url'],'/api/jupyter/status')
            assert notebook['source']=='selected-python'
            assert Path(notebook['python_executable']).resolve()==Path(readiness['selected_python']).resolve()
            checks.append('Launcher and Notebook status use the exact interpreter saved by setup')
        user32 = ctypes.windll.user32
        windows = []
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def find(hwnd, _):
            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
            if pid.value == native.pid and user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
                title = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(ctypes.c_void_p(hwnd), title, 256)
                if title.value == "MBANI Academy": windows.append(hwnd)
            return True
        def window():
            user32.EnumWindows(callback_type(find), 0)
            return windows[0] if windows else None
        handle = wait_until(window)
        command = subprocess.list2cmdline([str(setup), "/S", "/TESTMODE", "/COREONLY"]) + " /D=" + str(installed)
        blocked = subprocess.run(command, env=env, timeout=20)
        assert blocked.returncode == 2
        checks.append("Real native launcher window opens; installer refuses update while app is running")
        user32.PostMessageW(ctypes.c_void_p(handle), 0x0010, 0, 0)
        assert native.wait(timeout=15) == 0
        native = None
        assert not (data / "desktop-session.json").exists()
        checks.append("Closing the native launcher stops its own server cleanly")
        unknown = installed / "user-created-file.txt"
        unknown.write_text("The uninstaller must leave unknown files alone.")
        before = hashlib.sha256((data / "database/academy.db").read_bytes()).hexdigest()
        subprocess.run([str(installed / "Uninstall.exe"), "/S"], env=env, check=True, timeout=30)
        wait_until(lambda: not (installed / "MBANI Academy.exe").exists())
        assert unknown.is_file()
        assert hashlib.sha256((data / "database/academy.db").read_bytes()).hexdigest() == before
        checks.append("Actual uninstall removes app, retains learner data and preserves unknown files")
        result["passed"] = True
        return result
    except Exception as error:
        result["passed"] = False
        result["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        if child:
            try: stop()
            except Exception: child.kill()
        if native and native.poll() is None:
            native.terminate()
        log.close()
        (setup.parent / "windows-validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", type=Path)
    verify(parser.parse_args().setup.resolve())
