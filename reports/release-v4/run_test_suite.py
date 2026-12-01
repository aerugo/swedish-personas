"""Offline release regression capture; run from the repository root."""
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import unittest
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
for path in (ROOT / 'src', ROOT / 'tests', ROOT):
    sys.path.insert(0, str(path))
OUT = ROOT / 'reports/release-v4'


def hashes():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('src', 'tests', 'experiments', 'scripts')
            for p in sorted((ROOT / folder).rglob('*.py'))}


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.historical_runs = []

    def addSuccess(self, test):
        super().addSuccess(test)
        if hasattr(test, 'historical_runtime_result'):
            self.historical_runs.append(test.historical_runtime_result)


started = datetime.now(timezone.utc).isoformat()
start_hashes = hashes()
begin = time.monotonic()
suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2, resultclass=RecordedResult).run(suite)
end_hashes = hashes()
summary = {
    'started_utc': started,
    'finished_utc': datetime.now(timezone.utc).isoformat(),
    'duration_seconds': round(time.monotonic() - begin, 3),
    'python': sys.version,
    'platform': platform.platform(),
    'command': 'PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 .venv-names/bin/python reports/release-v4/run_test_suite.py',
    'tests_run': result.testsRun,
    'successful': result.wasSuccessful(),
    'historical_runtime_runs': result.historical_runs,
    'nested_historical_tests': sum(r['tests_run'] for r in result.historical_runs),
    'total_test_cases_including_historical': result.testsRun - len(result.historical_runs) + sum(r['tests_run'] for r in result.historical_runs),
    'failures': [{'test': t.id(), 'traceback': detail} for t, detail in result.failures],
    'errors': [{'test': t.id(), 'traceback': detail} for t, detail in result.errors],
    'skipped': [{'test': t.id(), 'reason': reason} for t, reason in result.skipped],
    'expected_failures': [{'test': t.id(), 'traceback': detail} for t, detail in result.expectedFailures],
    'unexpected_successes': [t.id() for t in result.unexpectedSuccesses],
    'source_hashes_at_start': start_hashes,
    'files_changed_during_run': [p for p in sorted(set(start_hashes) | set(end_hashes))
                               if start_hashes.get(p) != end_hashes.get(p)],
}
(OUT / 'test-suite.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: summary[k] for k in ('tests_run', 'successful', 'duration_seconds', 'files_changed_during_run')}))
sys.exit(0 if result.wasSuccessful() else 1)
