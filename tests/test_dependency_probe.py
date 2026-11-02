"""Readiness distinguishes absent packages from broken installations."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location('dependency_probe',Path(__file__).resolve().parents[1]/'desktop/probe_environment.py')
probe=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class DependencyProbeTests(unittest.TestCase):
    def test_absent_top_level_package_is_missing(self):
        with patch.object(probe.importlib,'import_module',side_effect=ModuleNotFoundError('No notebook',name='notebook')):
            self.assertEqual(probe.probe_module('notebook')['state'],'missing')

    def test_absent_transitive_dependency_is_broken(self):
        with patch.object(probe.importlib,'import_module',side_effect=ModuleNotFoundError('Missing dependency',name='jupyter_core')):
            self.assertEqual(probe.probe_module('notebook')['state'],'broken')

    def test_incompatible_binary_is_broken(self):
        with patch.object(probe.importlib,'import_module',side_effect=OSError('DLL load failed')):
            self.assertEqual(probe.probe_module('notebook')['state'],'broken')

    def test_success_requires_actual_import(self):
        with patch.object(probe.importlib,'import_module',return_value=SimpleNamespace(__version__='fixture')) as load:
            self.assertEqual(probe.probe_module('notebook'),{'state':'ready','version':'fixture'})
            load.assert_called_once_with('notebook')

    def test_discovery_is_not_verification(self):
        with patch.object(probe.importlib.util,'find_spec',return_value=object()):
            self.assertEqual(probe.probe_module('notebook',light=True)['state'],'present')

    def test_failed_tensor_calculation_is_not_ready(self):
        fake=SimpleNamespace(__version__='fixture',tensor=lambda values:SimpleNamespace(sum=lambda:SimpleNamespace(item=lambda:99)))
        with patch.object(probe.importlib,'import_module',return_value=fake):
            self.assertEqual(probe.probe_module('torch')['state'],'broken')

    def test_tensor_check_is_cpu_only(self):
        calls=[]
        fake=SimpleNamespace(__version__='fixture',tensor=lambda values:(calls.append(values) or SimpleNamespace(sum=lambda:SimpleNamespace(item=lambda:3))))
        with patch.object(probe.importlib,'import_module',return_value=fake):
            self.assertEqual(probe.probe_module('torch')['state'],'ready')
        self.assertEqual(calls,[[1.0,2.0]])

    def test_failure_detail_is_bounded(self):
        with patch.object(probe.importlib,'import_module',side_effect=RuntimeError('x'*500)):
            self.assertEqual(len(probe.probe_module('notebook')['detail']),200)
