"""Render a print-ready A4 certificate using the browser's local PDF engine."""
from datetime import datetime
from html import escape
from string import Template

from backend.config import FRONTEND_DIR
from backend.certificate_verification import verification_url, qr_data_url, PUBLIC_ORIGIN
from urllib.parse import quote


def render(record=None, kind="course", title=None):
    preview = record is None
    payload = record["certificate"] if record else {"kind": kind, "title": title or ("Python Programming" if kind == "course" else "Data Analytics" if kind == "path" else "MBANI Data Academy"),
        "learner_name": "LEARNER NAME", "id": "DESIGN PREVIEW - NOT ISSUED", "issued_at": None, "content_hash": ""}
    if payload["kind"] not in {"course", "path", "academy"}:
        raise ValueError("Unknown certificate type.")
    evidence = payload.get("evidence", {})
    metrics = [f"{len(evidence.get('lessons', []))} lessons", f"{len(evidence.get('exercises', []))} required practice tasks"]
    if evidence.get("assessments"):
        metrics.append(f"{len(evidence['assessments'])} checkpoints")
    if payload["kind"] == "academy":
        metrics += [f"{len(evidence.get('projects', []))} project submissions", f"{len(evidence.get('capstones', []))} capstone submissions"]
    if payload.get("format") == "mbani-completion-certificate-v2":
        reviews = evidence.get("capstone_reviews", [])
        if reviews:
            metrics.append("Written review: " + ("self-attested" if any(r["self_attested"] for r in reviews) else "recorded reviewer"))
        metrics.append("Course completion; professional competence not independently certified")
    values = {"name": payload["learner_name"], "title": payload["title"],
        "kind": "ACADEMY COMPLETION" if payload["kind"] == "academy" else "COURSE COMPLETION",
        "date": datetime.fromisoformat(payload["issued_at"]).strftime("%d %B %Y") if payload["issued_at"] else "Not issued",
        "id": payload["id"], "summary": "Completion requirements are checked before issuance." if preview else " / ".join(metrics),
        "digest": "A unique record and integrity digest are assigned when earned." if preview else record["digest"],
        "version": "Preview" if preview else payload["content_hash"][:12],
        "watermark": "DESIGN PREVIEW" if preview else "", "preview_class": "preview" if preview else "issued"}
    url = verification_url() if preview else payload.get("verification_url") or PUBLIC_ORIGIN + "/api/certificates/" + quote(payload["id"], safe="")
    values.update(qr_src=qr_data_url(url), verification_url=url, verification_label="Design preview - not issued" if preview else "Scan to verify this certificate" if payload.get("verification_url") else "Saved record - owner sign-in required")
    values["name_size"] = "compact-name" if len(payload["learner_name"]) > 65 else "medium-name" if len(payload["learner_name"]) > 35 else ""
    template = Template((FRONTEND_DIR / "certificate.html").read_text(encoding="utf-8"))
    return template.substitute({key: escape(str(value), quote=True) for key,value in values.items()})
