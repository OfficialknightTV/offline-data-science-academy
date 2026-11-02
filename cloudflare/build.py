"""Bundle the existing Python backend and authored resources for Workers."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cloudflare" / ".build"
OUT.mkdir(exist_ok=True)
for source in (ROOT / "backend").glob("*.py"):
    target = OUT / "backend" / source.name
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(source, target)
shutil.copyfile(ROOT / "cloudflare" / "entry.py", OUT / "entry.py")
resources = {}
for folder in ("content", "frontend"):
    for path in sorted((ROOT / folder).rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            # Preserve locked SVG bytes, including original line endings.
            resources[path.relative_to(ROOT).as_posix()] = path.read_bytes().decode("utf-8")
(OUT / "resources.py").write_text("FILES = " + repr(resources) + "\n", encoding="utf-8")
print(f"Cloudflare bundle ready: {len(resources)} resources, shared Python backend.")
