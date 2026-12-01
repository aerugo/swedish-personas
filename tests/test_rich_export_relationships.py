"""Optional source-axis interpretation survives exact stage replay and export."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_export as ex
import rich_pipeline as rp
import rich_relationships as relationships
import rich_styleguide as sg
import rich_work as work


class RelationshipExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = work.load_assets()

    def make_run(self, *, enabled=True, applicable=True):
        import test_rich_export_integrated as fixture
        from test_rich_relationships import sources
        helper = fixture.IntegratedExportTests()
        helper.assets = self.assets
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        values = copy.deepcopy(fixture.inputs(self.assets))
        row, _, life, _, _ = values
        row["base"]["marital_status"] = "ogift"
        if applicable:
            # Co-residence and self-description are separate observations. This
            # fixture retains its child and chronology while adding an adult.
            additions = sources()
            additions[1]["value"]["household_type"] = "SBMB25"
            additions[1]["value_labels"] = {
                "household_type": {"SBMB25": "sammanboende med barn 0–24 år"}}
            row["components"]["assignments"].extend(additions)
            if enabled:
                life["household"]["members"].append({
                    "id": "r2", "name": "Alex", "relation": "medboende", "age": 39,
                    "co_resident": True, "registered_own_child": False,
                    "household_child_position": False})
                life["household"]["description"] = "Bor med Erik och Alex."
                life["relationship_interpretation"] = {
                    "member_id": "r2", "interpretation": "unresolved", "context": ""}
        with patch.object(fixture, "inputs", return_value=values):
            profile = helper.make_run(relationship_context=enabled)
        manifest = ex.read_json(helper.run / "manifest.json")
        _, life_payload = ex._stage(helper.run, profile["id"], "life", manifest)
        _, prose = ex._stage(helper.run, profile["id"], "prose", manifest)
        return helper, profile, manifest, life_payload, prose

    def test_active_exports_exact_raw_life_and_distinguishes_source_from_interpretation(self):
        helper, profile, manifest, life_payload, prose = self.make_run()
        folder = helper.run / "stages" / profile["id"]
        context = relationships.build_context(profile["base"], profile["selected_components"])
        self.assertEqual(manifest["generation_contract"]["relationship_context"], relationships.VERSION)
        self.assertTrue(context["applicable"])
        self.assertEqual(profile["relationship_context"], context)
        self.assertEqual(ex.read_json(folder / "relationship_context.json"), context)
        self.assertEqual(life_payload["relationship_context"], relationships.prompt_context(context))
        self.assertEqual(profile["selected_components"], profile["initial_components"])
        raw = ex.read_json(folder / "life.attempt1.json")["receipt"]["text"]
        self.assertEqual(json.loads(raw), profile["life_record"])
        fixed = prose["givna_forhallanden"]["liv"]
        self.assertNotIn("description", fixed["household"])
        self.assertNotIn("relationship_interpretation", fixed)
        self.assertEqual(fixed["household"]["members"], profile["life_record"]["household"]["members"])
        self.assertEqual(fixed["timeline"], profile["life_record"]["timeline"])
        self.assertEqual(prose["relationssammanhang"], relationships.writer_context(profile["life_record"], context))
        self.assertEqual(helper.client.calls[-1]["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual(helper.client.calls[-1]["max_tokens"], 8192)
        self.assertEqual(len(helper.client.calls), 3)
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        result = ex.export_run(helper.run, helper.root / "relationships.parquet", allow_development=True)
        self.assertEqual((result["rows"], result["dropped_records"]), (1, 0))
        hub = pq.read_table(helper.root / "relationships_hub.parquet").to_pylist()[0]
        self.assertEqual({field: hub[field] for field in ex.FIELDS}, profile["texts"])
        for field in ex.LISTS:
            self.assertEqual(hub[field], profile[field])
        archive = helper.root / "relationships_rich_run"
        self.assertEqual(ex.load_run(archive)["profiles"], [profile])
        for name in ("relationship_context.json", "life.attempt1.json", "life.json", "prose.attempt1.json"):
            relative = Path("stages") / profile["id"] / name
            self.assertEqual((archive / relative).read_bytes(), (helper.run / relative).read_bytes())
        self.assertEqual(len(helper.client.calls), 3)

    def test_inactive_opt_in_preserves_exact_old_life_and_writer_inputs(self):
        helper, profile, manifest, life_payload, prose = self.make_run(applicable=False)
        self.assertFalse(profile["relationship_context"]["applicable"])
        self.assertNotIn("relationship_context", life_payload)
        self.assertNotIn("relationship_interpretation", profile["life_record"])
        self.assertNotIn("relationssammanhang", prose)
        expected = sg.build_payload(profile["base"], profile["selected_components"], profile["life_record"],
            profile["narrative_selection"]["anchors"], profile["narrative_selection"]["passages"],
            precise=True, scope_clarifications=True, established_work=profile["established_work"],
            entrypoint=profile["entrypoint_plan"])
        self.assertEqual(json.dumps(prose, ensure_ascii=False), json.dumps(expected, ensure_ascii=False))
        self.assertEqual(helper.client.calls[-2]["messages"][0]["content"],
            rp.life_system(work_before_life=True, editorial_material=True, explicit_timeline=True,
                           reliable_references=True))
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])

    def test_self_consistent_source_axis_replacement_is_rejected(self):
        helper, profile, manifest, life_payload, prose = self.make_run()
        folder = helper.run / "stages" / profile["id"]
        original = (folder / "relationship_context.json").read_bytes()
        for change in ("value", "typed_flag"):
            bad = copy.deepcopy(profile)
            axis = bad["relationship_context"]["axes"]["self_described_relationship"]
            if change == "value":
                axis["value"] = "one_relationship"
                axis["provenance"]["value"] = "one_relationship"
            else:
                axis["assigned"] = 1  # Python True == 1 must not bypass typed JSON identity.
            ex.write_json(folder / "relationship_context.json", bad["relationship_context"])
            try:
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "differs from source assignments"):
                    ex._swedish_generation_lineage(bad, folder, manifest, life_payload, prose)
            finally:
                (folder / "relationship_context.json").write_bytes(original)

    def test_request_context_and_fixed_partner_bypass_are_rejected(self):
        helper, profile, manifest, life_payload, prose = self.make_run()
        folder = helper.run / "stages" / profile["id"]
        bad_input = copy.deepcopy(life_payload)
        bad_input["relationship_context"]["axes"]["self_described_relationship"]["value"] = "one_relationship"
        with self.assertRaisesRegex(ValueError, "life relationship context"):
            ex._swedish_generation_lineage(profile, folder, manifest, bad_input, prose)
        bad_profile = copy.deepcopy(profile)
        bad_profile["life_record"]["household"]["members"][-1]["relation"] = "sambo"
        with self.assertRaisesRegex(ValueError, "medboende"):
            ex._swedish_generation_lineage(bad_profile, folder, manifest, life_payload, prose)
        bad_prose = copy.deepcopy(prose)
        bad_prose["givna_forhallanden"]["liv"]["household"]["members"][-1]["co_resident"] = 1
        with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
            ex._swedish_generation_lineage(profile, folder, manifest, life_payload, bad_prose)

    def test_disabled_mode_rejects_undeclared_metadata_without_imposing_new_schema(self):
        helper, profile, manifest, life_payload, prose = self.make_run(enabled=False)
        self.assertNotIn("relationship_context", manifest["generation_contract"])
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        folder = helper.run / "stages" / profile["id"]
        for change in ("profile", "life_input", "interpretation", "sidecar"):
            bad, payload = copy.deepcopy(profile), copy.deepcopy(life_payload)
            if change == "profile":
                bad["relationship_context"] = {}
            elif change == "life_input":
                payload["relationship_context"] = None
            elif change == "interpretation":
                bad["life_record"]["relationship_interpretation"] = {}
            else:
                ex.write_json(folder / "relationship_context.json", {})
            try:
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "undeclared relationship"):
                    ex._swedish_generation_lineage(bad, folder, manifest, payload, prose)
            finally:
                (folder / "relationship_context.json").unlink(missing_ok=True)

    def test_new_extension_cannot_be_claimed_by_old_recipe_or_other_writer_modes(self):
        helper, profile, manifest, life_payload, prose = self.make_run()
        folder = helper.run / "stages" / profile["id"]
        for change in ("recipe", "version", "canonical", "legacy", "implementation"):
            bad = copy.deepcopy(manifest)
            if change == "recipe":
                bad["recipe"] = ex.INTERACTIONS_RECIPE
            elif change == "version":
                bad["generation_contract"]["relationship_context"] = "unknown"
            elif change == "canonical":
                bad["writer_brief"] = "canonical"
            elif change == "legacy":
                del bad["generation_contract"]["writer_style"]
            else:
                del bad["source_code_hashes"]["src/rich_relationships.py"]
            with self.subTest(change=change), self.assertRaises(ValueError):
                ex._swedish_generation_lineage(profile, folder, bad, life_payload, prose)

    def test_actual_complete_scope18_practice19_interaction20_archives_still_replay_exactly(self):
        for name, n in (("scope18", 5), ("practice19", 6), ("interaction20", 6)):
            run = ROOT / "artifacts/rich" / ("gemma_" + name + "_check")
            archive = ROOT / "artifacts/rich" / ("gemma_" + name + "_export/personas_rich_run")
            expected = ex.read_jsonl(run / "profiles.jsonl")
            self.assertEqual(len(expected), n)
            for path in (run, archive):
                with self.subTest(path=path):
                    self.assertEqual(ex.load_run(path)["profiles"], expected)
                    self.assertNotIn("relationship_context", ex.read_json(path / "manifest.json")["generation_contract"])


if __name__ == "__main__":
    unittest.main()
