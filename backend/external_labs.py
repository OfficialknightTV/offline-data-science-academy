"""Small versioned external teaching files; no learner state or execution."""
import io
import zipfile

MAX_BYTES = 2_000_000

def files(content, solutions=False):
    root = content / "external-labs" / "core-v1"
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Practice kit is unavailable.")
    items = []
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("Practice kit contains a symbolic link.")
        if not p.is_file() or p.suffix == ".pyc" or "__pycache__" in p.parts:
            continue
        name = p.relative_to(root).as_posix()
        if name.startswith("answers/") and not solutions:
            continue
        if root.resolve() not in p.resolve().parents:
            raise ValueError("Practice file escapes the kit.")
        items.append((name, p.read_bytes()))
    if not items or sum(len(data) for _, data in items) > MAX_BYTES:
        raise ValueError("Practice kit has an invalid size.")
    return items

def bundle(content, solutions=False):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files(content, solutions):
            info = zipfile.ZipInfo("MBANI-core-v1/" + name, date_time=(2026, 11, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return output.getvalue()
