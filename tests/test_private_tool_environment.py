"""Private notebook configuration must not inherit or rewrite another app's settings."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from backend import jupyter


class PrivateToolEnvironmentTests(unittest.TestCase):
    def test_explicit_existing_environment_can_keep_its_user_packages_without_changing_parent(self):
        original={"ACADEMY_REUSE_USER_SITE":"1","PYTHONNOUSERSITE":"1"}
        with mock.patch.dict(os.environ,original,clear=True):
            environment=jupyter._python_environment()
            self.assertEqual(environment["PYTHONNOUSERSITE"],"0")
            self.assertEqual(dict(os.environ),original)

    def test_private_environment_stays_isolated_by_default(self):
        with mock.patch.dict(os.environ,{},clear=True):
            self.assertEqual(jupyter._python_environment()["PYTHONNOUSERSITE"],"1")

    def test_private_notebook_process_ignores_foreign_profiles_without_changing_parent(self):
        root = Path(tempfile.gettempdir()) / "Academy private tools"
        original = {jupyter.PRIVATE_TOOLS_ENV: str(root), "PYTHONHOME": "foreign-python",
                    "PYTHONPATH": "foreign-packages", "JUPYTER_CONFIG_DIR": "foreign-config",
                    "JUPYTER_PATH": "foreign-kernels", "JUPYTER_CONFIG_PATH": "foreign-configs",
                    "IPYTHONDIR": "foreign-ipython", "MPLCONFIGDIR": "foreign-charts"}
        with mock.patch.dict(os.environ, original, clear=True):
            environment = jupyter._python_environment()
            self.assertEqual(dict(os.environ), original)
        self.assertNotIn("PYTHONHOME", environment)
        self.assertNotIn("PYTHONPATH", environment)
        self.assertNotIn("JUPYTER_PATH", environment)
        self.assertNotIn("JUPYTER_CONFIG_PATH", environment)
        self.assertEqual(environment["PYTHONNOUSERSITE"], "1")
        for key in ("JUPYTER_CONFIG_DIR", "JUPYTER_DATA_DIR", "JUPYTER_RUNTIME_DIR", "IPYTHONDIR", "MPLCONFIGDIR"):
            self.assertIn(root, Path(environment[key]).parents)

    def test_matching_kernel_is_kept_private_while_inherited_kernel_search_is_removed(self):
        with tempfile.TemporaryDirectory() as temporary:
            area = Path(temporary)
            learner = area / "learner"
            tools = area / "Tools"
            python = tools / "science/Scripts/python.exe"
            with mock.patch.dict(os.environ, {jupyter.PRIVATE_TOOLS_ENV: str(tools), "JUPYTER_PATH": "foreign-kernels"}, clear=True), \
                    mock.patch.object(jupyter, "DATA_ROOT", learner):
                environment = jupyter._selected_kernel_environment(str(python))
            self.assertEqual(environment["JUPYTER_PATH"], str((learner / ".jupyter").resolve()))
            self.assertTrue((learner / ".jupyter/kernels/mbani-academy/kernel.json").is_file())
            self.assertFalse(tools.exists())

    def test_source_installations_without_private_tools_retain_their_existing_jupyter_search(self):
        with mock.patch.dict(os.environ, {"JUPYTER_PATH": "source-managed-kernels"}, clear=True):
            environment = jupyter._python_environment()
        self.assertEqual(environment["JUPYTER_PATH"], "source-managed-kernels")
        self.assertNotIn("JUPYTER_CONFIG_DIR", environment)


if __name__ == "__main__":
    unittest.main()
