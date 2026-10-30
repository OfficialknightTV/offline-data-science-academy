"""Public, owner-authorized creator record, separate from private learner records."""
import base64
from datetime import datetime
import hashlib
from html import escape
import json
from string import Template

from backend.cloud_snapshot import canonical
from backend.config import FRONTEND_DIR


def _file(name, resources=None):
    return resources["frontend/" + name] if resources is not None else (FRONTEND_DIR / name).read_bytes().decode("utf-8")


def registered(resources=None):
    record = json.loads(_file("certificates/creator-record.json", resources))
    payload = record["certificate"]
    if (payload.get("format") != "mbani-creator-record-v1" or payload.get("issuer") != "MBANI"
            or hashlib.sha256(canonical(payload)).hexdigest() != record.get("digest")):
        raise ValueError("The creator registry record failed its integrity check.")
    return record


def _data_url(name, resources=None):
    return "data:image/svg+xml;base64," + base64.b64encode(_file(name, resources).encode("utf-8")).decode("ascii")


def document(resources=None, verification=False):
    record = registered(resources)
    item = record["certificate"]
    creations = "".join(f'<li><strong>{escape(creation["name"])}</strong><span>{escape(creation["description"])}</span></li>' for creation in item["creations"])
    values = {"name": escape(item["learner_name"]), "email": escape(item["email"]),
        "id": escape(item["id"]), "date": datetime.fromisoformat(item["issued_at"]).strftime("%d %B %Y"),
        "digest": escape(record["digest"]), "creations": creations,
        "wordmark": _data_url("assets/mbani-parent.svg", resources),
        "icon": _data_url("assets/mbani-icon.svg", resources),
        "qr": _data_url("certificates/creator-verification.svg", resources),
        "style": _file("creator-certificate.css", resources), "count": str(len(item["creations"])),
        "verification_url": escape(item["verification_url"], quote=True)}
    template = "creator-verification.html" if verification else "creator-certificate.html"
    return Template(_file(template, resources)).substitute(values)


def public_response(path, resources=None):
    """Only the one explicitly published creator record is public."""
    record = registered(resources)
    base = "/verify/" + record["certificate"]["id"]
    if path.rstrip("/") == base:
        return 200, "text/html; charset=utf-8", document(resources, verification=True)
    if path == base + "/record.json":
        return 200, "application/json; charset=utf-8", json.dumps(record, ensure_ascii=False, indent=2)
    return 404, "text/plain; charset=utf-8", "Certificate record not found."
