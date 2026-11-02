"""Versioned, bundled applied cases. Downloads never award learning evidence."""
import base64
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

MAX_FILES = 160
MAX_BYTES = 2_000_000


def catalog(content):
    source = content / "case-packs/catalog.json"
    if not source.exists():
        return []
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("packs"), list):
        raise ValueError("Invalid applied-case catalogue.")
    return data["packs"]


def release(content):
    source = content / "case-packs/catalog.json"
    return json.loads(source.read_text(encoding="utf-8")).get("release") if source.exists() else None


def definition(content, pack_id):
    return next((p for p in catalog(content) if p["id"] == pack_id), None)


def _asset(content, pack, name):
    if not isinstance(name, str) or "\\" in name or name.startswith("/") or ":" in name or any(part in {"", ".", ".."} for part in name.split("/")):
        raise ValueError("Invalid case asset.")
    root = (content / "case-packs" / pack["id"]).resolve()
    path = (root / name).resolve()
    if root not in path.parents or not path.is_file():
        raise ValueError("Case asset is missing or outside its pack.")
    if path.stat().st_size > MAX_BYTES * 2:
        raise ValueError("Case asset exceeds the encoded size limit.")
    data = path.read_bytes()
    logical = name
    if name.endswith(".b64"):
        data = base64.b64decode(data, validate=True)
        logical = name[:-4]
    if len(data) > MAX_BYTES:
        raise ValueError("Case asset exceeds the download limit.")
    return logical, data


def _names(pack, solutions=True):
    files = pack.get("starter_files", []) + (pack.get("solution_files", []) if solutions else [])
    if not files or len(files) > MAX_FILES or len(files) != len(set(files)):
        raise ValueError("Case filenames must be bounded and unique.")
    logical = [name[:-4] if name.endswith(".b64") else name for name in files]
    if len(logical) != len({name.casefold() for name in logical}):
        raise ValueError("Decoded case filenames must be unique.")
    return files


def validate(content):
    packs = catalog(content)
    identifiers = set()
    lessons = {x["id"] for x in json.loads((content / "curriculum/curriculum.json").read_text(encoding="utf-8"))["lessons"]}
    projects = {x["id"] for x in json.loads((content / "projects/catalog.json").read_text(encoding="utf-8"))["projects"]}
    for pack in packs:
        if not re.fullmatch(r"[a-z0-9-]{1,70}", pack.get("id", "")) or pack["id"] in identifiers:
            raise ValueError("Case identifiers must be stable and unique.")
        identifiers.add(pack["id"])
        if not pack.get("version") or not pack.get("title") or not pack.get("summary"):
            raise ValueError("A case needs a version, title and summary.")
        if not set(pack.get("lesson_ids", [])) <= lessons or not set(pack.get("project_ids", [])) <= projects:
            raise ValueError("A case references an unknown lesson or project.")
        stages = pack.get("stages", [])
        if [s.get("id") for s in stages] != ["worked", "guided", "independent", "difficult"]:
            raise ValueError("Cases require worked, guided, independent and difficult stages.")
        if any(not s.get("task") or len(s.get("hints", [])) < 3 or not s.get("deliverables") for s in stages):
            raise ValueError("Case stages need a task, deliverables and staged hints.")
        files = pack.get("starter_files", []) + pack.get("solution_files", [])
        if len(files) != len(set(files)) or not files or len(files) > MAX_FILES:
            raise ValueError("Case files must be explicit, bounded and unique.")
        total = 0
        logical_names = set()
        for name in files:
            logical, data = _asset(content, pack, name)
            if logical in logical_names:
                raise ValueError("Decoded case filenames must be unique.")
            logical_names.add(logical)
            total += len(data)
        if total > MAX_BYTES:
            raise ValueError("Case pack exceeds the bundled size limit.")
    return packs


def listing(content, course=None):
    return [{k: p[k] for k in ("id", "version", "title", "summary", "course_ids", "lesson_ids")} for p in catalog(content)
            if not course or course in p["course_ids"]]


def detail(content, pack_id):
    pack = definition(content, pack_id)
    if pack is None:
        return None
    _names(pack)
    result = {k: v for k, v in pack.items() if k not in {"starter_files", "solution_files"}}
    result["files"] = []
    total = 0
    for kind in ("starter", "solution"):
        for name in pack.get(kind + "_files", []):
            logical, data = _asset(content, pack, name)
            total += len(data)
            if total > MAX_BYTES:
                raise ValueError("Case pack exceeds the download limit.")
            result["files"].append({"path": logical, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "kind": kind})
    return result


def bundle(content, pack_id, solutions=False):
    pack = definition(content, pack_id)
    if pack is None:
        raise LookupError("Case pack not found.")
    files = _names(pack, solutions)
    if len(files) > MAX_FILES:
        raise ValueError("Too many case files.")
    stream = io.BytesIO()
    total = 0
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            logical, data = _asset(content, pack, name)
            total += len(data)
            if total > MAX_BYTES:
                raise ValueError("Case pack exceeds the download limit.")
            info = zipfile.ZipInfo(pack_id + "/" + logical, date_time=(2026, 10, 31, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return stream.getvalue()
