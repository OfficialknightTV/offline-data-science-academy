"""Installed Jupyter uses the chosen environment and portable learner inputs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from backend import jupyter


class InstalledJupyterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.python = self.root / "learning Python α" / "python.exe"
        self.python.parent.mkdir()
        self.python.write_bytes(b"probe target is never executed in mocked checks")
        self.environment = mock.patch.dict(os.environ)
        self.environment.start()
        os.environ.pop(jupyter.SELECTED_PYTHON_ENV, None)
        self.data_root = self.root / "private learner data"
        self.data_patch = mock.patch.object(jupyter, "DATA_ROOT", self.data_root)
        self.data_patch.start()

    def tearDown(self):
        self.environment.stop()
        self.data_patch.stop()
        self.temp.cleanup()

    def ready_probe(self, executable=None):
        return subprocess.CompletedProcess([], 0, json.dumps({
            "executable": str(executable or self.python), "notebook_version": "7.test",
            "ipykernel_version": "6.test"}), "")

    def select(self):
        os.environ[jupyter.SELECTED_PYTHON_ENV] = str(self.python)

    def test_selected_interpreter_is_probed_for_notebook_with_a_timeout(self):
        self.select()
        with mock.patch.object(jupyter.subprocess, "run", return_value=self.ready_probe()) as probe, \
                mock.patch.object(jupyter.shutil, "which") as path_lookup:
            result = jupyter.status()
        self.assertTrue(result["available"])
        self.assertEqual(result["notebook_version"], "7.test")
        self.assertEqual(result["python_executable"], str(self.python))
        self.assertEqual(probe.call_args.args[0][:2], [str(self.python), "-c"])
        self.assertIn("import notebook", probe.call_args.args[0][2])
        self.assertIn("import ipykernel", probe.call_args.args[0][2])
        self.assertEqual(probe.call_args.kwargs["timeout"], jupyter.PROBE_TIMEOUT_SECONDS)
        self.assertEqual(probe.call_args.kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual(probe.call_args.kwargs["cwd"], str(self.python.parent))
        path_lookup.assert_not_called()
        self.assertFalse((self.data_root / ".jupyter").exists())

    def test_missing_selected_interpreter_never_uses_another_jupyter(self):
        os.environ[jupyter.SELECTED_PYTHON_ENV] = str(self.root / "missing.exe")
        with mock.patch.object(jupyter.shutil, "which", return_value="another-jupyter.exe") as lookup, \
                mock.patch.object(jupyter.subprocess, "run") as probe, \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            self.assertFalse(jupyter.status()["available"])
            with self.assertRaises(RuntimeError):
                jupyter.launch(self.root / "workspace")
        lookup.assert_not_called(); probe.assert_not_called(); launch.assert_not_called()

    def test_empty_explicit_selection_does_not_silently_use_path(self):
        os.environ[jupyter.SELECTED_PYTHON_ENV] = ""
        with mock.patch.object(jupyter.shutil, "which") as lookup:
            self.assertFalse(jupyter.status()["available"])
        lookup.assert_not_called()

    def test_missing_notebook_and_broken_import_are_distinguished(self):
        self.select()
        for detail, state in [("ModuleNotFoundError: No module named 'notebook'", "missing"),
                              ("ModuleNotFoundError: No module named 'ipykernel'", "missing"),
                              ("ImportError: DLL load failed while importing a dependency", "broken")]:
            with self.subTest(state=state), mock.patch.object(jupyter.subprocess, "run",
                    return_value=subprocess.CompletedProcess([], 1, "", detail)), \
                    mock.patch.object(jupyter.shutil, "which") as lookup:
                result = jupyter.status()
                self.assertFalse(result["available"])
                self.assertEqual(result["state"], state)
                self.assertIn(detail, result["message"])
                lookup.assert_not_called()

    def test_probe_timeout_and_invalid_output_do_not_claim_readiness(self):
        self.select()
        failures = [subprocess.TimeoutExpired("python", 10),
                    subprocess.CompletedProcess([], 0, "not JSON", ""),
                    self.ready_probe(self.root / "a different Python.exe")]
        for failure in failures:
            with self.subTest(failure=str(failure)), mock.patch.object(jupyter.subprocess, "run") as probe:
                if isinstance(failure, Exception):
                    probe.side_effect = failure
                else:
                    probe.return_value = failure
                self.assertFalse(jupyter.status()["available"])

    def test_failed_probe_without_useful_error_text_is_still_unavailable(self):
        self.select()
        with mock.patch.object(jupyter.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "   ")):
            result = jupyter.status()
        self.assertFalse(result["available"])
        self.assertIn("Notebook import failed", result["message"])

    def test_launch_uses_the_exact_selected_interpreter_and_notebook_module(self):
        self.select()
        workspace = self.root / "installed learner" / "workspace"
        with mock.patch.object(jupyter.subprocess, "run", return_value=self.ready_probe()), \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            launch.return_value.pid = 123
            result = jupyter.launch(workspace)
        self.assertEqual(launch.call_args.args[0][:3], [str(self.python), "-m", "notebook"])
        self.assertIn(f"--notebook-dir={workspace / 'notebooks'}", launch.call_args.args[0])
        self.assertEqual(launch.call_args.kwargs["cwd"], str(workspace / "notebooks"))
        self.assertEqual(result["python_executable"], str(self.python))
        self.assertEqual(result["pid"], 123)
        self.assertIn("--MappingKernelManager.default_kernel_name=mbani-academy", launch.call_args.args[0])
        app_path = self.data_root / ".jupyter"
        self.assertEqual(launch.call_args.kwargs["env"]["JUPYTER_PATH"].split(os.pathsep)[0], str(app_path.resolve()))
        for name in ("mbani-academy", "python3"):
            spec = json.loads((app_path / "kernels" / name / "kernel.json").read_text(encoding="utf-8"))
            self.assertEqual(spec["argv"], [str(self.python), "-m", "ipykernel_launcher", "-f", "{connection_file}"])

    def test_existing_other_python3_kernel_is_shadowed_only_for_this_child(self):
        self.select()
        global_data = self.root / "existing global Jupyter"
        global_spec = global_data / "kernels/python3/kernel.json"
        global_spec.parent.mkdir(parents=True)
        global_spec.write_text(json.dumps({"argv": ["different-python.exe", "-m", "ipykernel_launcher"]}))
        before = global_spec.read_bytes()
        os.environ["JUPYTER_PATH"] = str(global_data)
        workspace = self.root / "workspace"
        notebook = workspace / "notebooks/existing.ipynb"
        notebook.parent.mkdir(parents=True)
        notebook.write_text(json.dumps({"metadata": {"kernelspec": {"name": "python3"}}, "cells": []}))
        old_notebook = notebook.read_bytes()
        with mock.patch.object(jupyter.subprocess, "run", return_value=self.ready_probe()), \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            jupyter.launch(workspace)
        paths = launch.call_args.kwargs["env"]["JUPYTER_PATH"].split(os.pathsep)
        self.assertEqual(paths, [str((self.data_root / ".jupyter").resolve()), str(global_data)])
        preferred = json.loads((Path(paths[0]) / "kernels/python3/kernel.json").read_text())
        self.assertEqual(preferred["argv"][0], str(self.python))
        self.assertEqual(global_spec.read_bytes(), before)
        self.assertEqual(notebook.read_bytes(), old_notebook)
        self.assertEqual(os.environ["JUPYTER_PATH"], str(global_data))

    def test_private_kernels_follow_a_changed_selected_interpreter(self):
        self.select()
        with mock.patch.object(jupyter.subprocess, "run", return_value=self.ready_probe()), \
                mock.patch.object(jupyter.subprocess, "Popen"):
            jupyter.launch(self.root / "workspace")
        second = self.root / "second Python.exe"
        second.touch()
        os.environ[jupyter.SELECTED_PYTHON_ENV] = str(second)
        with mock.patch.object(jupyter.subprocess, "run", return_value=self.ready_probe(second)), \
                mock.patch.object(jupyter.subprocess, "Popen"):
            jupyter.launch(self.root / "workspace")
        for name in ("mbani-academy", "python3"):
            spec = json.loads((self.data_root / ".jupyter/kernels" / name / "kernel.json").read_text())
            self.assertEqual(spec["argv"][0], str(second))

    def test_unavailable_private_kernel_folder_does_not_start_jupyter(self):
        self.select()
        self.data_root.mkdir()
        config = self.data_root / ".jupyter"
        config.write_text("existing learner file")
        with mock.patch.object(jupyter.subprocess, "run", return_value=self.ready_probe()), \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(RuntimeError, "private notebook kernel"):
                jupyter.launch(self.root / "workspace")
        launch.assert_not_called()
        self.assertEqual(config.read_text(), "existing learner file")

    def test_broken_selected_notebook_cannot_fall_back_at_launch(self):
        self.select()
        with mock.patch.object(jupyter.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "bad DLL")), \
                mock.patch.object(jupyter.shutil, "which", return_value="other-jupyter.exe") as lookup, \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(RuntimeError, "selected learning Python"):
                jupyter.launch(self.root / "workspace")
        lookup.assert_not_called(); launch.assert_not_called()

    def test_absent_selection_preserves_legacy_path_launch(self):
        with mock.patch.object(jupyter.shutil, "which", return_value="C:/Tools/jupyter.exe"), \
                mock.patch.object(jupyter.subprocess, "run") as probe, \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            launch.return_value.pid = 42
            self.assertTrue(jupyter.status()["available"])
            result = jupyter.launch(self.root / "workspace")
        probe.assert_not_called()
        self.assertEqual(launch.call_args.args[0][:2], ["C:/Tools/jupyter.exe", "notebook"])
        self.assertEqual(result["pid"], 42)
        self.assertFalse((self.data_root / ".jupyter").exists())

    def test_legacy_path_missing_stays_unavailable(self):
        with mock.patch.object(jupyter.shutil, "which", return_value=None), \
                mock.patch.object(jupyter.subprocess, "Popen") as launch:
            self.assertFalse(jupyter.status()["available"])
            with self.assertRaises(RuntimeError):
                jupyter.launch(self.root / "workspace")
        launch.assert_not_called()

    def installed_content(self):
        content = self.root / "replaceable app files" / "content"
        template = content / "notebooks/starter_sales_analysis.ipynb"
        template.parent.mkdir(parents=True)
        template.write_bytes(jupyter.TEMPLATES["starter-sales-analysis"].read_bytes())
        sales = content / "datasets/sales"
        sales.mkdir(parents=True)
        for name in ("starter_sales.csv", "README.md"):
            (sales / name).write_bytes((jupyter.CONTENT_DIR / "datasets/sales" / name).read_bytes())
        return content, template

    def test_installed_notebook_executes_from_separate_learner_folder(self):
        content, template = self.installed_content()
        original = template.read_bytes()
        workspace = self.root / "private learner files" / "workspace"
        with mock.patch.object(jupyter, "CONTENT_DIR", content), \
                mock.patch.dict(jupyter.TEMPLATES, {"starter-sales-analysis": template}):
            notebook = jupyter.generate_notebook("starter-sales-analysis", workspace)
        dataset = notebook.parent / "content/datasets/sales/starter_sales.csv"
        self.assertEqual(dataset.read_bytes(), (content / "datasets/sales/starter_sales.csv").read_bytes())
        self.assertTrue(dataset.with_name("README.md").is_file())
        document = json.loads(notebook.read_text(encoding="utf-8"))
        code = "\n".join("".join(cell.get("source", [])) for cell in document["cells"] if cell["cell_type"] == "code")
        code += "\nimport json\nprint(json.dumps({'rows':len(sales),'path':str(data_path.resolve()),'total':sum(float(row['revenue']) for row in sales)}))"
        execution = subprocess.run([sys.executable, "-c", code], cwd=notebook.parent, capture_output=True, text=True, timeout=10)
        self.assertEqual(execution.returncode, 0, execution.stderr)
        result = json.loads(execution.stdout.splitlines()[-1])
        self.assertEqual(result, {"rows": 6, "path": str(dataset.resolve()), "total": 997.0})
        self.assertEqual(template.read_bytes(), original)

    def test_conflicting_learner_dataset_is_preserved_before_notebook_creation(self):
        workspace = self.root / "workspace"
        data = workspace / "notebooks/content/datasets/sales/starter_sales.csv"
        data.parent.mkdir(parents=True)
        data.write_text("my own changed data\n", encoding="utf-8")
        with self.assertRaises(jupyter.NotebookDatasetConflictError):
            jupyter.generate_notebook("starter-sales-analysis", workspace)
        self.assertEqual(data.read_text(encoding="utf-8"), "my own changed data\n")
        self.assertFalse((workspace / "notebooks/starter-sales-analysis.ipynb").exists())

    def test_identical_staged_data_is_reused_without_overwriting(self):
        workspace = self.root / "workspace"
        data = workspace / "notebooks/content/datasets/sales/starter_sales.csv"
        data.parent.mkdir(parents=True)
        data.write_bytes((jupyter.CONTENT_DIR / "datasets/sales/starter_sales.csv").read_bytes())
        before = data.stat().st_mtime_ns
        jupyter.generate_notebook("starter-sales-analysis", workspace)
        self.assertEqual(data.stat().st_mtime_ns, before)

    def test_existing_learner_notebook_is_never_changed_or_restaged(self):
        workspace = self.root / "workspace"
        notebook = workspace / "notebooks/starter-sales-analysis.ipynb"
        notebook.parent.mkdir(parents=True)
        notebook.write_text('{"learner_work":true}', encoding="utf-8")
        with self.assertRaises(jupyter.NotebookAlreadyExistsError):
            jupyter.generate_notebook("starter-sales-analysis", workspace)
        self.assertEqual(notebook.read_text(encoding="utf-8"), '{"learner_work":true}')
        self.assertFalse((notebook.parent / "content").exists())


if __name__ == "__main__":
    unittest.main()
