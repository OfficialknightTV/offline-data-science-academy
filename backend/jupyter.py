"""Offline Jupyter discovery and safe template copying."""
import json
import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from backend.config import CONTENT_DIR, DATA_ROOT, LEARNER_WORKSPACE

TEMPLATES = {"starter-sales-analysis": CONTENT_DIR / "notebooks" / "starter_sales_analysis.ipynb"}
SELECTED_PYTHON_ENV = "ACADEMY_LAB_PYTHON"
PRIVATE_TOOLS_ENV = "ACADEMY_TOOLS_ROOT"
PROBE_TIMEOUT_SECONDS = 10
_NOTEBOOK_PROBE = """import json, sys
import notebook
import ipykernel
import ipykernel_launcher
print(json.dumps({'executable': sys.executable,
    'notebook_version': str(getattr(notebook, '__version__', 'unknown')),
    'ipykernel_version': str(getattr(ipykernel, '__version__', 'unknown'))}))
"""


class NotebookAlreadyExistsError(FileExistsError):
    """The requested learner notebook already exists and must not be replaced."""


class NotebookDatasetConflictError(NotebookAlreadyExistsError):
    """An existing learner data file cannot be silently replaced by a template."""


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


def _python_environment() -> dict:
    """Use installed packages in the selected interpreter, not PYTHONPATH hooks."""
    environment = os.environ.copy()
    environment.pop("PYTHONHOME", None)
    environment.pop("PYTHONPATH", None)
    environment["PYTHONNOUSERSITE"] = "0" if environment.get("ACADEMY_REUSE_USER_SITE") == "1" else "1"
    tools = environment.get(PRIVATE_TOOLS_ENV)
    if tools and Path(tools).is_absolute():
        root = Path(tools)
        for key in list(environment):
            if key.startswith(("JUPYTER", "IPYTHON")) or key == "MPLCONFIGDIR":
                environment.pop(key)
        environment.update({
            "JUPYTER_CONFIG_DIR": str(root / "config" / "jupyter"),
            "JUPYTER_DATA_DIR": str(root / "data" / "jupyter"),
            "JUPYTER_RUNTIME_DIR": str(root / "runtime" / "jupyter"),
            "JUPYTER_PREFER_ENV_PATH": "1",
            "IPYTHONDIR": str(root / "config" / "ipython"),
            "MPLCONFIGDIR": str(root / "config" / "matplotlib"),
        })
    return environment


def _selected_python_status(selected: str) -> dict:
    result = {"available": False, "executable": selected or None,
              "python_executable": selected or None, "source": "selected-python", "state": "missing"}
    executable = Path(selected) if selected else None
    if executable is None or not executable.is_absolute() or not executable.is_file():
        return {**result, "message": "The selected learning Python could not be found. Recheck the selected environment in setup; another Python will not be used automatically."}
    try:
        probe = subprocess.run(
            [selected, "-c", _NOTEBOOK_PROBE], stdin=subprocess.DEVNULL, capture_output=True, text=True,
            timeout=PROBE_TIMEOUT_SECONDS, cwd=str(executable.parent), env=_python_environment(),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        return {**result, "state": "broken", "message": "Notebook checking timed out in the selected learning Python. Recheck that environment before launching."}
    except OSError as error:
        return {**result, "state": "broken", "message": f"The selected learning Python could not be started: {str(error)[:200]}"}
    if probe.returncode != 0:
        lines = str(probe.stderr or probe.stdout or "Notebook import failed").strip().splitlines()
        detail = (lines[-1] if lines else "Notebook import failed")[:200]
        missing_module = any(f"No module named '{name}'" in detail or f'No module named "{name}"' in detail
                             for name in ("notebook", "ipykernel", "ipykernel_launcher"))
        return {**result, "state": "missing" if missing_module else "broken",
                "message": "Notebook or its Python kernel is unavailable in the selected learning Python. Prepare that environment in setup, then recheck. " + detail}
    try:
        if len(probe.stdout) > 10_000:
            raise ValueError("Unexpectedly large probe response")
        found = json.loads(probe.stdout)
        actual = found["executable"]
        version = found["notebook_version"]
        kernel_version = found["ipykernel_version"]
        if (not isinstance(actual, str) or not isinstance(version, str) or not isinstance(kernel_version, str)
                or os.path.normcase(str(Path(actual).resolve())) != os.path.normcase(str(executable.resolve()))):
            raise ValueError("The probe did not confirm the selected interpreter")
    except (ValueError, KeyError, TypeError, OSError):
        return {**result, "state": "broken", "message": "Notebook checking did not confirm the selected learning Python. Recheck that environment before launching."}
    return {**result, "available": True, "state": "ready", "notebook_version": version,
            "ipykernel_version": kernel_version,
            "message": f"Notebook {version} and Python kernel {kernel_version} are available in the selected learning Python."}


def status() -> dict:
    selected = os.environ.get(SELECTED_PYTHON_ENV)
    if selected is not None:
        return _selected_python_status(selected)
    executable = shutil.which("jupyter")
    return {"available": executable is not None, "executable": executable, "source": "path",
            "message": "Jupyter is available locally." if executable else "Jupyter is not installed. Notebook templates can still be created and opened after local Jupyter installation."}


def _stage_starter_data(notebook_dir: Path) -> None:
    """Keep the authored relative CSV path usable when app/data roots differ.

    The raw CSV and its provenance README accompany the learner notebook. An
    identical previous copy can be reused; any differing learner file is kept
    and reported as a recoverable conflict before creating the notebook.
    """
    relative_dir = Path("content/datasets/sales")
    copies = []
    for name in ("starter_sales.csv", "README.md"):
        source = CONTENT_DIR / "datasets" / "sales" / name
        if not source.is_file():
            raise ValueError("The starter notebook's local dataset or source note is unavailable.")
        body = source.read_bytes()
        target = notebook_dir / relative_dir / name
        if notebook_dir.resolve() not in target.resolve().parents:
            raise NotebookDatasetConflictError("The learner dataset path leaves the notebook folder. Existing files were not changed.")
        if target.exists():
            if not target.is_file() or target.read_bytes() != body:
                raise NotebookDatasetConflictError(
                    f"A different learner file already exists at {target}. It was not changed. "
                    "Keep that file and move or rename it yourself before generating this starter notebook."
                )
        copies.append((target, body))
    for target, body in copies:
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("xb") as output:
                output.write(body)
        except FileExistsError as error:
            # Another creation request may have staged the same exact file.
            if not target.is_file() or target.read_bytes() != body:
                raise NotebookDatasetConflictError("The starter dataset changed during creation. Existing learner files were not overwritten.") from error


def _selected_kernel_environment(selected: str) -> dict:
    """Bind this Notebook child's default and python3 kernels to its interpreter.

    The python3 alias matters because existing notebooks, including the shipped
    starter, already name that kernel explicitly. JUPYTER_PATH puts these private
    specs first without registering a global kernel or changing notebook files.
    """
    environment = _python_environment()
    base = DATA_ROOT / ".jupyter"
    spec = {"argv": [selected, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "Python (MBANI selected environment)", "language": "python"}
    body = json.dumps(spec, indent=2).encode("utf-8")
    try:
        if DATA_ROOT.resolve() not in base.resolve().parents:
            raise RuntimeError("The Academy's private notebook configuration leaves its learner folder.")
        for name in ("mbani-academy", "python3"):
            folder = base / "kernels" / name
            target = folder / "kernel.json"
            if base.resolve() not in target.resolve().parents:
                raise RuntimeError("The Academy's private kernel path leaves its configuration folder.")
            folder.mkdir(parents=True, exist_ok=True)
            if target.is_file() and target.read_bytes() == body:
                continue
            descriptor, temporary_name = tempfile.mkstemp(prefix=".kernel-", suffix=".json", dir=folder)
            temporary = Path(temporary_name)
            try:
                with os.fdopen(descriptor, "wb") as output:
                    output.write(body)
                temporary.replace(target)
            finally:
                if temporary.exists():
                    temporary.unlink()
    except OSError as error:
        raise RuntimeError("The Academy could not prepare its private notebook kernel. Existing global kernels and learner notebooks were not changed.") from error
    previous = environment.get("JUPYTER_PATH")
    environment["JUPYTER_PATH"] = str(base.resolve()) + (os.pathsep + previous if previous else "")
    return environment


def generate_notebook(template_id: str, workspace: Path = LEARNER_WORKSPACE) -> Path:
    template = TEMPLATES.get(template_id)
    if template is None or not template.is_file():
        raise ValueError("Notebook template not found.")
    # Parse before copying so malformed templates never enter learner workspaces.
    template_bytes = template.read_bytes()
    json.loads(template_bytes.decode("utf-8"))
    destination = workspace / "notebooks" / f"{template_id}.ipynb"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise NotebookAlreadyExistsError(
            f"A learner notebook already exists at {destination}. It was not changed. "
            "Open that copy in Jupyter, or rename/move it yourself before creating a fresh template."
        )
    if template_id == "starter-sales-analysis":
        _stage_starter_data(destination.parent)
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
    readiness = status()
    if not readiness["available"]:
        raise RuntimeError(readiness["message"])
    executable = readiness["executable"]
    notebook_dir = workspace / "notebooks"
    notebook_dir.mkdir(parents=True, exist_ok=True)
    # A visible, separate console gives a beginner the local URL, startup
    # errors, and a reliable Ctrl+C shutdown path. Hiding Jupyter's output
    # made the learner guide's close/reopen instructions impossible to follow.
    command = ([executable, "-m", "notebook"] if readiness["source"] == "selected-python"
               else [executable, "notebook"])
    command += [f"--notebook-dir={notebook_dir}", "--ip=127.0.0.1"]
    options = {"creationflags": getattr(subprocess, "CREATE_NEW_CONSOLE", 0), "cwd": str(notebook_dir)}
    if readiness["source"] == "selected-python":
        options["env"] = _selected_kernel_environment(executable)
        command.append("--MappingKernelManager.default_kernel_name=mbani-academy")
    process = subprocess.Popen(command, **options)
    return {"pid": process.pid, "workspace": str(notebook_dir),
            "python_executable": readiness.get("python_executable"),
            "message": "Jupyter is starting in its own local command window. Open the displayed local URL, then press Ctrl+C in that Jupyter window when you are finished."}
