"""Optional procedural material remains frozen and distinct from sampled facts."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_export as ex
import rich_practices as practices
import rich_work as work


class PracticeExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = work.load_assets()
        cls.library = practices.load_library()

    def make_run(self, *, enabled=True, eligible=True, interactions=False):
        from test_rich_export_integrated import IntegratedExportTests
        helper = IntegratedExportTests()
        helper.assets = self.assets
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        extra = [{"id":"som_book_reading", "value":"at_least_weekly",
                  "origin":"empirical_assignment", "unit":"person",
                  "reference_period":"past 12 months", "source_ids":["offline-test"]}] if eligible else []
        profile = helper.make_run(practice_library=self.library if enabled else None, extra_components=extra,
                                  practice_interactions=interactions)
        manifest = ex.read_json(helper.run / "manifest.json")
        _, life = ex._stage(helper.run, profile["id"], "life", manifest)
        _, prose = ex._stage(helper.run, profile["id"], "prose", manifest)
        return helper, profile, manifest, life, prose

    def test_interaction_mode_exports_exact_frozen_material_without_extra_stage_or_writer_change(self):
        helper, profile, manifest, life, prose = self.make_run(interactions=True)
        expected = practices.choose_practices(profile["base"], profile["selected_components"],
                                              profile["id"], manifest["narrative_seed"], self.library,
                                              interactions=True)
        self.assertIn(manifest["recipe"], ex.INTERACTIONS_RECIPES)
        self.assertEqual(manifest["generation_contract"]["everyday_practices"], practices.INTERACTIONS_VERSION)
        self.assertEqual(manifest["everyday_practices"]["version"], practices.INTERACTIONS_VERSION)
        self.assertEqual(profile["practice_selection"], expected)
        self.assertEqual(life["everyday_practices"], practices.prompt_practices(expected))
        self.assertEqual(len(expected["selected"]), 1)
        interaction = expected["selected"][0]["optional_interaction"]
        self.assertEqual(interaction["origin"], "fictional_possibility_not_source_observation")
        self.assertTrue(interaction["text_sv"].strip())
        self.assertNotIn("everyday_practices", prose)
        self.assertEqual(profile["selected_components"], profile["initial_components"])
        self.assertEqual(len(helper.client.calls), 3)
        historical = ex.read_json(ROOT / "artifacts/rich/gemma_practice19_check/manifest.json")
        self.assertEqual(manifest["writer_contract"], historical["writer_contract"])
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        result = ex.export_run(helper.run, helper.root / "interactions.parquet", allow_development=True)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["dropped_records"], 0)
        archive = helper.root / "interactions_rich_run"
        self.assertEqual(ex.load_run(archive)["profiles"], [profile])
        for relative in ("inputs/practice_library.json", "profiles.jsonl",
                         "stages/" + profile["id"] + "/practice_selection.json",
                         "stages/" + profile["id"] + "/life.attempt1.json"):
            self.assertEqual((archive / relative).read_bytes(), (helper.run / relative).read_bytes())
        self.assertEqual(len(helper.client.calls), 3)

    def test_interaction_mode_rejects_old_recipe_mixed_versions_and_self_consistent_card_replacement(self):
        helper, profile, manifest, life, prose = self.make_run(interactions=True)
        for boundary in ("old_recipe", "library_version", "generation_version"):
            bad = copy.deepcopy(manifest)
            if boundary == "old_recipe":
                bad["recipe"] = ex.PRACTICES_RECIPE
            elif boundary == "library_version":
                bad["everyday_practices"] = practices.library_contract(self.library)
            else:
                bad["generation_contract"]["everyday_practices"] = practices.VERSION
            with self.subTest(boundary=boundary), self.assertRaises(ValueError):
                ex._practice_library(helper.run, bad)
        folder = helper.run / "stages" / profile["id"]
        original = (folder / "practice_selection.json").read_bytes()
        # Matching profile/sidecar/prompt cannot silently replace the frozen
        # optional interaction or mislabel it as an empirical source observation.
        for change in ("text_sv", "origin"):
            bad = copy.deepcopy(profile)
            interaction = bad["practice_selection"]["selected"][0]["optional_interaction"]
            interaction[change] = ("Ett annat händelseförlopp." if change == "text_sv" else "empirical_assignment")
            ex.write_json(folder / "practice_selection.json", bad["practice_selection"])
            bad_life = copy.deepcopy(life)
            if change == "text_sv":
                bad_life["everyday_practices"] = practices.prompt_practices(bad["practice_selection"])
            try:
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "practice selection"):
                    ex._swedish_generation_lineage(bad, folder, manifest, bad_life, prose)
            finally:
                (folder / "practice_selection.json").write_bytes(original)

    def test_real_complete_practice19_run_and_export_archive_replay_exactly(self):
        run = ROOT / "artifacts/rich/gemma_practice19_check"
        archive = ROOT / "artifacts/rich/gemma_practice19_export/personas_rich_run"
        profiles = ex.read_jsonl(run / "profiles.jsonl")
        self.assertEqual(len(profiles), 6)
        for path in (run, archive):
            with self.subTest(path=path):
                self.assertEqual(ex.load_run(path)["profiles"], profiles)
                manifest = ex.read_json(path / "manifest.json")
                self.assertEqual(manifest["recipe"], ex.PRACTICES_RECIPE)
                self.assertEqual(manifest["generation_contract"]["everyday_practices"], practices.VERSION)
                for profile in profiles:
                    expected = practices.choose_practices(profile["base"], profile["selected_components"],
                                                          profile["id"], manifest["narrative_seed"],
                                                          ex._practice_library(path, manifest))
                    self.assertEqual(expected, profile["practice_selection"])
                    self.assertTrue(all("optional_interaction" not in item for item in expected["selected"]))

    def test_actual_enabled_pipeline_exports_frozen_library_and_exact_profiles(self):
        helper, profile, manifest, life, prose = self.make_run()
        expected = practices.choose_practices(profile["base"], profile["selected_components"],
                                              profile["id"], manifest["narrative_seed"], self.library)
        self.assertEqual(profile["practice_selection"], expected)
        self.assertEqual(len(expected["selected"]), 1)
        self.assertEqual(life["everyday_practices"], practices.prompt_practices(expected))
        self.assertNotIn("everyday_practices", prose)
        self.assertEqual(profile["selected_components"], profile["initial_components"])
        self.assertEqual(len(helper.client.calls), 3)

        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        result = ex.export_run(helper.run, helper.root / "practices.parquet", allow_development=True)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["dropped_records"], 0)
        archive = helper.root / "practices_rich_run"
        self.assertEqual((archive / "inputs/practice_library.json").read_bytes(),
                         (helper.run / "inputs/practice_library.json").read_bytes())
        self.assertEqual(ex.load_run(archive)["profiles"], [profile])
        self.assertEqual(len(helper.client.calls), 3)

    def test_enabled_no_eligible_card_is_still_complete_without_invented_activity(self):
        helper, profile, manifest, life, prose = self.make_run(eligible=False)
        self.assertEqual(profile["practice_selection"]["status"], "no_eligible_card")
        self.assertEqual(profile["practice_selection"]["selected"], [])
        self.assertEqual(profile["selected_components"], profile["initial_components"])
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        self.assertEqual(len(helper.client.calls), 3)

    def test_disabled_and_archived_runs_reject_undeclared_practice_inputs(self):
        helper, profile, manifest, life, prose = self.make_run(enabled=False)
        self.assertNotIn("everyday_practices", manifest)
        self.assertNotIn("everyday_practices", manifest["generation_contract"])
        self.assertNotIn("practice_selection", profile)
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        folder = helper.run / "stages" / profile["id"]
        for boundary in ("profile", "sidecar", "life", "manifest", "library"):
            bad_profile, bad_manifest, bad_life = copy.deepcopy(profile), copy.deepcopy(manifest), copy.deepcopy(life)
            if boundary == "profile":
                bad_profile["practice_selection"] = {}
            elif boundary == "sidecar":
                ex.write_json(folder / "practice_selection.json", {})
            elif boundary == "life":
                bad_life["everyday_practices"] = {}
            elif boundary == "manifest":
                bad_manifest["everyday_practices"] = practices.library_contract(self.library)
            else:
                practices.freeze_library(helper.run, self.library)
            try:
                with self.subTest(boundary=boundary), self.assertRaisesRegex(ValueError, "[Uu]ndeclared everyday"):
                    ex._swedish_generation_lineage(bad_profile, folder, bad_manifest, bad_life, prose)
            finally:
                for path in (folder / "practice_selection.json", helper.run / "inputs/practice_library.json"):
                    path.unlink(missing_ok=True)

    def test_enabled_contract_library_and_selection_cannot_be_self_consistently_substituted(self):
        helper, profile, manifest, life, prose = self.make_run()
        folder = helper.run / "stages" / profile["id"]
        plan_path = folder / "practice_selection.json"
        original_plan = plan_path.read_bytes()
        # Agreeing profile and sidecar still have to match deterministic selection.
        bad_profile = copy.deepcopy(profile)
        bad_profile["practice_selection"]["unexpected_choice"] = "different material"
        ex.write_json(plan_path, bad_profile["practice_selection"])
        try:
            with self.assertRaisesRegex(ValueError, "practice selection"):
                ex._swedish_generation_lineage(bad_profile, folder, manifest, life, prose)
        finally:
            plan_path.write_bytes(original_plan)
        bad_life = copy.deepcopy(life)
        bad_life["everyday_practices"] = {"replacement": "unlogged procedure"}
        with self.assertRaisesRegex(ValueError, "practice selection"):
            ex._swedish_generation_lineage(profile, folder, manifest, bad_life, prose)
        path = helper.run / "inputs/practice_library.json"
        original_library = path.read_bytes()
        path.write_bytes(original_library + b"\n")
        try:
            with self.assertRaises(ValueError):
                ex.load_run(helper.run)
            # Updating the declared raw library hash is insufficient: the saved
            # selection and original model input are bound to the old library.
            changed = practices.load_library(path)
            bad_manifest = copy.deepcopy(manifest)
            bad_manifest["everyday_practices"] = practices.library_contract(changed)
            with self.assertRaisesRegex(ValueError, "practice selection"):
                ex._swedish_generation_lineage(profile, folder, bad_manifest, life, prose)
        finally:
            path.write_bytes(original_library)
        for replacement in (None, "unsupported-version"):
            bad_manifest = copy.deepcopy(manifest)
            bad_manifest["generation_contract"]["everyday_practices"] = replacement
            with self.subTest(version=replacement), self.assertRaises(ValueError):
                ex._practice_library(helper.run, bad_manifest)
        missing = copy.deepcopy(manifest)
        missing.pop("everyday_practices")
        with self.assertRaises((ValueError, TypeError)):
            ex._practice_library(helper.run, missing)

    def test_real_complete_scope18_archive_still_loads_without_practices(self):
        run = ROOT / "artifacts/rich/gemma_scope18_check"
        profiles = ex.read_jsonl(run / "profiles.jsonl")
        self.assertEqual(len(profiles), 5)
        self.assertEqual(ex.load_run(run)["profiles"], profiles)
        manifest = ex.read_json(run / "manifest.json")
        manifest["generation_contract"]["everyday_practices"] = practices.VERSION
        manifest["everyday_practices"] = practices.library_contract(self.library)
        with self.assertRaisesRegex(ValueError, "recipe 0.19"):
            ex._practice_library(run, manifest)


if __name__ == "__main__":
    unittest.main()
