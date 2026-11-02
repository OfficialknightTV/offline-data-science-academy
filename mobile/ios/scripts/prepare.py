"""Stage an iOS app without learner data; optionally fetch its pinned build runtime."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

IOS_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = IOS_ROOT.parents[1]
RESOURCE_ROOTS = {"backend", "frontend", "content", "brand"}
EXTRA_RESOURCES = ("scripts/__init__.py", "scripts/restore_learner_data.py")
FORBIDDEN_PARTS = {"database", "workspace", "backups", "__pycache__", ".git", ".venv", "node_modules"}
FORBIDDEN_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".pyc", ".pyo", ".pem", ".key", ".p12", ".mobileprovision"}


def digest(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def allowed_resource(relative: str) -> bool:
    path = PurePosixPath(relative)
    return bool(path.parts and path.parts[0] in RESOURCE_ROOTS
                and not path.is_absolute() and ".." not in path.parts
                and not (FORBIDDEN_PARTS & set(path.parts))
                and path.suffix.lower() not in FORBIDDEN_SUFFIXES
                and not any(part.startswith(".env") for part in path.parts))


def tracked_resources(repository: Path) -> list[str]:
    # Git's explicit allowlist prevents forgotten local uploads/configs being shipped.
    output = subprocess.check_output(
        ["git", "-c", f"safe.directory={repository.as_posix()}", "ls-files", "-z", "--", *sorted(RESOURCE_ROOTS)],
        cwd=repository)
    return sorted(name for name in output.decode("utf-8").split("\0") if allowed_resource(name))


def stage_resources(repository: Path, ios_root: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Stage destination must be new: {output}")
    app = output / "app"
    app.mkdir(parents=True)
    for relative in tracked_resources(repository):
        source = repository / relative
        if source.is_symlink():
            raise ValueError(f"Resource symlinks are not allowed: {relative}")
        if not source.is_file():
            raise FileNotFoundError(f"Tracked resource missing: {relative}")
        destination = app / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    for source, relative in [(ios_root / "python/academy_ios.py", "academy_ios.py"),
                             (ios_root / "App/academy-ios.js", "frontend/academy-ios.js"),
                             *[(repository / name, name) for name in EXTRA_RESOURCES]]:
        if source.is_symlink() or not source.is_file():
            raise FileNotFoundError(f"Missing iOS source: {source}")
        destination = app / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    assets = ios_root / "Assets.xcassets"
    if not assets.is_dir() or any(item.is_symlink() for item in assets.rglob("*")):
        raise ValueError("The reviewed iOS app icon assets are required without symlinks.")
    shutil.copytree(assets, output / "Assets.xcassets")
    files = {item.relative_to(output).as_posix(): digest(item)
             for item in sorted(output.rglob("*")) if item.is_file()}
    result = {"product": "MBANI Academy", "platform": "ios", "learner_data_included": False,
              "cloud_credentials_included": False, "files": files}
    (output / "resources-manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def verified_archive(archive: Path, lock: dict, download: bool) -> Path:
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.is_file():
        if not download:
            raise FileNotFoundError("Runtime is not cached. Use --download-runtime on a build machine once.")
        temporary = archive.with_suffix(archive.suffix + ".part")
        print(f"Downloading pinned build dependency: {lock['asset']}", flush=True)
        with urllib.request.urlopen(lock["url"], timeout=60) as source, temporary.open("wb") as target:
            shutil.copyfileobj(source, target)
        temporary.replace(archive)
    if archive.stat().st_size != lock["bytes"] or digest(archive) != lock["sha256"]:
        raise ValueError("Python runtime checksum/size mismatch; no runtime was staged.")
    return archive


def extract_runtime(archive: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as source:
        members = []
        for item in source.getmembers():
            path = PurePosixPath(item.name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Unsafe runtime archive member: {item.name}")
            if not path.parts or path.parts[0] != "Python.xcframework":
                continue  # Upstream's developer testbed is not an app dependency.
            if item.issym() and path.name == "libpython3.13.dylib" and item.linkname == "../Python.framework/Python":
                continue  # Developer link only; never embedded, and unnecessary for XCFramework linking.
            if item.issym() or item.islnk() or not (item.isfile() or item.isdir()):
                raise ValueError(f"Unsafe runtime archive member: {item.name}")
            members.append(item)
        source.extractall(output, members=members, filter="data")
    framework = output / "Python.xcframework"
    for required in ["Info.plist", "build/utils.sh", "ios-arm64/Python.framework/Python",
                     "ios-arm64_x86_64-simulator/Python.framework/Python", "lib/python3.13/encodings/__init__.py"]:
        if not (framework / required).is_file():
            raise ValueError(f"The pinned archive is missing Python.xcframework/{required}.")


def prepare(output: Path, runtime_archive: Path | None = None, download_runtime: bool = False) -> dict:
    output = output.resolve()
    # Refuse arbitrary replacement and keep prior stage recoverable until staging succeeds.
    if output != (IOS_ROOT / "Generated").resolve():
        raise ValueError("The generated destination must be mobile/ios/Generated.")
    with tempfile.TemporaryDirectory(prefix="ios-stage-", dir=IOS_ROOT) as temporary:
        stage = Path(temporary) / "Generated"
        result = stage_resources(REPOSITORY, IOS_ROOT, stage)
        if runtime_archive or download_runtime:
            lock = json.loads((IOS_ROOT / "requirements-runtime.json").read_text(encoding="utf-8"))
            archive = runtime_archive or REPOSITORY / ".desktop-build/ios-runtime" / lock["asset"]
            extract_runtime(verified_archive(archive, lock, download_runtime), stage / "Vendor")
            result["runtime"] = {"release": lock["release"], "sha256": lock["sha256"]}
            (stage / "resources-manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        previous = IOS_ROOT / "Generated.previous"
        if previous.exists():
            # This is only a known generated staging folder, never learner state.
            if previous.resolve().parent != IOS_ROOT.resolve():
                raise ValueError("Unexpected previous-stage location.")
            shutil.rmtree(previous)
        if output.exists():
            output.rename(previous)
        stage.rename(output)
    print(json.dumps({"stage": str(output), "resource_files": len(result["files"]),
                      "runtime_staged": "runtime" in result, "learner_data_included": False}, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-runtime", action="store_true", help="Developer preparation only; verify the locked download.")
    parser.add_argument("--runtime-archive", type=Path, help="Use an already downloaded archive, verifying its locked hash.")
    args = parser.parse_args()
    prepare(IOS_ROOT / "Generated", args.runtime_archive, args.download_runtime)
