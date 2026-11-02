"""Build an offline, per-user Windows installer; never bundle learner state."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2.4.1"
PYTHON_VERSION = "3.14.10"
PYTHON_SHA256 = "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159"
PYTHON_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"
NSIS_VERSION = "3.13"
NSIS_URL = f"https://downloads.sourceforge.net/project/nsis/NSIS%203/{NSIS_VERSION}/nsis-{NSIS_VERSION}.zip"


def download(url: str, target: Path, digest: str | None = None) -> None:
    if not target.is_file():
        print(f"Downloading {target.name}", flush=True)
        temporary = target.with_suffix(target.suffix + ".part")
        with urllib.request.urlopen(url, timeout=45) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
        temporary.replace(target)
    if digest and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {target.name}")


def extract(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if destination.resolve() not in target.parents and target != destination.resolve():
                raise ValueError("Archive path escapes its destination.")
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Symlinks are not permitted in packaging inputs.")
        archive.extractall(destination)


def build(output: Path) -> Path:
    if os.name != "nt":
        raise RuntimeError("Build this installer on Windows. Linux packaging is a separate next milestone.")
    cache = ROOT / ".desktop-build"
    downloads = cache / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    runtime_zip = downloads / f"python-{PYTHON_VERSION}-embed-amd64.zip"
    nsis_zip = downloads / f"nsis-{NSIS_VERSION}.zip"
    download(PYTHON_URL, runtime_zip, PYTHON_SHA256)
    download(NSIS_URL, nsis_zip)
    tools = cache / f"nsis-{NSIS_VERSION}"
    if not list(tools.rglob("makensis.exe")):
        extract(nsis_zip, tools)
    compiler = next(tools.rglob("makensis.exe"))
    stage = Path(tempfile.mkdtemp(prefix="windows-", dir=cache))
    payload = stage / "payload"
    app = payload / "app"
    app.mkdir(parents=True)
    runtime = payload / "runtime"
    extract(runtime_zip, runtime)
    (runtime / "python314._pth").write_text("python314.zip\n.\n..\\app\n", encoding="utf-8")
    # Strict allowlist: no database, workspace, credentials, .git, caches or logs.
    source_paths = subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "ls-files", "--", "backend", "frontend", "content", "brand"],
        cwd=ROOT, text=True).splitlines()
    for relative in source_paths:
        source = ROOT / relative
        if source.is_symlink() or not source.is_file() or "__pycache__" in source.parts or source.suffix == ".pyc":
            continue
        target = app / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    extras = ["desktop/bootstrap.py", "scripts/backup_learner_data.py", "scripts/restore_learner_data.py",
              "docs/LEARNER_ACCESS.md", "docs/WINDOWS_INSTALL.md"]
    for relative in extras:
        target = app / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    for filename in ["dependencies.json", "probe_environment.py", "private-tools.json", "requirements-science.lock"]:
        shutil.copyfile(ROOT / "desktop" / filename, payload / filename)
    icon = ROOT / "desktop/assets/mbani-academy.ico"
    icon_manifest = json.loads((icon.parent / "icon-manifest.json").read_text(encoding="utf-8"))
    icon_source = ROOT / icon_manifest["source"]
    if (hashlib.sha256(icon.read_bytes()).hexdigest() != icon_manifest["ico"]["sha256"]
            or hashlib.sha256(icon_source.read_bytes()).hexdigest() != icon_manifest["source_sha256"]):
        raise ValueError("Windows icon or its locked MBANI source does not match the icon manifest.")
    shutil.copyfile(icon, payload / icon.name)
    branding = json.loads((icon.parent / "setup-brand-manifest.json").read_text(encoding="utf-8"))
    for item in branding["sources"]:
        if hashlib.sha256((ROOT / item["file"]).read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Setup artwork does not match its source manifest.")
    for item in branding["files"]:
        if hashlib.sha256((icon.parent / item["file"]).read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Setup artwork export hash does not match.")
    shutil.copyfile(icon.parent / "setup-wordmark.png", payload / "setup-wordmark.png")
    (payload / "README.txt").write_text(
        "MBANI Academy for Windows\n\nOpen MBANI Academy.exe. Keep its launcher open while learning.\n"
        "Python is included; no internet or separate Python setup is required for core learning.\n"
        "Progress is stored under %LOCALAPPDATA%\\MBANI Academy\\Learner, outside app files.\n"
        "To continue from an older copy, export its backup in Settings, then Restore in the launcher.\n"
        "This installer contains no learner data or cloud credentials. Optional Jupyter, spreadsheet\n"
        "and external model/framework tools are separate installations.\n"
        "See app\\docs\\WINDOWS_INSTALL.md for usage and limitations.\n", encoding="utf-8")
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(csc), "/nologo", "/target:winexe", "/platform:anycpu", "/optimize+",
                    "/win32icon:" + str(icon),
                    "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll", "/reference:System.Web.Extensions.dll",
                    "/out:" + str(payload / "MBANI Academy.exe"), str(ROOT / "desktop/Launcher.cs"), str(ROOT / "desktop/ToolEnvironment.cs")], check=True)
    subprocess.run([str(csc), "/nologo", "/target:winexe", "/platform:anycpu", "/optimize+", "/codepage:65001",
                    "/main:LearningTools",
                    "/win32icon:" + str(icon),
                    "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll", "/reference:System.Web.Extensions.dll", "/reference:System.Core.dll",
                    "/reference:System.IO.Compression.dll", "/reference:System.IO.Compression.FileSystem.dll",
                    "/out:" + str(payload / "MBANI Setup Check.exe"), str(ROOT / "desktop/DependencyCheck.cs"),
                    str(ROOT / "desktop/ManagedTools.cs"), str(ROOT / "desktop/ToolEnvironment.cs"),
                    str(ROOT / "desktop/SetupBrand.cs"), str(ROOT / "desktop/SetupDialogs.cs"),
                    str(ROOT / "desktop/ToolDiscovery.cs"), str(ROOT / "desktop/ToolSelection.cs"),
                    str(ROOT / "desktop/ToolLocations.cs"), str(ROOT / "desktop/InstallLocation.cs")], check=True)
    bootstrap = stage / "MBANI Setup Host.exe"
    common = ["DependencyCheck.cs", "ManagedTools.cs", "ToolEnvironment.cs", "SetupBrand.cs", "SetupDialogs.cs", "ToolDiscovery.cs", "ToolSelection.cs", "ToolLocations.cs", "SetupHost.cs", "InstallLocation.cs"]
    subprocess.run([str(csc), "/nologo", "/target:winexe", "/main:WindowsSetupProgram", "/platform:anycpu", "/optimize+", "/codepage:65001",
                    "/win32icon:" + str(icon), "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll",
                    "/reference:System.Web.Extensions.dll", "/reference:System.Core.dll", "/reference:System.IO.Compression.dll",
                    "/reference:System.IO.Compression.FileSystem.dll", "/out:" + str(bootstrap),
                    *[str(ROOT / "desktop" / name) for name in common]], check=True)
    for executable in ("MBANI Academy.exe", "MBANI Setup Check.exe"):
        (payload / (executable + ".config")).write_text(
            '<?xml version="1.0"?><configuration><startup><supportedRuntime version="v4.0" sku=".NETFramework,Version=v4.8"/></startup>'
            '<runtime><AppContextSwitchOverrides value="Switch.System.IO.UseLegacyPathHandling=false;Switch.System.IO.BlockLongPaths=false"/></runtime></configuration>', encoding="utf-8")
    shutil.copyfile(payload / "MBANI Setup Check.exe.config", bootstrap.with_suffix(".exe.config"))
    files = {p.relative_to(payload).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(payload.rglob("*")) if p.is_file()}
    manifest = {"product": "MBANI Academy", "version": VERSION, "platform": "windows-x64",
                "built_at_utc": datetime.now(UTC).isoformat(), "source_commit": subprocess.check_output(
                    ["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "working_tree_changes_included": True, "python": {"version": PYTHON_VERSION, "url": PYTHON_URL, "sha256": PYTHON_SHA256},
                "nsis": {"version": NSIS_VERSION, "url": NSIS_URL, "sha256": hashlib.sha256(nsis_zip.read_bytes()).hexdigest()},
                "learner_data_included": False, "cloud_credentials_included": False,
                "icon": icon_manifest, "setup_brand": branding, "files": files}
    (payload / "package-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    uninstall = stage / "uninstall-files.nsh"
    all_files = [p.relative_to(payload) for p in payload.rglob("*") if p.is_file()]
    install_list = stage / "install-files.nsh"
    install_lines = ['ClearErrors', 'FileOpen $9 "$INSTDIR\\install-progress.txt" w', 'IfErrors academy_extract_failed']
    last_parent = None
    for relative in sorted(all_files):
        if relative.parent != last_parent:
            folder = "$INSTDIR" if relative.parent == Path(".") else "$INSTDIR\\" + str(relative.parent)
            install_lines += ['ClearErrors', 'SetOutPath "' + folder + '"', 'IfErrors academy_extract_failed']
            last_parent = relative.parent
        install_lines.append('FileWrite $9 "' + str(relative) + '$\\r$\\n"')
        install_lines.append('ClearErrors')
        install_lines.append('File "/oname=' + relative.name + '" "' + str(payload / relative) + '"')
        install_lines.append('IfErrors academy_extract_failed')
    install_lines += ['FileClose $9', 'Delete "$INSTDIR\\install-progress.txt"', 'SetOutPath "$INSTDIR"',
                      'Goto academy_extract_done', 'academy_extract_failed:',
                      "System::Call 'kernel32::GetLastError() i .r0'", 'FileWrite $9 "FAILED $0 in $OUTDIR$\\r$\\n"',
                      'FileClose $9', 'SetErrorLevel 3', 'Abort', 'academy_extract_done:']
    install_list.write_text("\n".join(install_lines) + "\n", encoding="utf-8-sig")
    folders = sorted([p for p in payload.rglob("*") if p.is_dir()], key=lambda p: len(p.parts), reverse=True)
    lines = ['Delete "$INSTDIR\\' + str(p) + '"' for p in all_files]
    lines += ['RMDir "$INSTDIR\\' + str(p.relative_to(payload)) + '"' for p in folders if p != payload]
    uninstall.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    output.mkdir(parents=True, exist_ok=True)
    setup = output / f"MBANI-Academy-{VERSION}-Windows-x64-Setup.exe"
    candidate_setup = stage / setup.name
    subprocess.run([str(compiler), "/V2", f"/DVERSION={VERSION}", f"/DPAYLOAD={payload}",
                    f"/DAPP_ICON={icon}",
                    f"/DBRAND_ASSETS={icon.parent}",
                    f"/DBOOTSTRAP={bootstrap}", f"/DPAYLOAD_COUNT={len(all_files)}",
                    f"/DOUTPUT={candidate_setup}", f"/DDELETE_LIST={uninstall}", f"/DINSTALL_LIST={install_list}", str(ROOT / "desktop/installer.nsi")], check=True)
    shutil.copyfile(candidate_setup, output / (setup.name + ".new"))
    (output / (setup.name + ".new")).replace(setup)
    portable = output / f"MBANI-Academy-{VERSION}-Windows-x64-Portable.zip"
    with zipfile.ZipFile(portable, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(payload.rglob("*")):
            if path.is_file(): archive.write(path, "MBANI Academy/" + path.relative_to(payload).as_posix())
    result = {"setup": str(setup), "setup_bytes": setup.stat().st_size,
              "setup_sha256": hashlib.sha256(setup.read_bytes()).hexdigest(),
              "portable": str(portable), "portable_bytes": portable.stat().st_size,
              "payload": str(payload), "manifest": manifest}
    (output / "windows-build.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k != "manifest"}, indent=2))
    return setup


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/windows")
    build(parser.parse_args().output.resolve())
