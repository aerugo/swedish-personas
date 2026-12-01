import json
import sys
import tempfile
import signal
import subprocess
import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_campaign as campaign


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "source"
        self.root.mkdir()
        (self.root / "input.json").write_text('{"synthetic": true}')
        self.directory = Path(self.tmp.name).resolve() / "campaign"

    def prepare(self, count=5, shard_size=2):
        campaign.prepare(self.directory, count=count, population_size=1000000, shard_size=shard_size,
                         root=self.root, inventory={"input.json": campaign.sha(self.root / "input.json")})
        return campaign.verify(self.directory)

    def test_100000_indices_are_unique_and_independent_of_shard_size(self):
        first = campaign.schedule(10000000, 100000, 42, 100)
        second = campaign.schedule(10000000, 100000, 42, 317)
        one = [i for shard in first for i in shard]
        self.assertEqual(len(one), 100000)
        self.assertEqual(len(set(one)), 100000)
        self.assertEqual(one, sorted(one))
        self.assertEqual(one, [i for shard in second for i in shard])
        self.assertEqual(len(first), 1000)
        self.assertTrue(all(len(shard) == 100 for shard in first))

    def test_invalid_schedule_rejected(self):
        for args in ((10, 11, 42, 2), (10, 0, 42, 2), (10, 5, 42, 0), (True, 1, 42, 1)):
            with self.assertRaises(ValueError):
                campaign.schedule(*args)

    def test_prepare_is_offline_and_existing_campaign_cannot_be_overwritten(self):
        with patch("inference_client.GroundedClient.chat", side_effect=AssertionError("network")):
            plan = self.prepare()
        self.assertEqual([x["count"] for x in plan["tasks"]], [2, 2, 1])
        before = campaign.sha(self.directory / "campaign.json")
        with self.assertRaises(ValueError):
            self.prepare()
        self.assertEqual(before, campaign.sha(self.directory / "campaign.json"))

    def test_runtime_tamper_and_invalid_task_fail_before_dispatch(self):
        self.prepare()
        for task in (-1, 3):
            with self.assertRaises(ValueError):
                campaign.verify(self.directory, task)
        frozen = self.directory / "runtime/input.json"
        frozen.chmod(0o644)
        frozen.write_text("changed")
        with self.assertRaisesRegex(ValueError, "Frozen runtime"):
            campaign.worker(self.directory, 0)

    def test_duplicate_worker_lock_is_released_after_exception(self):
        lock = Path(self.tmp.name) / "task.lock"
        with self.assertRaisesRegex(RuntimeError, "test failure"):
            with campaign.task_lock(lock):
                with self.assertRaisesRegex(RuntimeError, "Another worker"):
                    with campaign.task_lock(lock):
                        pass
                raise RuntimeError("test failure")
        with campaign.task_lock(lock):
            pass

    def test_task_uses_exact_frozen_indices_and_safe_defaults(self):
        plan = self.prepare()
        args = campaign.command(self.directory, plan, 1)
        self.assertIn(str(self.directory / "runtime/src/rich_generate.py"), args)
        self.assertEqual(args[args.index("--population-indices-file") + 1], str(self.directory / "indices/000001.json"))
        self.assertIn("--automatic-quality", args)
        self.assertEqual(args[args.index("--editor") + 1], "off")
        self.assertNotIn("--key-file", args)

    def test_collection_separates_acceptance_quarantine_and_pending_without_replacements(self):
        plan = self.prepare()
        run = self.directory / "runs/000000"
        indices = campaign.read(self.directory / plan["tasks"][0]["indices"])
        campaign.save(run / "sampled.json", [{"index": i, "id": str(i)} for i in indices])
        campaign.save(run / "profiles" / (str(indices[0]) + ".json"),
                      {"id": str(indices[0]), "automatic_quality": {"status": "accepted"}, "texts": {"persona": "Synthetic"}})
        campaign.save(run / "failures.json", [{"id": str(indices[1]), "error": "terminal uncertain"}])
        with patch.object(campaign, "validate_profile") as validator, patch.object(campaign, "validate_run"):
            result = campaign.collect(self.directory)
            validator.assert_called_once()
        self.assertEqual((result["accepted"], result["quarantined"], result["pending"]), (1, 1, 3))
        self.assertFalse(result["complete"])
        self.assertFalse(result["all_accepted"])
        with patch.object(campaign, "validate_profile"), patch.object(campaign, "validate_run"):
            self.assertEqual(campaign.collect(self.directory), result)
        self.assertIn("terminal uncertain", (self.directory / "collection/quarantined.jsonl").read_text())

    def test_collection_rejects_changed_sampling(self):
        self.prepare()
        campaign.save(self.directory / "runs/000000/sampled.json", [{"index": -1, "id": "bad"}])
        with self.assertRaisesRegex(ValueError, "sampled indices"):
            campaign.collect(self.directory)

    def test_indices_tamper_cannot_invoke_provider(self):
        self.prepare()
        (self.directory / "indices/000000.json").write_text("[1,2]")
        with patch.object(campaign.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(ValueError, "indices changed"):
                campaign.worker(self.directory, 0)
            launch.assert_not_called()

    def test_unmanifested_python_module_rejected(self):
        self.prepare()
        extra = self.directory / "runtime/src/unmanifested.py"
        extra.parent.mkdir()
        extra.write_text("raise RuntimeError('unexpected module')")
        with self.assertRaisesRegex(ValueError, "membership"):
            campaign.verify(self.directory)

    def test_forged_accepted_label_has_no_quality_evidence(self):
        plan = self.prepare()
        row = {"id": "fake", "base": {}, "components": {"assignments": []}}
        profile = {"id": "fake", "base": {}, "initial_components": [], "selected_components": [],
                   "automatic_quality": {"status": "accepted", "writer_model": plan["model"], "reviewer_model": plan["model"]}}
        with self.assertRaises((ValueError, FileNotFoundError)):
            campaign.validate_profile(profile, row, self.directory / "runs/000000", plan)

    def test_real_component_container_shape_compares_assignments_only(self):
        plan = self.prepare()
        row = {"id": "fake", "base": {"age": 23}, "components": {"assignments": [{"id": "measure", "value": "yes"}], "registry": "metadata"}}
        profile = {"id": "fake", "base": row["base"], "initial_components": row["components"]["assignments"],
                   "selected_components": row["components"]["assignments"],
                   "automatic_quality": {"status": "accepted", "writer_model": plan["model"], "reviewer_model": plan["model"]}}
        with patch("rich_quality.verify_automatic_quality") as verifier:
            campaign.validate_profile(profile, row, self.directory, plan)
            verifier.assert_called_once()
        profile["selected_components"] = [{"id": "measure", "value": "no"}]
        with self.assertRaisesRegex(ValueError, "statistical draw"):
            campaign.validate_profile(profile, row, self.directory, plan)

    def test_transplanted_manifest_is_rejected(self):
        from rich_quality import quality_contract
        plan = self.prepare()
        entry = plan["tasks"][0]
        indices = campaign.read(self.directory / entry["indices"])
        sampled = [{"id": str(i), "index": i} for i in indices]
        run = self.directory / "runs/000000"
        manifest = {"source_code_hashes": {}, "sample_sha256": campaign.digest(sampled),
                    "model": plan["model"], "review_model": plan["review_model"], "editor": "off",
                    "seed": plan["seed"], "n": 2, "recipe": plan["recipe"],
                    "population_selection": {"method": "explicit_population_indices", "population_size": plan["population_size"],
                        "indices": indices, "indices_file_sha256": entry["indices_sha256"], "replacement_policy": "none"},
                    "automatic_quality": quality_contract(), "transport_config": {"max_attempts": 3, "retry_policy": "safe-rejections"}}
        campaign.save(run / "manifest.json", manifest)
        campaign.validate_run(run, sampled, indices, plan, entry)
        for key in ("seed", "model", "editor", "source_code_hashes", "sample_sha256"):
            campaign.save(run / "manifest.json", {**manifest, key: "transplanted"})
            with self.assertRaisesRegex(ValueError, "manifest differs"):
                campaign.validate_run(run, sampled, indices, plan, entry)

    def test_drain_during_spawn_before_child_handlers_is_resumable(self):
        self.prepare()
        handlers = {}
        def install(name, handler):
            previous = handlers.get(name, signal.SIG_DFL)
            handlers[name] = handler
            return previous
        def launch(*args, **kwargs):
            handlers[signal.SIGUSR1](signal.SIGUSR1, None)
            return Mock(wait=Mock(return_value=-signal.SIGUSR1))
        with patch.object(campaign.signal, "signal", side_effect=install), patch.object(campaign.subprocess, "Popen", side_effect=launch):
            self.assertEqual(campaign.worker(self.directory, 0), 75)
        self.assertEqual(campaign.read(self.directory / "runs/000000/worker-result.json")["exit_code"], 75)

    def test_slurm_signal_waits_for_worker_and_requeues_drain(self):
        directory = Path(self.tmp.name)
        ready, requeue = directory / "ready", directory / "requeue"
        executable = directory / "python"
        executable.write_text('#!/bin/bash\ntrap "exit 75" USR1 TERM\nprintf ready > "$READY"\nwhile true; do sleep 0.05; done\n')
        executable.chmod(0o755)
        control = directory / "scontrol"
        control.write_text('#!/bin/bash\nprintf "%s %s" "$1" "$2" > "$REQUEUE"\n')
        control.chmod(0o755)
        env = dict(os.environ, CAMPAIGN=str(directory), PERSONAS_PYTHON=str(executable),
                   SLURM_ARRAY_TASK_ID="3", SLURM_ARRAY_JOB_ID="12", SLURM_RESTART_COUNT="0",
                   READY=str(ready), REQUEUE=str(requeue), PATH=str(directory) + os.pathsep + os.environ["PATH"])
        script = Path(__file__).resolve().parents[1] / "slurm/rich_campaign.sbatch"
        process = subprocess.Popen(["bash", str(script)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 5
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(ready.exists())
            process.send_signal(signal.SIGUSR1)
            out, err = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0, (out, err))
            self.assertEqual(requeue.read_text(), "requeue 12_3")
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()


if __name__ == "__main__":
    unittest.main()
