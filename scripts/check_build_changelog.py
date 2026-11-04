"""Require a dated changelog entry for the exact iOS build being packaged."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
project = (ROOT / "mobile/ios/project.yml").read_text(encoding="utf-8")
version = re.search(r'MARKETING_VERSION:\s*"([^"]+)"', project).group(1)
build = re.search(r'CURRENT_PROJECT_VERSION:\s*"(\d+)"', project).group(1)
changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
heading = rf"^## \[iOS {re.escape(version)} build {build}\] - \d{{4}}-\d{{2}}-\d{{2}}$"
if not re.search(heading, changelog, flags=re.MULTILINE):
    raise SystemExit(f"Add a dated CHANGELOG.md entry for iOS {version} build {build} before building.")
print(f"Changelog found for iOS {version} build {build}.")
