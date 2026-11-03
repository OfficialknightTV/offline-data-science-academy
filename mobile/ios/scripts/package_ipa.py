"""Package an explicitly unsigned ARM64 iPhone app; never relabel a simulator ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import stat
import struct
import tempfile
import zipfile


ARM64 = 0x0100000C
LC_BUILD_VERSION = 0x32
LC_VERSION_MIN_IPHONEOS = 0x25
MACH_MAGICS = {b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe",
               b"\xfe\xed\xfa\xce", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",
               b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"}


def digest(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def _thin_macho(data: bytes) -> dict:
    if data[:4] not in {b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf"}:
        raise ValueError("Only 64-bit ARM64 Mach-O device binaries are supported.")
    endian = "<" if data[:4] == b"\xcf\xfa\xed\xfe" else ">"
    if len(data) < 32:
        raise ValueError("Truncated Mach-O header.")
    _, cpu, subtype, file_type, commands, command_bytes, _, _ = struct.unpack_from(endian + "8I", data)
    if cpu != ARM64:
        raise ValueError(f"Expected ARM64 device binary; CPU type was {cpu:#x}.")
    if commands > 4096 or command_bytes > len(data) - 32:
        raise ValueError("Invalid Mach-O load-command bounds.")
    position, end = 32, 32 + command_bytes
    platforms, legacy_ios = [], False
    for _ in range(commands):
        if position + 8 > end:
            raise ValueError("Truncated Mach-O load command.")
        command, size = struct.unpack_from(endian + "2I", data, position)
        if size < 8 or position + size > end:
            raise ValueError("Invalid Mach-O load-command size.")
        if command == LC_BUILD_VERSION:
            if size < 24:
                raise ValueError("Truncated Mach-O build-version command.")
            platform, _, _, tool_count = struct.unpack_from(endian + "4I", data, position + 8)
            if size < 24 + tool_count * 8:
                raise ValueError("Truncated Mach-O build tools.")
            platforms.append(platform)
        elif command == LC_VERSION_MIN_IPHONEOS:
            if size != 16:
                raise ValueError("Invalid minimum-iOS load command.")
            legacy_ios = True
        position += size
    if position != end:
        raise ValueError("Mach-O command count does not match its declared size.")
    # Apple's platform code 2 is physical iOS; 7 is iOS Simulator, including ARM64.
    if platforms and any(platform != 2 for platform in platforms):
        raise ValueError(f"Expected physical iPhoneOS platform 2; found {platforms} (7 is simulator).")
    if not platforms and not legacy_ios:
        raise ValueError("Mach-O has no verifiable iPhoneOS platform command.")
    return {"architecture": "arm64", "cpu_subtype": subtype, "file_type": file_type,
            "platform": "iPhoneOS", "platform_evidence": "LC_BUILD_VERSION" if platforms else "LC_VERSION_MIN_IPHONEOS"}


def inspect_macho(data: bytes) -> list[dict]:
    """Validate every fat slice, including its embedded header and platform."""
    magic = data[:4]
    fat = {b"\xca\xfe\xba\xbe": (">", False), b"\xbe\xba\xfe\xca": ("<", False),
           b"\xca\xfe\xba\xbf": (">", True), b"\xbf\xba\xfe\xca": ("<", True)}
    if magic not in fat:
        return [_thin_macho(data)]
    endian, is64 = fat[magic]
    if len(data) < 8:
        raise ValueError("Truncated fat Mach-O header.")
    count = struct.unpack_from(endian + "I", data, 4)[0]
    entry_size = 32 if is64 else 20
    table_end = 8 + count * entry_size
    if count < 1 or count > 64 or table_end > len(data):
        raise ValueError("Invalid fat Mach-O architecture table.")
    slices, regions = [], []
    for index in range(count):
        fields = struct.unpack_from(endian + ("IIQQII" if is64 else "5I"), data, 8 + index * entry_size)
        cpu, subtype, offset, size, alignment = fields[:5]
        if cpu != ARM64 or size < 32 or offset < table_end or offset + size > len(data) or alignment > 63:
            raise ValueError("Fat Mach-O contains an invalid or non-ARM64 slice.")
        if offset % (1 << alignment):
            raise ValueError("Fat Mach-O slice alignment is invalid.")
        if any(offset < other_end and other_start < offset + size for other_start, other_end in regions):
            raise ValueError("Fat Mach-O slices overlap.")
        regions.append((offset, offset + size))
        inspected = _thin_macho(data[offset:offset + size])
        if inspected["cpu_subtype"] != subtype:
            raise ValueError("Fat Mach-O slice subtype disagrees with its header.")
        slices.append(inspected)
    return slices


def app_entries(app: Path) -> list[Path]:
    """Walk without following directory links; reject every escaping link or special file."""
    result = [app]
    for directory, folders, files in os.walk(app, followlinks=False):
        for name in sorted(folders + files):
            path = Path(directory) / name
            relative = path.relative_to(app)
            if any(part in {".", ".."} or "\\" in part or any(ord(char) < 32 for char in part)
                   for part in relative.parts):
                raise ValueError(f"Unsafe app path: {relative}")
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                target = os.readlink(path)
                if "\\" in target or PurePosixPath(target).is_absolute():
                    raise ValueError(f"Unsafe app symlink: {relative}")
                try:
                    resolved = path.resolve(strict=True)
                except (OSError, RuntimeError) as error:
                    raise ValueError(f"Broken or cyclic app symlink: {relative}") from error
                if not resolved.is_relative_to(app):
                    raise ValueError(f"App symlink escapes the bundle: {relative}")
            elif not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise ValueError(f"Special files cannot be packaged: {relative}")
            result.append(path)
    return sorted(result, key=lambda path: path.relative_to(app).as_posix())


def validate_app(app: Path) -> tuple[dict, list[Path], list[dict]]:
    if app.is_symlink() or not app.is_dir() or app.suffix != ".app":
        raise ValueError("Input must be a compiled .app directory, without a symlink root.")
    app = app.resolve()
    entries = app_entries(app)
    info_path = app / "Info.plist"
    if info_path.is_symlink() or not info_path.is_file():
        raise ValueError("The app needs its own compiled Info.plist.")
    with info_path.open("rb") as stream:
        info = plistlib.load(stream)
    executable_name = info.get("CFBundleExecutable", "")
    if not isinstance(executable_name, str) or not executable_name or executable_name in {".", ".."} or any(
            char in executable_name for char in "/\\\x00"):
        raise ValueError("Invalid CFBundleExecutable.")
    if info.get("CFBundlePackageType") != "APPL" or not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", info.get("CFBundleIdentifier", "")):
        raise ValueError("Compiled application identity or package type is invalid.")
    if info.get("CFBundleSupportedPlatforms") != ["iPhoneOS"] or info.get("DTPlatformName") != "iphoneos":
        raise ValueError("A physical iPhoneOS build is required; simulator apps cannot become device IPAs.")
    if (app / "embedded.mobileprovision").exists():
        raise ValueError("This unsigned packager refuses a provisioned build; use Xcode signed export instead.")
    executable = app / executable_name
    if not executable.is_file() or executable.is_symlink():
        raise ValueError("The declared app executable is missing or is a symlink.")
    required_binaries = {executable}
    for path in entries:
        if path.is_symlink() or not path.is_dir() or path.suffix not in {".framework", ".appex"}:
            continue
        nested_plist = path / "Info.plist"
        if not nested_plist.is_file():
            raise ValueError(f"Embedded native bundle is missing Info.plist: {path.relative_to(app)}")
        with nested_plist.open("rb") as stream:
            nested_info = plistlib.load(stream)
        name = nested_info.get("CFBundleExecutable", "")
        if not isinstance(name, str) or not name or name in {".", ".."} or any(char in name for char in "/\\\x00"):
            raise ValueError(f"Invalid embedded CFBundleExecutable: {path.relative_to(app)}")
        binary = path / name
        if not binary.is_file():
            raise ValueError(f"Embedded executable missing: {path.relative_to(app)}")
        required_binaries.add(binary.resolve())
    binaries = []
    for path in entries:
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            magic = stream.read(4)
        required_binary = path in required_binaries or path.suffix in {".dylib", ".so"}
        if magic not in MACH_MAGICS:
            if required_binary:
                raise ValueError(f"Expected a compiled Mach-O executable: {path.relative_to(app)}")
            continue
        slices = inspect_macho(path.read_bytes())
        if path == executable and any(item["file_type"] != 2 for item in slices):
            raise ValueError("The main Mach-O binary must have executable file type.")
        if not path.stat().st_mode & 0o111:
            raise ValueError(f"Mach-O executable permissions are missing: {path.relative_to(app)}")
        binaries.append({"path": path.relative_to(app).as_posix(), "sha256": digest(path), "slices": slices})
    return info, entries, binaries


def package_ipa(app: Path, output: Path, report: Path | None = None, source_commit: str | None = None) -> dict:
    app = Path(app)
    if app.is_symlink():
        raise ValueError("The app root must not be a symlink.")
    app = app.resolve()
    output = Path(output).resolve()
    if output.suffix != ".ipa" or not output.stem.endswith("-unsigned"):
        raise ValueError("The output must be explicitly named *-unsigned.ipa.")
    if output.is_relative_to(app) or report is not None and Path(report).resolve().is_relative_to(app):
        raise ValueError("Output and report must be outside the app bundle.")
    if report is not None and Path(report).resolve() == output:
        raise ValueError("The report and IPA must use different paths.")
    info, entries, binaries = validate_app(app)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".mbani-ipa-", suffix=".tmp", delete=False) as temporary:
            temporary_name = temporary.name
        with zipfile.ZipFile(temporary_name, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            root = zipfile.ZipInfo("Payload/")
            root.create_system = 3
            root.external_attr = (stat.S_IFDIR | 0o755) << 16 | 0x10
            archive.writestr(root, b"")
            for path in entries:
                mode = path.lstat().st_mode
                name = (PurePosixPath("Payload") / app.name / path.relative_to(app).as_posix()).as_posix()
                if stat.S_ISDIR(mode):
                    name += "/"
                member = zipfile.ZipInfo(name)
                member.create_system = 3
                member.external_attr = (mode & 0xFFFF) << 16 | (0x10 if stat.S_ISDIR(mode) else 0)
                member.compress_type = zipfile.ZIP_DEFLATED
                if stat.S_ISLNK(mode):
                    archive.writestr(member, os.readlink(path).encode("utf-8"))
                elif stat.S_ISDIR(mode):
                    archive.writestr(member, b"")
                else:
                    with path.open("rb") as source, archive.open(member, "w", force_zip64=True) as destination:
                        while chunk := source.read(1024 * 1024):
                            destination.write(chunk)
        with zipfile.ZipFile(temporary_name) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"IPA archive CRC verification failed: {bad}")
        os.replace(temporary_name, output)
        temporary_name = None
    finally:
        if temporary_name is not None:
            Path(temporary_name).unlink(missing_ok=True)
    result = {"product": "MBANI Academy", "artifact": output.name,
              "artifact_kind": "unsigned physical-iPhone ARM64 IPA; Apple signing required before installation",
              "bytes": output.stat().st_size, "sha256": digest(output),
              "bundle_identifier": info["CFBundleIdentifier"],
              "version": info.get("CFBundleShortVersionString"), "build": info.get("CFBundleVersion"),
              "minimum_ios": info.get("MinimumOSVersion"), "platform": "iPhoneOS", "architecture": "arm64",
              "simulator_build": False, "device_install_tested": False,
              "signing": {"kind": "unsigned or ad-hoc build", "provisioning_profile_included": False,
                          "direct_install_supported": False, "requires_apple_signing_before_installation": True},
              "archive_crc_verified": True, "bundle_entries": len(entries), "mach_o_binaries": binaries}
    if source_commit:
        result["source_commit"] = source_commit
    if report is not None:
        report = Path(report).resolve()
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--source-commit")
    arguments = parser.parse_args()
    result = package_ipa(arguments.app, arguments.output, arguments.report, arguments.source_commit)
    print(json.dumps({key: value for key, value in result.items() if key != "mach_o_binaries"}, indent=2))


if __name__ == "__main__":
    main()
