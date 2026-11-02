"""Verify packaged Windows icon resources and actual isolated native windows.

Uses only Python's standard library and Windows APIs. No browser is opened,
dependencies are not installed, and the real learner profile is never used.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def wait_until(check, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        answer = check()
        if answer:
            return answer
        time.sleep(.1)
    raise TimeoutError("The owned test window did not reach the expected state.")


def read_ico(path):
    data = path.read_bytes()
    require(len(data) >= 6, "ICO header is truncated.")
    reserved, kind, count = struct.unpack_from("<HHH", data)
    require(reserved == 0 and kind == 1 and count == len(SIZES), "Unexpected ICO directory.")
    require(len(data) >= 6 + 16 * count, "ICO frame directory is truncated.")
    frames = {}
    for index in range(count):
        width, height, _, zero, planes, bits, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * index)
        width, height = width or 256, height or 256
        require(zero == 0 and planes == 1 and bits == 32, "ICO must contain 32-bit colour frames.")
        require(width == height and width not in frames, "ICO frame size is repeated or not square.")
        require(offset >= 6 + 16 * count and offset + length <= len(data), "ICO image escapes file bounds.")
        image = data[offset:offset + length]
        if image.startswith(b"\x89PNG\r\n\x1a\n"):
            require(len(image) >= 24 and struct.unpack_from(">II", image, 16) == (width, height), "PNG frame dimensions differ.")
        else:
            require(len(image) >= 40, "DIB frame is truncated.")
            header, dib_width, dib_height, dib_planes, dib_bits = struct.unpack_from("<IiiHH", image)
            require(header >= 40 and dib_width == width and abs(dib_height) == 2 * height,
                    "ICO DIB dimensions differ from its directory.")
            require(dib_planes == 1 and dib_bits == bits, "ICO DIB colour depth differs.")
        frames[width] = image
    require(set(frames) == set(SIZES), "ICO does not contain all ten required resolutions.")
    return frames


class BITMAP(ctypes.Structure):
    _fields_ = [("bmType", wintypes.LONG), ("bmWidth", wintypes.LONG), ("bmHeight", wintypes.LONG),
                ("bmWidthBytes", wintypes.LONG), ("bmPlanes", wintypes.WORD),
                ("bmBitsPixel", wintypes.WORD), ("bmBits", ctypes.c_void_p)]


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD), ("yHotspot", wintypes.DWORD),
                ("hbmMask", ctypes.c_void_p), ("hbmColor", ctypes.c_void_p)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


class Windows:
    def __init__(self):
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.gdi = ctypes.WinDLL("gdi32", use_last_error=True)
        pointer = ctypes.c_void_p
        self.resource_callback = ctypes.WINFUNCTYPE(wintypes.BOOL, pointer, pointer, pointer, ctypes.c_ssize_t)
        self.window_callback = ctypes.WINFUNCTYPE(wintypes.BOOL, pointer, ctypes.c_ssize_t)
        signatures = [
            (self.kernel, "LoadLibraryExW", [wintypes.LPCWSTR, pointer, wintypes.DWORD], pointer),
            (self.kernel, "FreeLibrary", [pointer], wintypes.BOOL),
            (self.kernel, "EnumResourceNamesW", [pointer, pointer, self.resource_callback, ctypes.c_ssize_t], wintypes.BOOL),
            (self.kernel, "FindResourceW", [pointer, pointer, pointer], pointer),
            (self.kernel, "SizeofResource", [pointer, pointer], wintypes.DWORD),
            (self.kernel, "LoadResource", [pointer, pointer], pointer),
            (self.kernel, "LockResource", [pointer], pointer),
            (self.user, "EnumWindows", [self.window_callback, ctypes.c_ssize_t], wintypes.BOOL),
            (self.user, "EnumChildWindows", [pointer, self.window_callback, ctypes.c_ssize_t], wintypes.BOOL),
            (self.user, "GetWindowThreadProcessId", [pointer, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
            (self.user, "GetWindowTextW", [pointer, wintypes.LPWSTR, ctypes.c_int], ctypes.c_int),
            (self.user, "IsWindowVisible", [pointer], wintypes.BOOL),
            (self.user, "IsWindowEnabled", [pointer], wintypes.BOOL),
            (self.user, "SetWindowPos", [pointer, pointer, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT], wintypes.BOOL),
            (self.user, "PostMessageW", [pointer, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t], wintypes.BOOL),
            (self.user, "SendMessageTimeoutW", [pointer, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t,
                                               wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)], ctypes.c_ssize_t),
            (self.user, "GetIconInfo", [pointer, ctypes.POINTER(ICONINFO)], wintypes.BOOL),
            (self.user, "CreateIconFromResourceEx", [pointer, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD,
                                                    ctypes.c_int, ctypes.c_int, wintypes.UINT], pointer),
            (self.user, "DestroyIcon", [pointer], wintypes.BOOL),
            (self.user, "DrawIconEx", [pointer, ctypes.c_int, ctypes.c_int, pointer, ctypes.c_int, ctypes.c_int,
                                       wintypes.UINT, pointer, wintypes.UINT], wintypes.BOOL),
            (self.gdi, "GetObjectW", [pointer, ctypes.c_int, pointer], ctypes.c_int),
            (self.gdi, "CreateCompatibleDC", [pointer], pointer),
            (self.gdi, "CreateDIBSection", [pointer, pointer, wintypes.UINT, ctypes.POINTER(pointer), pointer, wintypes.DWORD], pointer),
            (self.gdi, "SelectObject", [pointer, pointer], pointer),
            (self.gdi, "DeleteObject", [pointer], wintypes.BOOL),
            (self.gdi, "DeleteDC", [pointer], wintypes.BOOL),
        ]
        for library, name, arguments, result in signatures:
            function = getattr(library, name)
            function.argtypes, function.restype = arguments, result
        self.class_icon = self.user.GetClassLongPtrW if ctypes.sizeof(pointer) == 8 else self.user.GetClassLongW
        self.class_icon.argtypes, self.class_icon.restype = [pointer, ctypes.c_int], pointer

    def resource(self, module, kind, name):
        named = ctypes.c_wchar_p(name) if isinstance(name, str) else None
        name_pointer = ctypes.cast(named, ctypes.c_void_p) if named is not None else ctypes.c_void_p(name)
        found = self.kernel.FindResourceW(module, name_pointer, kind)
        if not found:
            raise ctypes.WinError(ctypes.get_last_error())
        length = self.kernel.SizeofResource(module, found)
        loaded = self.kernel.LoadResource(module, found)
        address = self.kernel.LockResource(loaded)
        require(length and address, "Executable resource could not be read.")
        return ctypes.string_at(address, length)

    def executable_icons(self, path, frames):
        # DATAFILE + IMAGE_RESOURCE inspect bytes without executing any code.
        module = self.kernel.LoadLibraryExW(str(path), None, 0x22)
        if not module:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            names = []
            def found(_module, _kind, name, _extra):
                names.append(name if name <= 0xffff else ctypes.wstring_at(name))
                return True
            callback = self.resource_callback(found)
            if not self.kernel.EnumResourceNamesW(module, 14, callback, 0):
                raise ctypes.WinError(ctypes.get_last_error())
            groups = []
            for name in names:
                group = self.resource(module, 14, name)
                require(len(group) >= 6, "Icon-group header is truncated.")
                reserved, kind, count = struct.unpack_from("<HHH", group)
                require(reserved == 0 and kind == 1 and 0 < count <= 256, "Invalid executable icon group.")
                require(len(group) >= 6 + 14 * count, "Executable icon directory is truncated.")
                matching = set()
                for index in range(count):
                    width, height, _, _, _, bits, length, resource_id = struct.unpack_from("<BBBBHHIH", group, 6 + 14 * index)
                    width, height = width or 256, height or 256
                    image = self.resource(module, 3, resource_id)
                    if width == height and width in frames and bits == 32 and length == len(image) and image == frames[width]:
                        matching.add(width)
                groups.append({"group": str(name), "matching_sizes": sorted(matching), "frame_count": count})
            require(any(set(group["matching_sizes"]) == set(SIZES) for group in groups),
                    "No icon group in " + path.name + " matches all ten canonical ICO image resources: " + repr(groups))
            return groups
        finally:
            self.kernel.FreeLibrary(module)

    def title(self, handle):
        value = ctypes.create_unicode_buffer(1024)
        self.user.GetWindowTextW(handle, value, len(value))
        return value.value

    def owned_window(self, process, title):
        if process.poll() is not None:
            raise RuntimeError("Owned application exited before its window was available: " + str(process.returncode))
        result = []
        def found(handle, _):
            process_id = wintypes.DWORD()
            self.user.GetWindowThreadProcessId(handle, ctypes.byref(process_id))
            if process_id.value == process.pid and self.user.IsWindowVisible(handle) and self.title(handle) == title:
                result.append(handle)
            return True
        self.user.EnumWindows(self.window_callback(found), 0)
        if result:
            self.user.SetWindowPos(result[0], None, -20000, -20000, 0, 0, 0x0015)
            return result[0]
        return None

    def checker_finished_scanning(self, handle):
        ready = []
        def found(child, _):
            if self.title(child) == "Check again" and self.user.IsWindowEnabled(child):
                ready.append(child)
            return True
        self.user.EnumChildWindows(handle, self.window_callback(found), 0)
        return bool(ready)

    def icon_dimensions(self, icon):
        information = ICONINFO()
        require(self.user.GetIconInfo(icon, ctypes.byref(information)), "Could not inspect window icon.")
        try:
            bitmap = BITMAP()
            require(self.gdi.GetObjectW(information.hbmColor or information.hbmMask, ctypes.sizeof(bitmap), ctypes.byref(bitmap)),
                    "Could not inspect icon bitmap dimensions.")
            return bitmap.bmWidth, bitmap.bmHeight if information.hbmColor else bitmap.bmHeight // 2
        finally:
            for item in (information.hbmColor, information.hbmMask):
                if item:
                    self.gdi.DeleteObject(item)

    def pixels(self, icon, width, height):
        dc = self.gdi.CreateCompatibleDC(None)
        require(dc, "Could not create icon rendering context.")
        bitmap = previous = None
        try:
            header = BITMAPINFOHEADER()
            header.biSize, header.biWidth, header.biHeight = ctypes.sizeof(header), width, -height
            header.biPlanes, header.biBitCount = 1, 32
            address = ctypes.c_void_p()
            bitmap = self.gdi.CreateDIBSection(dc, ctypes.byref(header), 0, ctypes.byref(address), None, 0)
            require(bitmap and address.value, "Could not create icon rendering bitmap.")
            previous = self.gdi.SelectObject(dc, bitmap)
            ctypes.memset(address, 0, width * height * 4)
            require(self.user.DrawIconEx(dc, 0, 0, icon, width, height, 0, None, 3), "Could not render icon.")
            return ctypes.string_at(address, width * height * 4)
        finally:
            if previous:
                self.gdi.SelectObject(dc, previous)
            if bitmap:
                self.gdi.DeleteObject(bitmap)
            self.gdi.DeleteDC(dc)

    def window_icon(self, handle, frames):
        icon, origin = None, None
        for value, label in ((1, "WM_GETICON/ICON_BIG"), (0, "WM_GETICON/ICON_SMALL"), (2, "WM_GETICON/ICON_SMALL2")):
            answer = ctypes.c_size_t()
            if self.user.SendMessageTimeoutW(handle, 0x007f, value, 0, 2, 2000, ctypes.byref(answer)) and answer.value:
                icon, origin = answer.value, label
                break
        if not icon:
            for value, label in ((-14, "GCLP_HICON"), (-34, "GCLP_HICONSM")):
                icon = self.class_icon(handle, value)
                if icon:
                    origin = label
                    break
        require(icon, "The actual native window has no app icon.")
        width, height = self.icon_dimensions(icon)
        require(0 < width <= 512 and 0 < height <= 512, "Unexpected native icon dimensions.")
        actual = self.pixels(icon, width, height)
        # .NET may select a source frame and scale it to the current desktop's
        # DPI. Compare rendered pixels against each canonical source frame.
        for source_size in sorted(frames, key=lambda value: abs(value - width)):
            source = ctypes.create_string_buffer(frames[source_size])
            reference = self.user.CreateIconFromResourceEx(source, len(frames[source_size]), True, 0x00030000, 0, 0, 0)
            require(reference, "Windows could not decode a canonical ICO frame.")
            try:
                if self.pixels(reference, width, height) == actual:
                    return {"retrieved_via": origin, "window_size": [width, height], "source_frame": source_size,
                            "rendered_bgra_sha256": hashlib.sha256(actual).hexdigest()}
            finally:
                self.user.DestroyIcon(reference)
        raise AssertionError("Actual native window icon pixels do not match the canonical artwork.")

    def close(self, process, window, expected):
        if process.poll() is None:
            require(window, "Cannot cleanly close an owned process without its native window.")
            self.user.PostMessageW(window, 0x0010, 0, 0)
            require(process.wait(timeout=25) == expected, "Owned native window did not exit cleanly.")


def verify(setup):
    if os.name != "nt":
        raise RuntimeError("This verification requires Windows.")
    require(setup.is_file(), "Setup executable was not found.")
    windows = Windows()
    test_root = Path.home() / "MBANI-App-Tests"
    test_root.mkdir(exist_ok=True)
    area = Path(tempfile.mkdtemp(prefix="icon-", dir=test_root)).resolve()
    require(test_root.resolve() in area.parents, "Test area must remain within the dedicated test root.")
    installed, profile = area / "installed", area / "learner"
    profile.mkdir()
    marker = profile / "keep-after-uninstall.txt"
    marker.write_text("Isolated icon-verification profile; preserve on uninstall.", encoding="utf-8")
    report = {"date": datetime.now(UTC).isoformat(), "setup": str(setup), "area": str(area), "checks": [],
              "test_mode": True, "real_learner_data_used": False, "browser_opened": False,
              "dependencies_installed": False, "resource_inspection": {}, "actual_window_icons": {},
              "limits": ["Tested on this Windows PC; no clean-machine or alternate-DPI test.",
                         "Shortcut registration is skipped in TESTMODE; target executable resources are checked.",
                         "No assertion about the Windows shell icon cache or the separate browser app window."]}
    checks = report["checks"]
    env = os.environ.copy()
    for name in list(env):
        if name.startswith("ACADEMY_") or name in {"PYTHONHOME", "PYTHONPATH"}:
            env.pop(name)
    env["PATH"] = str(Path(os.environ["WINDIR"]) / "System32")
    native = checker = None
    native_window = checker_window = None
    uninstalled = False
    try:
        lock = json.loads((ROOT / "frontend/assets/BRAND_LOCK.json").read_text(encoding="utf-8"))
        source = ROOT / "frontend/assets/mbani-icon.svg"
        source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        require(source_hash == lock["assets"][source.name], "Locked source icon artwork has changed.")
        report["locked_source_sha256"] = source_hash
        checks.append("Existing source SVG still matches the protected brand-lock hash")
        icon_path = ROOT / "desktop/assets/mbani-academy.ico"
        frames = read_ico(icon_path)
        report["ico_sha256"] = hashlib.sha256(icon_path.read_bytes()).hexdigest()
        report["canonical_frames"] = {str(size): hashlib.sha256(image).hexdigest() for size, image in sorted(frames.items())}
        checks.append("Canonical ICO contains all ten square 32-bit resolutions with valid frame bounds")
        # NSIS requires /D= last and unquoted, even when its path has spaces.
        command = subprocess.list2cmdline([str(setup), "/S", "/TESTMODE", "/COREONLY"]) + " /D=" + str(installed)
        subprocess.run(command, env=env, check=True, timeout=180)
        require((installed / "MBANI Academy.exe").is_file(), "Silent installation did not produce the launcher.")
        checks.append("Actual silent TESTMODE COREONLY installation uses an isolated short directory")
        for label, path in (("setup", setup), ("launcher", installed / "MBANI Academy.exe"),
                            ("checker", installed / "MBANI Setup Check.exe"), ("uninstaller", installed / "Uninstall.exe")):
            report["resource_inspection"][label] = windows.executable_icons(path, frames)
            checks.append(label.capitalize() + " contains all ten exact canonical icon image resources")
        readiness = installed / "dependency-report.json"
        require(readiness.is_file(), "Setup readiness report was not created.")
        shutil.copyfile(readiness, profile / "dependencies.json")
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 7  # SW_SHOWMINNOACTIVE; owned windows are then moved offscreen.
        native = subprocess.Popen([str(installed / "MBANI Academy.exe"), "--no-open", "--data-dir", str(profile)],
                                  env=env, startupinfo=startup)
        native_window = wait_until(lambda: windows.owned_window(native, "MBANI Academy"))
        report["actual_window_icons"]["launcher"] = windows.window_icon(native_window, frames)
        windows.close(native, native_window, 0)
        native = None
        require(not (profile / "desktop-session.json").exists(), "Launcher left its private server running.")
        checks.append("Actual launcher WM_GETICON/class icon renders canonical pixels; close stops its private server")
        checker = subprocess.Popen([str(installed / "MBANI Setup Check.exe"), "--setup", "--report", str(area / "checker-report.json")],
                                   env=env, startupinfo=startup)
        checker_window = wait_until(lambda: windows.owned_window(checker, "MBANI Academy Setup — Learning tools"))
        report["actual_window_icons"]["checker"] = windows.window_icon(checker_window, frames)
        # Wait for the read-only probes to settle before cancelling. This also
        # exercises the checker's normal cancellation and StopProbes path.
        wait_until(lambda: windows.checker_finished_scanning(checker_window), timeout=150)
        windows.close(checker, checker_window, 2)
        checker = None
        checks.append("Actual learning-tools WM_GETICON/class icon renders canonical pixels; settled checker cancels cleanly")
        database = profile / "database/academy.db"
        require(database.is_file(), "Isolated launcher did not initialize its learner database.")
        before = hashlib.sha256(database.read_bytes()).hexdigest()
        subprocess.run([str(installed / "Uninstall.exe"), "/S"], env=env, check=True, timeout=45)
        wait_until(lambda: not (installed / "MBANI Academy.exe").exists(), timeout=25)
        require(marker.is_file() and hashlib.sha256(database.read_bytes()).hexdigest() == before,
                "Uninstall modified the isolated learner files.")
        uninstalled = True
        checks.append("Test-mode uninstall completes and preserves isolated learner files")
        report["passed"] = True
        return report
    except Exception as error:
        report["passed"] = False
        report["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        cleanup_errors = []
        for process, handle, expected in ((checker, checker_window, 2), (native, native_window, 0)):
            if process is not None and process.poll() is None:
                try:
                    windows.close(process, handle, expected)
                except Exception as error:
                    cleanup_errors.append(str(error))
                    # Limit fallback termination to this owned process tree.
                    try:
                        subprocess.run([str(Path(os.environ["WINDIR"]) / "System32/taskkill.exe"),
                                        "/PID", str(process.pid), "/T", "/F"], env=env,
                                       capture_output=True, timeout=20, check=False)
                    except Exception as terminate_error:
                        cleanup_errors.append("Owned process termination: " + str(terminate_error))
        if not uninstalled and (installed / "Uninstall.exe").is_file():
            try:
                subprocess.run([str(installed / "Uninstall.exe"), "/S"], env=env, check=True, timeout=45)
                wait_until(lambda: not (installed / "MBANI Academy.exe").exists(), timeout=25)
            except Exception as error:
                cleanup_errors.append("Test uninstall: " + str(error))
        report["cleanup_errors"] = cleanup_errors
        if cleanup_errors:
            report["passed"] = False
        destination = ROOT / "dist/windows/icon-validation.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup", required=True, type=Path, help="Built Windows setup executable to verify")
    outcome = verify(parser.parse_args().setup.resolve())
    raise SystemExit(0 if outcome["passed"] else 1)
