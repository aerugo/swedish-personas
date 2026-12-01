import json
import signal
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_batch import GracefulStop, run_bounded
from rich_generate import explicit_population_indices
from rich_pipeline import write_fixed_json, write_json


class BoundedBatchTests(unittest.TestCase):
    def test_lazy_admission_and_consumer_stop_do_not_submit_whole_campaign(self):
        admitted = []
        def rows():
            for n in range(100000):
                admitted.append(n)
                yield n
        outcomes = run_bounded(rows(), lambda n: n, 3)
        next(outcomes)
        self.assertEqual(len(admitted), 3)
        outcomes.close()
        self.assertEqual(len(admitted), 3)

    def test_signal_callback_drains_inflight_without_admitting_next_rows(self):
        stop = GracefulStop()
        entered = threading.Barrier(2)
        def work(n):
            entered.wait(timeout=5)
            stop.request(signal.SIGTERM, None)
            return n * 2
        outcomes = list(run_bounded(range(100000), work, 2, stop))
        self.assertEqual(sorted(r for r, _, _ in outcomes), [0, 1])
        self.assertTrue(all(error is None for _, _, error in outcomes))

    def test_signal_handlers_are_restored_and_predispatch_stop_makes_no_calls(self):
        previous = signal.getsignal(signal.SIGTERM)
        calls = []
        with GracefulStop() as stop:
            signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
            self.assertEqual(list(run_bounded(range(4), calls.append, 2, stop)), [])
        self.assertEqual(signal.getsignal(signal.SIGTERM), previous)
        self.assertEqual(calls, [])

    def test_exceptions_are_isolated_and_rows_keep_identity(self):
        def work(n):
            if n == 1:
                raise ValueError("bad individual")
            return n
        result = {r: (value, error) for r, value, error in run_bounded(range(5), work, 2)}
        self.assertEqual(set(result), set(range(5)))
        self.assertIsInstance(result[1][1], ValueError)
        self.assertTrue(all(result[n] == (n, None) for n in (0, 2, 3, 4)))

    def test_exact_explicit_indices_never_sort_resample_or_accept_bool_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "indices.json"
            path.write_bytes(b'[9, 0, 4]\n')
            indices, selection, raw = explicit_population_indices(path, 3, 10)
            self.assertEqual(indices, [9, 0, 4])
            self.assertEqual(raw, b'[9, 0, 4]\n')
            self.assertEqual(selection["method"], "explicit_population_indices")
            for bad, size, population in (([True], 1, 10), ([1, 1], 2, 10), ([10], 1, 10),
                                           ([-1], 1, 10), ([2], 2, 10), ([], 0, 10),
                                           ({"indices": [2]}, 1, 10), ([2], 1, None)):
                with self.subTest(bad=bad, size=size, population=population):
                    path.write_text(json.dumps(bad))
                    with self.assertRaises(ValueError):
                        explicit_population_indices(path, size, population)

    def test_fixed_checkpoint_is_no_overwrite_and_progress_write_survives_replace_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.json"
            write_fixed_json(path, {"id": 1})
            before = path.read_bytes()
            write_fixed_json(path, {"id": 1})
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                write_fixed_json(path, {"id": 2})
            with patch("os.replace", side_effect=OSError("disk interruption")):
                with self.assertRaises(OSError):
                    write_json(path, {"id": 3})
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["checkpoint.json"])


if __name__ == "__main__":
    unittest.main()
