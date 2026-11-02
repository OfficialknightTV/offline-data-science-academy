"""Verify the dark Windows setup host and discovery-first dependency connection.

Uses only owned windows and a disposable short test directory. It never clicks
download actions, opens a browser, or changes the real learner profile.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time
import winreg
import urllib.request
import zlib

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("academy_owned_ui", ROOT / "scripts/verify_dependency_setup.py")
ui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ui)
user = ctypes.WinDLL("user32", use_last_error=True)
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
user.GetClassNameW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int]
user.IsWindowVisible.argtypes = [ctypes.c_void_p]
user.IsWindowEnabled.argtypes = [ctypes.c_void_p]
user.SetWindowTextW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
user.PostMessageW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
user.SendMessageW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
user.SendMessageW.restype = ctypes.c_ssize_t


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def wait(check, timeout=180, label="expected owned setup state"):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        answer = check()
        if answer:
            return answer
        time.sleep(.1)
    raise TimeoutError("Timed out waiting for " + label)


def class_name(handle):
    buffer = ctypes.create_unicode_buffer(256)
    user.GetClassNameW(ctypes.c_void_p(handle), buffer, len(buffer))
    return buffer.value


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t),
                ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                ("parent", wintypes.DWORD), ("priority", wintypes.LONG),
                ("flags", wintypes.DWORD), ("exe", wintypes.WCHAR * 260)]


kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
kernel.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32)]
kernel.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32)]
kernel.CloseHandle.argtypes = [ctypes.c_void_p]
kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel.OpenProcess.restype = ctypes.c_void_p
kernel.TerminateProcess.argtypes = [ctypes.c_void_p, wintypes.UINT]


def descendants(root_pid):
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)
    require(snapshot not in (None, ctypes.c_void_p(-1).value), "Process snapshot failed")
    entries = []
    try:
        entry = PROCESSENTRY32(); entry.dwSize = ctypes.sizeof(entry)
        found = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
        while found:
            entries.append((entry.pid, entry.parent))
            found = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    owned = {root_pid}
    while True:
        expanded = owned | {pid for pid, parent in entries if parent in owned}
        if expanded == owned:
            return owned
        owned = expanded


def visible_owned(root_pid):
    owned = descendants(root_pid)
    return [(handle, pid, title) for handle, pid, title in ui.windows()
            if pid in owned and title and user.IsWindowVisible(ctypes.c_void_p(handle))]


def child(window, exact=None, prefix=None, enabled=True):
    return next((handle for handle, title in ui.child_texts(window)
                 if (title == exact if exact is not None else title.startswith(prefix))
                 and user.IsWindowVisible(ctypes.c_void_p(handle))
                 and (not enabled or user.IsWindowEnabled(ctypes.c_void_p(handle)))), None)


def owned_title(root_pid, title):
    return next(((h, p) for h, p, t in visible_owned(root_pid) if t == title), None)


def editable(window):
    return [(h, t) for h, t in ui.child_texts(window)
            if ".EDIT." in class_name(h) and user.IsWindowVisible(ctypes.c_void_p(h))]


def read_edit(handle):
    # GetWindowText may expose the foreign control's cached caption rather
    # than edited contents. Standard edit messages marshal across processes.
    buffer = ctypes.create_unicode_buffer(32768)
    user.SendMessageW(ctypes.c_void_p(handle), 0x000D, len(buffer), ctypes.cast(buffer, ctypes.c_void_p).value)
    return buffer.value


def write_edit(handle, value):
    user.SendMessageW(ctypes.c_void_p(handle), 0x00B1, 0, -1)  # EM_SETSEL
    buffer = ctypes.create_unicode_buffer(value)
    user.SendMessageW(ctypes.c_void_p(handle), 0x00C2, 1, ctypes.cast(buffer, ctypes.c_void_p).value)  # EM_REPLACESEL
    require(read_edit(handle) == value, "Owned edit did not receive its requested value")


def top(handle):
    rectangle = wintypes.RECT()
    require(user.GetWindowRect(ctypes.c_void_p(handle), ctypes.byref(rectangle)), "Owned control bounds are unavailable")
    return rectangle.top


def progress_bar(window):
    result = []
    def callback(handle, _):
        if "msctls_progress32" in class_name(handle).lower() and user.IsWindowVisible(ctypes.c_void_p(handle)):
            result.append(handle)
        return True
    user.EnumChildWindows(ctypes.c_void_p(window), ui.CALLBACK(callback), 0)
    return result[0] if result else None


def progress_palette(window):
    bar = progress_bar(window)
    require(bar, "An actual progress bar was not created on the owned setup surface")
    fill = user.SendMessageW(ctypes.c_void_p(bar), 0x040F, 0, 0) & 0xFFFFFF
    track = user.SendMessageW(ctypes.c_void_p(bar), 0x040E, 0, 0) & 0xFFFFFF
    position = user.SendMessageW(ctypes.c_void_p(bar), 0x0408, 0, 0)
    require(fill == 0xDDDAD8 and track == 0x1D1A17, "Progress control did not retain the MBANI silver fill and dark track")
    require(0 <= position <= 100, "Progress position is outside its configured range")
    return {"fill": "#d8dadd", "track": "#171a1d", "position": position}


def png_dark_fraction(path):
    data = path.read_bytes(); cursor = 8; compressed = []
    require(data[:8] == b"\x89PNG\r\n\x1a\n", "Owned preview is not a PNG")
    width = height = None
    while cursor < len(data):
        length = struct.unpack_from(">I", data, cursor)[0]
        kind = data[cursor + 4:cursor + 8]
        content = data[cursor + 8:cursor + 8 + length]
        if kind == b"IHDR":
            width, height, bits, colour = struct.unpack_from(">IIBB", content)
            require(bits == 8 and colour == 2, "Preview is not the expected RGB PNG")
        if kind == b"IDAT":
            compressed.append(content)
        cursor += length + 12
    rows = zlib.decompress(b"".join(compressed)); stride = 1 + width * 3
    count = dark = 0
    for y in range(35, height - 10):
        require(rows[y * stride] == 0, "Unexpected PNG filter in owned capture")
        for x in range(10, width - 10):
            position = y * stride + 1 + x * 3
            dark += max(rows[position:position + 3]) < 95
            count += 1
    return round(dark / max(1, count), 4)


def known_existing_apps():
    result = {}
    paths = {
        "git": [shutil.which("git.exe"), r"C:\Program Files\Git\cmd\git.exe"],
        "vscode": [str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe"), r"C:\Program Files\Microsoft VS Code\Code.exe"],
        "spreadsheet": [r"C:\Program Files\LibreOffice\program\scalc.exe", r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE"],
    }
    for id_, names in {"vscode": ["Code.exe"], "spreadsheet": ["EXCEL.EXE", "soffice.exe"]}.items():
        for name in names:
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                    try:
                        with winreg.OpenKey(hive, r"Software\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + name, 0, winreg.KEY_READ | view) as key:
                            paths[id_].append(str(winreg.QueryValueEx(key, None)[0]).strip('"'))
                    except OSError:
                        pass
    for key, candidates in paths.items():
        found = next((str(Path(p).resolve()) for p in candidates if p and Path(p).is_file()), None)
        if found:
            result[key] = found
    return result


def verify(setup, custom_root=None):
    require(os.name == "nt" and setup.is_file(), "A built Windows setup executable is required")
    test_root = (custom_root or (Path.home() / "MBANI-App-Tests")).resolve(); test_root.mkdir(parents=True,exist_ok=True)
    area = Path(tempfile.mkdtemp(prefix="discovery-setup-", dir=test_root)).resolve()
    require(test_root.resolve() in area.parents, "Test area leaves its dedicated root")
    target = area / "installed"
    learner = area / "learner"; learner.mkdir()
    marker = learner / "keep-after-uninstall.txt"; marker.write_text("Owned setup fixture", encoding="utf-8")
    record = {"date": datetime.now(UTC).isoformat(), "setup": str(setup),
              "setup_sha256": hashlib.sha256(setup.read_bytes()).hexdigest(), "area": str(area),
              "checks": [], "screenshots": [], "browser_opened": False, "dependencies_downloaded": False,
              "owner_learner_data_used": False, "test_mode": True,
              "limits": ["Existing Windows PC only; no clean-machine or alternate-DPI claim.",
                         "Windows-owned UAC and SmartScreen are outside the application theme.",
                         "Private downloads are not invoked by this UI verification.",
                         "Shell registration and real owner profile are skipped in TESTMODE."]}
    checks = record["checks"]
    process = None; host = None; native = None
    owned_pids = set()

    def capture(handle, pid, name):
        ui.offscreen(handle)
        destination = ROOT / "docs/previews" / ("windows-" + name + "-" + setup.name.removeprefix("MBANI-Academy-").split("-Windows-x64")[0] + ".png")
        result = ui.capture_owned_window(handle, pid, destination)
        result["dark_fraction"] = png_dark_fraction(destination)
        require(result["dark_fraction"] > .70, "The " + name + " surface is not predominantly dark")
        record["screenshots"].append(result)

    try:
        build = json.loads((setup.parent / "windows-build.json").read_text(encoding="utf-8"))
        checker = Path(build["payload"]) / "MBANI Setup Check.exe"
        for flag, name in (("--discovery-self-test", "discovery"), ("--theme-self-test", "theme")):
            report = area / (name + "-self-test.json")
            subprocess.run([str(checker), flag, "--report", str(report)], check=True, timeout=90)
            tested = json.loads(report.read_text(encoding="utf-8-sig"))
            require(tested["passed"], name + " self-tests failed")
            record[name + "_self_tests"] = tested["checks"]
            checks.append(name.capitalize() + " local checks pass without downloads or global changes")
        known = known_existing_apps(); record["known_existing_apps"] = known
        command = subprocess.list2cmdline([str(setup), "/TESTMODE"]) + " /D=" + str(target)
        startup = subprocess.STARTUPINFO(); startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW; startup.wShowWindow = 0
        process = subprocess.Popen(command, startupinfo=startup)
        first = wait(lambda: visible_owned(process.pid), timeout=45, label="the first owned setup window")
        owned_pids.update(descendants(process.pid))
        require(all(class_name(h) != "#32770" for h, _, _ in first), "A standard NSIS dialog was visible before the branded host")
        host, host_pid = wait(lambda: owned_title(process.pid, "MBANI Academy Setup"), timeout=45)
        require(class_name(host).startswith("WindowsForms"), "First setup window is not the custom native host")
        capture(host, host_pid, "setup-welcome")
        checks.append("First visible setup uses the dark MBANI host without a visible gray NSIS wizard")
        require(any(t == "Install MBANI Academy" for _, t in ui.child_texts(host)), "Welcome title is missing")
        ui.click(wait(lambda: child(host, exact="Next")))
        location = wait(lambda: next((h for h, t in editable(host) if t == str(target)), None), label="installation path field")
        use_c=child(host,exact="Use C:\\MBANI Academy")
        require(use_c,"C drive shortcut is missing")
        ui.click(use_c)
        require(read_edit(location)==r"C:\MBANI Academy","C drive shortcut did not select its dedicated folder")
        write_edit(location,str(target))
        checks.append("C drive shortcut selects C:\\MBANI Academy; a custom C drive folder is retained")
        capture(host, host_pid, "setup-folder")
        checks.append("Folder selection uses the same dark MBANI setup surface")

        # An invalid path opens the application's own error dialog, rather than
        # a system MessageBox. No files are installed by this action.
        write_edit(location, "")
        ui.click(wait(lambda: child(host, exact="Find tools")))
        error, error_pid = wait(lambda: owned_title(process.pid, "Choose an installation folder"), timeout=15)
        require(class_name(error).startswith("WindowsForms"), "Path errors opened an unthemed native MessageBox")
        capture(error, error_pid, "setup-message")
        ui.click(wait(lambda: child(error, exact="OK")))
        wait(lambda: not user.IsWindow(ctypes.c_void_p(error)), timeout=15)
        checks.append("Pre-installation validation opens a custom dark message dialog")
        write_edit(location, str(target))
        ui.click(wait(lambda: child(host, exact="Browse…")))
        picker, picker_pid = wait(lambda: owned_title(process.pid, "Choose an Academy folder"), timeout=20)
        require(class_name(picker).startswith("WindowsForms"), "Folder browsing opened an unthemed system dialog")
        capture(picker, picker_pid, "setup-browser")
        ui.click(wait(lambda: child(picker, exact="Cancel")))
        wait(lambda: not user.IsWindow(ctypes.c_void_p(picker)), timeout=15)
        require(read_edit(location) == str(target), "Cancelling folder browsing changed the destination")
        checks.append("Folder browser stays dark and cancellation preserves the chosen path")

        ui.click(wait(lambda: child(host, exact="Find tools")))
        review, review_pid = wait(lambda: owned_title(process.pid, "MBANI Academy Setup — Learning tools"), timeout=30)
        require(not target.exists(), "Application files were copied before dependency review")
        ready = wait(lambda: next((h for h, text in ui.child_texts(review)
                                  if text.startswith("Install Academy (") or text in {"Continue to install Academy", "Install missing tools, then Check again", "Prepare missing tools, then Check again"}), None),
                     timeout=300, label="read-only discovery and package probes")
        require(child(review, exact="Tool locations…"), "Custom search-folder action is missing")
        require(child(review, exact="Prepare missing tools"), "Missing-only preparation action is missing")
        capture(review, review_pid, "setup-tools")
        checks.append("Dependency review discovers existing tools before any application copy or download")
        checks.append("Existing locations and missing-only preparation are available in the dark tool review")
        ui.click(child(review, exact="Tool locations…"))
        locations, locations_pid = wait(lambda: owned_title(process.pid, "MBANI Academy — Tool locations"), timeout=20)
        capture(locations, locations_pid, "setup-locations")
        labels = {text for _, text in ui.child_texts(locations)}
        require({"Python environment", "Visual Studio Code", "Git", "Calc or Excel"}.issubset(labels), "Connected application choices are incomplete")
        require(child(locations, exact="Scan another folder…"), "User-selected broad search folder is unavailable")
        checks.append("Dark location review offers detected Python, editor, Git, spreadsheet and custom search folders")
        locate_buttons = [h for h, text in ui.child_texts(locations) if text == "Locate…"]
        require(len(locate_buttons) == 4, "Existing tool locations cannot all be selected manually")
        ui.click(min(locate_buttons, key=top))
        python_window, python_pid = wait(lambda: owned_title(process.pid, "Choose a Python interpreter"), timeout=20)
        capture(python_window, python_pid, "setup-python-browser")
        ui.click(wait(lambda: child(python_window, exact="Cancel")))
        wait(lambda: not user.IsWindow(ctypes.c_void_p(python_window)), timeout=15)
        ui.click(wait(lambda: child(locations, exact="Cancel")))
        wait(lambda: not user.IsWindow(ctypes.c_void_p(locations)), timeout=15)
        checks.append("Interpreter selection uses the custom dark file browser without replacing the detected choice")
        pending = ui.text(ready) != "Continue to install Academy"
        if not pending:
            # With every tool already ready, this production path only connects
            # existing locations. It must not download another toolset.
            ui.click(child(review, exact="Prepare missing tools"))
            prepared_state = target / "Tools/private-tools-state.json"
            shown = wait(lambda: owned_title(process.pid, "Prepare missing Academy tools") or ((None, None) if prepared_state.is_file() else None),
                         timeout=30, label="existing-tool preparation")
            if shown[0] is not None:
                preparing, preparing_pid = shown
                wait(lambda: progress_bar(preparing), timeout=10)
                record["preparation_progress"] = progress_palette(preparing)
                capture(preparing, preparing_pid, "setup-prepare-progress")
                wait(lambda: not user.IsWindow(ctypes.c_void_p(preparing)), timeout=90, label="existing-tool preparation without downloads")
                checks.append("Preparing already-ready tools shows a real silver progress control without package downloads")
            else:
                record["preparation_progress"] = {"observed": False, "reason": "Reuse completed before the progress window could be sampled"}
            wait(prepared_state.is_file, timeout=30, label="reused-tool configuration")
            wait(lambda: not user.IsWindowEnabled(ctypes.c_void_p(ready)), timeout=15, label="fresh post-configuration scan")
            wait(lambda: user.IsWindowEnabled(ctypes.c_void_p(ready)), timeout=300, label="fresh checked environment after reuse configuration")
            state = json.loads(prepared_state.read_text(encoding="utf-8-sig"))
            require(all(state.get("source_" + key) == "reused" for key in ("python", "vscode", "git", "spreadsheet")), "Existing tool preparation unexpectedly replaced a detected tool")
            checks.append("Preparing a complete environment reuses all four detected applications")
        if pending:
            require(not user.IsWindowEnabled(ctypes.c_void_p(ready)), "Full practical installation incorrectly permits missing dependencies")
            core = wait(lambda: child(review, prefix="Install the core only;"))
            ui.click(core)
            wait(lambda: user.IsWindowEnabled(ctypes.c_void_p(ready)), timeout=10)
        checks.append("Full setup requires readiness while deliberate core-only continuation remains available")
        ui.click(ready)
        wait(lambda: progress_bar(host), timeout=30, label="actual installation progress control")
        record["installation_progress"] = progress_palette(host)
        capture(host, host_pid, "setup-progress")
        checks.append("Core installation uses an actual silver progress bar on the dark setup surface")
        report_path = target / "dependency-report.json"
        wait(report_path.is_file, timeout=180, label="core installation and selected-tool report")
        finish = wait(lambda: child(host, exact="Finish"), timeout=180, label="final setup page")
        wait(lambda: any(t == "Your Academy is installed" for _, t in ui.child_texts(host)), timeout=10)
        capture(host, host_pid, "setup-finish")
        saved = json.loads(report_path.read_text(encoding="utf-8-sig")); record["saved_selection"] = saved
        require(Path(saved["tools_root"]).resolve() == (target / "Tools").resolve(), "Selected tools root does not match the installation folder")
        require(saved["core_ready"] and len(saved["tools"]) == 15, "Core readiness report is incomplete")
        require(saved.get("selected_python") and Path(saved["selected_python"]).is_file(), "A compatible existing Python was not connected on this known host")
        python_result = next(x for x in saved["tools"] if x["id"] == "python")
        require(python_result["state"] == "ready", "Detected Python did not pass its real readiness probe")
        for id_ in known:
            tool = next(x for x in saved["tools"] if x["id"] == id_)
            require(tool["state"] == "ready", "Known installed " + id_ + " was not connected")
            require(tool.get("origin") == "Detected existing", "Known installed " + id_ + " did not retain its reuse origin")
        require(saved.get("selected_tools"), "Selected existing application paths were not saved")
        checks.append("Actual discovered Python and installed application locations are saved for Academy reuse")
        require(not any((target / "Tools/cache/downloads").glob("*")), "Existing-tool setup unexpectedly downloaded tool archives")
        checks.append(("Core-only" if pending else "Existing-tool") + " setup completes without downloading or modifying existing tool installations")
        ui.click(finish)
        require(process.wait(timeout=30) == 0, "Setup did not close successfully")
        process = None
        shutil.copyfile(report_path,learner / "dependencies.json")
        native=subprocess.Popen([str(target / "MBANI Academy.exe"),"--no-open","--data-dir",str(learner)])
        owned_pids.add(native.pid)
        session_path=learner / "desktop-session.json"
        wait(lambda:session_path.is_file(),timeout=60,label="installed launcher local session")
        session=json.loads(session_path.read_text(encoding="utf-8"))
        require(session["url"].startswith("http://127.0.0.1:"),"Launcher did not use loopback")
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(session["url"]+"/api/jupyter/status",timeout=30) as response:
            notebook=json.loads(response.read())
        require(notebook["source"]=="selected-python","Configured external Python was not passed to the backend")
        require(Path(notebook["python_executable"]).resolve()==Path(saved["selected_python"]).resolve(),"Jupyter used another interpreter")
        if saved.get("science_ready"):require(notebook["available"],"Checked existing notebook environment was unavailable after installing")
        native_window=wait(lambda:next((h for h,pid,t in ui.windows() if pid==native.pid and t=="MBANI Academy"),None),timeout=30,label="owned launcher window")
        ui.offscreen(native_window);user.PostMessageW(ctypes.c_void_p(native_window),0x0010,0,0)
        require(native.wait(timeout=30)==0,"Installed launcher did not close cleanly");native=None
        wait(lambda:not session_path.exists(),timeout=10,label="owned server shutdown")
        record["notebook_handoff"]={"passed":True,"selected_python":notebook["python_executable"],"available":notebook["available"],"user_site":saved.get("python_user_site")}
        checks.append("Installed launcher and Jupyter use the exact detected environment and close cleanly without a browser")
        unknown = target / "preserve-unknown.txt"; unknown.write_text("keep", encoding="utf-8")
        subprocess.run([str(target / "Uninstall.exe"), "/S"], check=True, timeout=45)
        wait(lambda: not (target / "MBANI Academy.exe").exists(), timeout=30, label="test-mode uninstall")
        require(marker.read_text(encoding="utf-8") == "Owned setup fixture" and unknown.read_text() == "keep", "Uninstall removed learner or unknown files")
        checks.append("Actual test-mode uninstall retains learner data and unrecognised files")
        record["passed"] = True
        return record
    finally:
        if native is not None and native.poll() is None:
            try:
                for h,pid,t in ui.windows():
                    if pid==native.pid:user.PostMessageW(ctypes.c_void_p(h),0x0010,0,0)
                native.wait(timeout=15)
            except subprocess.TimeoutExpired:
                native.kill();native.wait()
        if process is not None:
            owned_pids.update(descendants(process.pid))
            # Only owned process descendants are terminated on a failed test.
            # No system/browser/app processes are selected by name.
            for pid in sorted(owned_pids, reverse=True):
                try:
                    handle = kernel.OpenProcess(0x0001, False, pid)
                    if handle:
                        try: kernel.TerminateProcess(ctypes.c_void_p(handle), 1)
                        finally: kernel.CloseHandle(ctypes.c_void_p(handle))
                except OSError:
                    pass
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        record.setdefault("passed", False)
        destination = setup.parent / "setup-discovery-validation.json"
        destination.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", type=Path, nargs="?", default=ROOT / "dist/windows/MBANI-Academy-2.4.1-Windows-x64-Setup.exe")
    parser.add_argument("--test-root",type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.setup.resolve(),args.test_root), indent=2))
