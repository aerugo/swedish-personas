"""Run historical regression modules against their manifest-bound Python source.

This test utility starts no work on import. It copies verified code and source
assets into a temporary root; it never changes the live modules or old receipts.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

MARKER = 'SWEDISH_PERSONAS_HISTORICAL_TEST_ROOT'


def historical_suite(module, tests, test_file, run_name):
    """Keep every original test, using its explicitly declared historical runtime."""
    root = Path(test_file).resolve().parents[1]
    if os.environ.get(MARKER) == str(root):
        return tests
    return unittest.TestSuite([FrozenRuntimeCase(module, Path(test_file), run_name)])


class FrozenRuntimeCase(unittest.TestCase):
    def __init__(self, module, test_file, run_name):
        super().__init__('runTest')
        self.module, self.test_file, self.run_name = module, test_file, run_name
        self.nested_tests_run = 0

    def id(self):
        return self.module + '.manifest_bound_historical_runtime'

    def shortDescription(self):
        return 'Complete historical module using ' + self.run_name

    def runTest(self):
        root = self.test_file.resolve().parents[1]
        run = root / 'artifacts/rich' / self.run_name
        if not (run / 'manifest.json').is_file():
            self.skipTest('Historical manifest-bound runtime unavailable: ' + self.run_name)
        manifest = json.loads((run / 'manifest.json').read_text())
        hashes = manifest['source_code_hashes']
        with tempfile.TemporaryDirectory(prefix='personas-historical-runtime-') as name:
            runtime = Path(name).resolve()
            for relative, expected in hashes.items():
                target = runtime / relative
                self.assertTrue(target.resolve().is_relative_to(runtime), relative)
                data = (run / 'code_snapshot' / relative).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), expected, relative)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            # Files resolved by source guards must stay inside the temporary root.
            shutil.copytree(root / 'data', runtime / 'data')
            methods = root / 'research/rich_personas/methods'
            target_methods = runtime / 'research/rich_personas/methods'
            target_methods.mkdir(parents=True, exist_ok=True)
            for path in methods.iterdir():
                if path.is_file() and path.suffix in {'.py', '.md', '.json', '.txt'}:
                    shutil.copy2(path, target_methods / path.name)
            shutil.copytree(methods / 'tokenizer', target_methods / 'tokenizer')
            # Experiment sources and receipts are read-only inputs. Other research
            # evidence is referenced; data/tokenizer assets above are copied for containment.
            for path in (root / 'research/rich_personas').iterdir():
                if path.name != 'methods':
                    destination = runtime / 'research/rich_personas' / path.name
                    destination.symlink_to(path, target_is_directory=path.is_dir())
            (runtime / 'artifacts').symlink_to(root / 'artifacts', target_is_directory=True)
            (runtime / 'tests').mkdir()
            shutil.copy2(self.test_file, runtime / 'tests' / self.test_file.name)
            for relative in ('experiments/__init__.py', 'experiments/archive/__init__.py',
                             'experiments/archive/frozen_runtime.py'):
                destination = runtime / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / relative, destination)
            environment = dict(os.environ, **{MARKER: str(runtime),
                'PYTHONPATH': os.pathsep.join(str(runtime / p) for p in ('src', 'tests', '.')),
                'OPENBLAS_NUM_THREADS': '1'})
            program = '''import json,sys,unittest
suite=unittest.defaultTestLoader.loadTestsFromName(sys.argv[1])
result=unittest.TextTestRunner(verbosity=2).run(suite)
print("HISTORICAL_TEST_RESULT="+json.dumps({"tests_run":result.testsRun,"successful":result.wasSuccessful()}))
sys.exit(0 if result.wasSuccessful() else 1)
'''
            result = subprocess.run([sys.executable, '-c', program, self.module], cwd=runtime,
                                    env=environment, capture_output=True, text=True, timeout=180)
            records = [line for line in result.stdout.splitlines() if line.startswith('HISTORICAL_TEST_RESULT=')]
            self.assertTrue(records, result.stdout + result.stderr)
            summary = json.loads(records[-1].split('=', 1)[1])
            self.nested_tests_run = summary['tests_run']
            self.historical_runtime_result = {**summary, 'module': self.module, 'run': self.run_name,
                'manifest_sha256': hashlib.sha256((run / 'manifest.json').read_bytes()).hexdigest(),
                'verified_source_files': len(hashes)}
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertGreater(self.nested_tests_run, 0)
