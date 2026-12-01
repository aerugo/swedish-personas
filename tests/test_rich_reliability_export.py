"""Recipe .24 rejects self-consistent policy/provenance forgeries, offline."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_believability as belief
import rich_export as ex
import rich_pipeline as rp
import rich_reliability as reliability
import rich_styleguide as sg
import rich_work as work
import test_rich_export_integrated as fixture
from test_rich_work import Client


class EditorClient(fixture.PipelineClient):
    def chat(self, messages, **options):
        system = messages[0]["content"]
        if system == belief.SYSTEM:
            result = {"score": 1}
        elif system == rp.editor_system(report_fixed_conflicts=True):
            result = {"classification": "unusual_credible", "reason": "Ovanligt men möjligt.",
                      "edits": [], "retained_unusual": [], "unresolved_fixed_conflicts": []}
        else:
            return super().chat(messages, **options)
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append(request)
        return {"text": json.dumps(result, ensure_ascii=False), "model": self.model,
                "endpoint": self.url, "request": request,
                "request_sha256": hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}


class ReliabilityExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = work.load_assets()

    def make_run(self, *, editor=True, modeled_support=False):
        helper = fixture.IntegratedExportTests()
        helper.assets = self.assets
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        values = copy.deepcopy(fixture.inputs(self.assets))
        row, _, life, _, _ = values
        for item in row["components"]["assignments"]:
            item["distribution"] = {"states": [copy.deepcopy(item["value"])]}
        if modeled_support:
            row["components"]["assignments"][0]["origin"] = "model_prior_assignment"
            life["major_attributes"][0].update(
                origin="model_prior_assignment", component_ids=[row["components"]["assignments"][0]["id"]])
        original_run = rp.run_person
        def run_person(*args, **kwargs):
            kwargs["editor"] = editor
            return original_run(*args, **kwargs)
        with patch.object(fixture, "PipelineClient", EditorClient), patch.object(fixture, "inputs", return_value=values), \
                patch.object(rp, "run_person", side_effect=run_person):
            profile = helper.make_run()
        manifest = ex.read_json(helper.run / "manifest.json")
        manifest["editor"] = "on" if editor else "off"
        ex.write_json(helper.run / "manifest.json", manifest)
        self.assertEqual(manifest["recipe"], ex.RELIABILITY_RECIPE)
        return helper, profile, manifest

    def replace_stage(self, helper, stage, *, result=None, system=None, payload=None,
                      policy=None, drafts=None):
        """Create authentic new offline receipts/guards, not merely stale hashes."""
        folder = helper.run / "stages" / helper.ident
        original = ex.read_json(folder / (stage + ".attempt1.json"))["receipt"]["request"]
        final = ex.read_json(folder / (stage + ".json"))
        result = final["result"] if result is None else result
        values = (drafts or []) + [result]
        for path in folder.glob(stage + ".*.json"):
            path.unlink()
        (folder / (stage + ".json")).unlink()
        client = Client(values)
        client.model, client.url = helper.client.model, helper.client.url
        def validate(value):
            return [] if value == result else ["Ordinary schema retry in adversarial fixture."]
        rp.StageRunner(helper.run, client).run(
            helper.ident, stage, original["messages"][0]["content"] if system is None else system,
            json.loads(original["messages"][1]["content"]) if payload is None else payload,
            validate, temperature=original["temperature"], max_tokens=original["max_tokens"],
            max_attempts=3, validation_policy=policy or (
                reliability.EDITOR_POLICY if stage == "editor" else rp.LIFE_VALIDATION_VERSION))
        return client

    def save_proposal(self, helper, profile, proposal):
        profile["editor"] = proposal
        path = helper.run / "stages" / helper.ident / "candidates.json"
        candidates = ex.read_json(path)
        candidates["proposal"] = proposal
        ex.write_json(path, candidates)
        helper.save_profile(profile)

    def test_completed_route_exports_exact_v1_texts_work_and_policy_without_new_calls(self):
        helper, profile, manifest = self.make_run()
        self.assertEqual(len(helper.client.calls), 5)
        self.assertEqual(profile["initial_components"], profile["selected_components"])
        self.assertEqual(manifest["generation_contract"]["life_references"], reliability.REFERENCE_POLICY)
        self.assertEqual(manifest["generation_contract"]["editor_policy"], reliability.EDITOR_POLICY)
        self.assertEqual(manifest["generation_contract"]["life_validation"], rp.LIFE_VALIDATION_VERSION)
        self.assertNotIn("base:-id", helper.client.calls[-2]["messages"][0]["content"])
        self.assertEqual(helper.client.calls[-1]["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual(helper.client.calls[-1]["max_tokens"], 8192)
        self.assertEqual(helper.client.calls[-1]["temperature"], .7)
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        result = ex.export_run(helper.run, helper.root / "reliable.parquet", allow_development=True)
        self.assertEqual((result["rows"], result["dropped_records"]), (1, 0))
        delivered = pq.read_table(helper.root / "reliable_hub.parquet").to_pylist()[0]
        self.assertEqual({key: delivered[key] for key in ex.FIELDS}, profile["texts"])
        for key in ex.LISTS:
            self.assertEqual(delivered[key], profile[key])
        self.assertEqual(delivered["work_tasks"], profile["established_work"]["work"]["tasks"])
        self.assertEqual(ex.load_run(helper.root / "reliable_rich_run")["profiles"], [profile])
        self.assertEqual(len(helper.client.calls), 5)

    def test_editor_off_still_declares_policy_without_dispatching_editor(self):
        helper, profile, manifest = self.make_run(editor=False)
        self.assertEqual(len(helper.client.calls), 3)
        self.assertFalse(profile["editor_invoked"])
        self.assertEqual(manifest["generation_contract"]["editor_policy"], reliability.EDITOR_POLICY)
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])

    def test_identical_prior_receipts_replay_under_declared_policy_without_dispatch(self):
        helper, profile, manifest = self.make_run()
        replay = helper.root / "replay"
        client = Client([])
        client.model, client.url = helper.client.model, helper.client.url
        for stage, policy in (("editor", reliability.EDITOR_POLICY), ("life", rp.LIFE_VALIDATION_VERSION)):
            source = helper.run / "stages" / helper.ident
            request = ex.read_json(source / (stage + ".attempt1.json"))["receipt"]["request"]
            expected = ex.read_json(source / (stage + ".json"))["result"]
            result = rp.StageRunner(replay, client, reuse_run=helper.run).run(
                helper.ident, stage, request["messages"][0]["content"],
                json.loads(request["messages"][1]["content"]),
                lambda value: [] if value == expected else ["Changed replay result."],
                temperature=request["temperature"], max_tokens=request["max_tokens"],
                validation_policy=policy)
            self.assertEqual(result, expected)
            self.assertEqual(ex._stage(replay, helper.ident, stage, manifest)[0], expected)
            envelope = ex.read_json(replay / "stages" / helper.ident / (stage + ".attempt1.json"))
            self.assertIn("reused_from", envelope)
            self.assertFalse((replay / "stages" / helper.ident / (stage + ".dispatch1.json")).exists())
        self.assertEqual(client.calls, [])

    def test_self_consistent_wrong_generation_policies_are_rejected(self):
        helper, profile, manifest = self.make_run()
        original_profile, original_manifest = copy.deepcopy(profile), copy.deepcopy(manifest)
        for key in ("life_references", "editor_policy", "life_validation"):
            bad_profile, bad_manifest = copy.deepcopy(original_profile), copy.deepcopy(original_manifest)
            bad_manifest["generation_contract"][key] = "forged-policy-1.0"
            bad_profile["generation_contract"] = copy.deepcopy(bad_manifest["generation_contract"])
            helper.save_profile(bad_profile)
            ex.write_json(helper.run / "manifest.json", bad_manifest)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "generation_contract"):
                ex.load_run(helper.run)

    def test_policy_implementation_cannot_be_undeclared(self):
        helper, profile, manifest = self.make_run()
        # Direct contract reconstruction isolates the missing implementation
        # from the independently enforced stage code-hash binding.
        folder = helper.run / "stages" / helper.ident
        _, life = ex._stage(helper.run, helper.ident, "life", manifest)
        _, prose = ex._stage(helper.run, helper.ident, "prose", manifest)
        del manifest["source_code_hashes"]["src/rich_reliability.py"]
        with self.assertRaisesRegex(ValueError, "reliability policy lacks"):
            ex._swedish_generation_lineage(profile, folder, manifest, life, prose)

    def test_authentic_receipts_for_changed_editor_system_or_full_payload_are_rejected(self):
        for mutation in ("system", "allowed_values", "fixed_ids", "labels", "extra"):
            with self.subTest(mutation=mutation):
                helper, profile, manifest = self.make_run()
                system = rp.editor_system(report_fixed_conflicts=True)
                payload = rp.editor_payload(profile["base"], profile["initial_components"])
                if mutation == "system":
                    system = rp.EDITOR_SYSTEM
                elif mutation == "allowed_values":
                    payload["allowed_values"] = {}
                elif mutation == "fixed_ids":
                    payload["fixed_derived_components"] = ["invented"]
                elif mutation == "labels":
                    payload["value_labels"] = {"invented": {"yes": "nej"}}
                else:
                    payload["extra_instruction"] = "Ändra grunduppgifterna."
                self.replace_stage(helper, "editor", system=system, payload=payload)
                with self.assertRaisesRegex(ValueError, "reliable editor differs"):
                    ex.load_run(helper.run)

    def test_wrong_validation_policy_cannot_replay_even_with_valid_guards(self):
        for stage in ("life", "editor"):
            with self.subTest(stage=stage):
                helper, _, manifest = self.make_run()
                self.replace_stage(helper, stage, policy="wrong-validator-version")
                with self.assertRaisesRegex(ValueError, "stage signature mismatch"):
                    ex._stage(helper.run, helper.ident, stage, manifest)

    def test_old_life_prompt_cannot_masquerade_as_new_recipe(self):
        helper, _, _ = self.make_run()
        self.replace_stage(helper, "life", system=rp.life_system(
            work_before_life=True, editorial_material=True, explicit_timeline=True))
        with self.assertRaisesRegex(ValueError, "integrated life prompt"):
            ex.load_run(helper.run)

    def test_terminal_sidecar_rejects_apparent_success_even_when_editor_was_off(self):
        for editor in (True, False):
            with self.subTest(editor=editor):
                helper, _, _ = self.make_run(editor=editor)
                ex.write_json(helper.run / "stages" / helper.ident / "editor_conflict.json",
                              {"status": "unresolved_fixed_base_conflict"})
                with self.assertRaisesRegex(ValueError, "terminal editor conflict"):
                    ex.load_run(helper.run)

    def test_explicit_terminal_declaration_cannot_be_hidden_in_accepted_editor(self):
        helper, profile, _ = self.make_run()
        proposal = copy.deepcopy(profile["editor"])
        proposal["unresolved_fixed_conflicts"] = [
            {"ids": ["base:age", "base:occupation"], "reason": "Modellen ifrågasätter kombinationen."}]
        self.replace_stage(helper, "editor", result=proposal)
        self.save_proposal(helper, profile, proposal)
        with self.assertRaisesRegex(ValueError, "terminal editor conflict"):
            ex.load_run(helper.run)

    def test_terminal_conflict_cannot_be_disguised_as_schema_retry_before_success(self):
        helper, profile, _ = self.make_run()
        earlier = copy.deepcopy(profile["editor"])
        earlier["edits"] = [{"id": "occupation", "value": "Ett annat arbete",
                            "reason": "Modellomdöme", "basis": "model_judgment"}]
        self.replace_stage(helper, "editor", drafts=[earlier])
        with self.assertRaisesRegex(ValueError, "terminal editor conflict cannot be accepted or retried"):
            ex.load_run(helper.run)

    def test_empirical_promotion_rejected_after_rehashing_raw_life_and_profile(self):
        helper, profile, _ = self.make_run(modeled_support=True)
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        profile["life_record"]["major_attributes"][0]["origin"] = "empirical_assignment"
        self.replace_stage(helper, "life", result=profile["life_record"])
        helper.save_profile(profile)
        with self.assertRaisesRegex(ValueError, "empirical_assignment cannot promote"):
            ex.load_run(helper.run)

    def test_actual_archived_18_through_23_use_their_original_policy(self):
        for name, expected_n in (("scope18", 5), ("practice19", 6), ("interaction20", 6),
                                 ("relationship21", 3), ("child_health22", 6)):
            run = ROOT / "artifacts/rich" / ("gemma_" + name + "_check")
            before = ex.file_hash(run / "profiles.jsonl")
            with self.subTest(recipe=name):
                bundle = ex.load_run(run)
                self.assertEqual(len(bundle["profiles"]), expected_n)
                self.assertNotIn("life_references", bundle["manifest"]["generation_contract"])
                self.assertEqual(ex.file_hash(run / "profiles.jsonl"), before)
        # .23's cohort remains incomplete. Verify its completed records without
        # claiming that the cohort is exportable or correcting Robin's old label.
        run = ROOT / "artifacts/rich/gemma_family23_check"
        manifest = ex.read_json(run / "manifest.json")
        profiles = ex.read_jsonl(run / "profiles.jsonl")
        for profile in profiles:
            ident = profile["id"]; folder = run / "stages" / ident
            _, life = ex._stage(run, ident, "life", manifest)
            _, prose = ex._stage(run, ident, "prose", manifest)
            ex._revision_route(run, profile, ex.read_json(folder / "candidates.json"), manifest)
            ex._swedish_generation_lineage(profile, folder, manifest, life, prose)
        robin = next(p for p in profiles if p["base"]["name"] == "Robin Johnson")
        self.assertTrue(reliability.empirical_origin_errors(robin["life_record"], robin["selected_components"]))
        with self.assertRaisesRegex(ValueError, "complete sampled cohort"):
            ex.load_run(run)


if __name__ == "__main__":
    unittest.main()
