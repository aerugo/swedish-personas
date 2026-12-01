"""Readiness and fail-closed guards never launch population mutations early."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import supervise_population_acceptance as supervisor


class PopulationSupervisorTests(unittest.TestCase):
    def complete(self):
        return {"status": "complete", "completed_rows": supervisor.SIZE, "unique_ids": supervisor.SIZE,
                "population_contract_sha256": supervisor.CONTRACT, "identity_index_sha256": "a"*64}

    def test_all_build_phases_wait_even_when_row_count_is_full(self):
        for phase in ("building", "indexing", "aggregating"):
            progress = self.complete()
            progress["status"] = phase
            self.assertEqual(supervisor.inspect_progress(progress), "waiting")
        self.assertEqual(supervisor.inspect_progress(self.complete()), "complete")

    def test_complete_requires_exact_identity_and_contract_receipts(self):
        for field in ("unique_ids", "population_contract_sha256", "identity_index_sha256"):
            progress = self.complete()
            del progress[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                supervisor.inspect_progress(progress)
        for progress in ({"status": "failed", "completed_rows": 20},
                         {"status": "building", "completed_rows": supervisor.SIZE+1},
                         {"status": "building", "completed_rows": 10, "last_shard": {"contract_sha256": "wrong"}}):
            with self.assertRaises(ValueError):
                supervisor.inspect_progress(progress)

    def test_dead_and_reused_builder_pids_are_rejected(self):
        expected = {"pid": 42, "started": "original", "command": "original command"}
        supervisor.require_builder_identity(dict(expected), expected)
        for actual in (None, {**expected, "started": "new"}, {**expected, "command": "replacement"}):
            with self.assertRaises(RuntimeError):
                supervisor.require_builder_identity(actual, expected)

    def test_population_acceptance_requires_five_gates_and_exact_replay_indices(self):
        manifest = {"population_size": supervisor.SIZE, "contract_sha256": supervisor.CONTRACT,
                    "biography_sample": {"indices": list(range(100))}}
        valid = {"status": "passed", "population_contract_sha256": supervisor.CONTRACT,
                 "population_size": supervisor.SIZE, "checks": {name: {"status": "passed"} for name in supervisor.GATES}}
        valid["checks"]["full_replay"].update(records_checked=100, indices=list(range(100)))
        supervisor.verify_population_acceptance(valid, manifest)
        mutations = []
        value = copy.deepcopy(valid); del value["checks"]["supplement_join"]; mutations.append(value)
        value = copy.deepcopy(valid); value["checks"]["declared_margins"]["status"] = "failed"; mutations.append(value)
        value = copy.deepcopy(valid); value["checks"]["full_replay"]["indices"].reverse(); mutations.append(value)
        value = copy.deepcopy(valid); value["checks"]["full_replay"]["records_checked"] = 99; mutations.append(value)
        value = copy.deepcopy(valid); value["population_contract_sha256"] = "wrong"; mutations.append(value)
        for value in mutations:
            with self.assertRaises(ValueError):
                supervisor.verify_population_acceptance(value, manifest)

    def make_supervisor(self, folder):
        folder = Path(folder)
        launch = folder / "launch.json"
        launch.write_text(json.dumps({"root": str(folder), "output": str(folder / "release"),
            "deadline_unix": time.time()+30, "builder_identity": {"pid": 42, "started": "original", "command": "builder"}}))
        instance = supervisor.Supervisor(launch)
        instance.stage = Mock()
        return instance

    def test_dead_builder_stops_without_starting_any_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            instance = self.make_supervisor(folder)
            instance.guards = Mock(return_value={})
            progress = {"status": "building", "completed_rows": 2000}
            with patch.object(supervisor, "read", return_value=progress), patch.object(supervisor, "builder_identity", return_value=None):
                self.assertEqual(instance.run(), 1)
            instance.stage.assert_not_called()
            self.assertEqual(instance.status["state"], "failed")
            self.assertFalse((Path(folder) / "release").exists())

    def test_incomplete_artifacts_stop_before_supplement(self):
        with tempfile.TemporaryDirectory() as folder:
            instance = self.make_supervisor(folder)
            instance.guards = Mock(return_value={})
            with patch.object(supervisor, "read", return_value=self.complete()), patch.object(supervisor, "completion_evidence", side_effect=ValueError("index incomplete")):
                self.assertEqual(instance.run(), 1)
            instance.stage.assert_not_called()
            self.assertIn("index incomplete", instance.status["error"]["message"])

    def test_expired_deadline_stops_without_starting_any_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            instance = self.make_supervisor(folder)
            instance.launch["deadline_unix"] = time.time()-1
            self.assertEqual(instance.run(), 1)
            instance.stage.assert_not_called()
            self.assertEqual(instance.status["error"]["type"], "TimeoutError")


if __name__ == "__main__":
    unittest.main()
