"""Read-only dependency probe for one explicitly selected external Python."""
import argparse
import importlib
import importlib.util
import json
import struct
import site
import sys

MODULES = ('pip', 'venv', 'ensurepip', 'notebook', 'ipykernel', 'ipykernel_launcher', 'pandas', 'numpy', 'matplotlib', 'sklearn', 'torch')


def probe_module(name, light=False):
    try:
        if light:
            return {'state': 'present' if importlib.util.find_spec(name) is not None else 'missing'}
        module = importlib.import_module(name)
        if name == 'pandas':
            assert int(module.DataFrame({'x': [1, 2]})['x'].sum()) == 3
        elif name == 'numpy':
            assert int(module.array([1, 2]).sum()) == 3
        elif name == 'torch':
            assert float(module.tensor([1.0, 2.0]).sum().item()) == 3.0
        elif name == 'sklearn':
            from sklearn.dummy import DummyClassifier
            assert int(DummyClassifier(strategy='most_frequent').fit([[0], [1]], [1, 1]).predict([[2]])[0]) == 1
        return {'state': 'ready', 'version': str(getattr(module, '__version__', 'import passed'))}
    except ModuleNotFoundError as error:
        return {'state': 'missing' if error.name == name else 'broken', 'detail': str(error)[:200]}
    except Exception as error:
        return {'state': 'broken', 'detail': str(error)[:200]}


def probe(light=False):
    results = {name: probe_module(name, light) for name in MODULES}
    return {'executable': sys.executable, 'version': list(sys.version_info[:3]),
            'bits': struct.calcsize('P') * 8, 'modules': results, 'light_probe': light,
            'user_site': bool(site.ENABLE_USER_SITE)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--light', action='store_true')
    args = parser.parse_args()
    print('MBANI_DEPENDENCIES:' + json.dumps(probe(args.light)), flush=True)
