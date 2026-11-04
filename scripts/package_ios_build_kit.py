"""Package prepared iOS build inputs, excluding all desktop learner state."""
import hashlib
import argparse
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
IOS = ROOT / "mobile" / "ios"


def package(output_name="MBANI-Academy-2.4.1-iOS-Build-Kit.zip"):
    if Path(output_name).name != output_name or not output_name.startswith("MBANI-Academy-") or not output_name.endswith(".zip"):
        raise ValueError("Choose an MBANI-Academy ZIP filename inside outputs/ios.")
    generated = IOS / "Generated"
    manifest = json.loads((generated / "resources-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("learner_data_included") is not False or "runtime" not in manifest:
        raise ValueError("Prepare the verified iOS runtime and clean resources first.")
    for relative, digest in manifest["files"].items():
        path = (generated / relative).resolve()
        if generated.resolve() not in path.parents or path.is_symlink():
            raise ValueError("Unexpected resource manifest path.")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Prepared resource changed: {relative}")
    files = []
    for folder in ["App", "Assets.xcassets", "Tests", "python", "scripts", "Generated"]:
        for path in (IOS / folder).rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo"}:
                if path.is_symlink():
                    raise ValueError("Build kit cannot contain symlinks.")
                files.append(path)
    for name in ["project.yml", "requirements-runtime.json", "icon-manifest.json", "wordmark-manifest.json", "README.md"]:
        files.append(IOS / name)
    output = ROOT / "outputs" / "ios"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / output_name
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in sorted(files):
            bundle.write(path, "MBANI-Academy-iOS/" + path.relative_to(ROOT).as_posix())
        bundle.write(IOS / "README.md", "MBANI-Academy-iOS/README.md")
        bundle.write(ROOT / "CHANGELOG.md", "MBANI-Academy-iOS/CHANGELOG.md")
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise ValueError("The build kit failed archive integrity verification.")
    validation = json.loads((ROOT / "docs/IOS_PREPARATION_VALIDATION.json").read_text(encoding="utf-8"))
    hosted = validation.get("hosted_build", {})
    fingerprints = hosted.get("native_source_sha256", {})
    native_verified = hosted.get("conclusion") == "success" and bool(fingerprints) and all(
        hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == checksum
        for name, checksum in fingerprints.items())
    result = {"artifact": archive.name, "bytes": archive.stat().st_size,
              "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "files": len(files) + 2,
              "kind": "staged iOS source and runtime build kit; not an installable IPA",
              "native_build_verified": native_verified,
              "hosted_tested_source_commit": hosted.get("source_commit") if native_verified else None,
              "signing_included": False, "learner_data_included": False}
    (output / "build-kit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", default="MBANI-Academy-2.4.1-iOS-Build-Kit.zip")
    package(parser.parse_args().output_name)
