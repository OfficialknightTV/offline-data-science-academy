"""Offline Jupyter discovery and safe template copying."""
import json
import contextlib
import io
from pathlib import Path
import shutil
import subprocess

from backend.config import CONTENT_DIR, LEARNER_WORKSPACE

TEMPLATES = {"starter-sales-analysis": CONTENT_DIR / "notebooks" / "starter_sales_analysis.ipynb"}


class NotebookAlreadyExistsError(FileExistsError):
    """The requested learner notebook already exists and must not be replaced."""


def validate_template_execution(template_id: str = "starter-sales-analysis") -> dict:
    """Parse and execute authored code cells offline from the Academy root."""
    template = TEMPLATES.get(template_id)
    if template is None or not template.is_file():
        raise ValueError("Notebook template not found.")
    document = json.loads(template.read_text(encoding="utf-8"))
    if document.get("nbformat", 0) < 4 or not isinstance(document.get("cells"), list):
        raise ValueError("Notebook template has an invalid notebook structure.")
    namespace = {"__name__": "__academy_notebook_validation__"}
    executed = 0
    with contextlib.redirect_stdout(io.StringIO()):
        for cell in document["cells"]:
            if cell.get("cell_type") != "code":
                continue
            source = "".join(cell.get("source", []))
            if source.strip():
                exec(compile(source, str(template), "exec"), namespace)
                executed += 1
    if executed < 2 or "sales" not in namespace or "revenue_by_region" not in namespace:
        raise ValueError("Notebook template did not execute its expected analysis cells.")
    return {"template_id": template_id, "code_cells": executed,
            "rows_loaded": len(namespace["sales"]),
            "regions": sorted(namespace["revenue_by_region"])}


def status() -> dict:
    executable = shutil.which("jupyter")
    return {"available": executable is not None, "executable": executable, "message": "Jupyter is available locally." if executable else "Jupyter is not installed. Notebook templates can still be created and opened after local Jupyter installation."}


def generate_notebook(template_id: str, workspace: Path = LEARNER_WORKSPACE) -> Path:
    template = TEMPLATES.get(template_id)
    if template is None or not template.is_file():
        raise ValueError("Notebook template not found.")
    # Parse before copying so malformed templates never enter learner workspaces.
    template_bytes = template.read_bytes()
    json.loads(template_bytes.decode("utf-8"))
    destination = workspace / "notebooks" / f"{template_id}.ipynb"
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents both accidental replacement and a race between
    # two requests. Learner notebooks are unrestricted Jupyter files, so their
    # contents must never be overwritten by the Academy.
    try:
        with destination.open("xb") as learner_copy:
            learner_copy.write(template_bytes)
    except FileExistsError as error:
        raise NotebookAlreadyExistsError(
            f"A learner notebook already exists at {destination}. It was not changed. "
            "Open that copy in Jupyter, or rename/move it yourself before creating a fresh template."
        ) from error
    return destination


def launch(workspace: Path = LEARNER_WORKSPACE) -> dict:
    """Start only the learner's locally installed Jupyter in Academy notebooks."""
    executable = shutil.which("jupyter")
    if executable is None:
        raise RuntimeError("Jupyter is not installed. Install it first with: python -m pip install jupyter")
    notebook_dir = workspace / "notebooks"
    notebook_dir.mkdir(parents=True, exist_ok=True)
    # A visible, separate console gives a beginner the local URL, startup
    # errors, and a reliable Ctrl+C shutdown path. Hiding Jupyter's output
    # made the learner guide's close/reopen instructions impossible to follow.
    process = subprocess.Popen(
        [executable, "notebook", f"--notebook-dir={notebook_dir}", "--ip=127.0.0.1"],
        creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
    )
    return {"pid": process.pid, "workspace": str(notebook_dir),
            "message": "Jupyter is starting in its own local command window. Open the displayed local URL, then press Ctrl+C in that Jupyter window when you are finished."}
