"""Export actual offline stage executions; no inference mocks or acceptance claims."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_export as ex
import rich_pipeline as rp
import rich_styleguide as sg
import rich_work as rw
from rich_run_inputs import request_policy, freeze_request_inputs
from test_rich_styleguide import raw_prose
from test_rich_work import inputs


class PipelineClient:
    model = "offline-work-export-test"
    url = "offline://work-export-test"

    def __init__(self, life, work, invalid_first=False):
        self.life, self.work, self.invalid_first, self.calls = life, work, invalid_first, []

    def chat(self, messages, **options):
        system = messages[0]["content"]
        if system == rw.SYSTEM:
            result = self.work
            if self.invalid_first:
                if self.invalid_first == "semantic":
                    result = copy.deepcopy(self.work)
                    result["tasks"][0]["task_id"] = "not-in-catalogue"
                else:
                    result = "{invalid"
                self.invalid_first = False
        elif system.startswith("Du bygger ett rikt livsunderlag"):
            result = self.life
        elif system in (sg.SYSTEM, sg.SYSTEM_V3, rp.WRITER_SYSTEM):
            result = raw_prose()
        else:
            raise AssertionError("Unexpected extra stage")
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append(request)
        return {"text": result if isinstance(result, str) else json.dumps(result, ensure_ascii=False),
                "model": self.model, "endpoint": self.url, "request": request,
                "request_sha256": hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}


class IntegratedExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = rw.load_assets()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.run = self.root / "run"
        self.run.mkdir()

    def make_run(self, *, mismatch=False, material=True, unknown=False, invalid_first=False, style=sg.STYLE,
                 work_mode=True, assets=None, context_refs=False, writer_brief="full", practice_library=None,
                 extra_components=(), practice_interactions=False, relationship_context=False,
                 recipe=rp.RECIPE, origin_mismatch=False):
        assets = assets or self.assets
        row, _, life, _, work = inputs(assets)
        row["recipe"] = recipe
        if origin_mismatch:
            assignment = row["components"]["assignments"][0]
            assignment["origin"] = "model_prior_assignment"
            life["major_attributes"][0] = {
                "attribute": "kyrkomedlemskap", "value": str(assignment["value"]),
                "origin": "empirical_assignment", "component_ids": [assignment["id"]],
                "reason": "Från den tilldelade komponenten."}
        row["components"]["assignments"].extend(copy.deepcopy(extra_components))
        if unknown:
            row["base"].update(occupation_code=None, occupation=None, employment_status=None)
        row["base"].update(first_name="Test", last_name="Andersson", lan="Skåne", country="Sverige")
        registry = {"version": "explicit-offline-test", "sources": {}}
        row["registry_sha256"] = ex.digest(registry)
        life["details"][1]["entrypoint_candidate"] = True
        if context_refs:
            life["details"][2]["anchor_ids"] = ["r1"]
            life["details"][3]["anchor_ids"] = ["established_work"]
            life["timeline"].append({"age": 20, "event": "Flyttade till en annan lägenhet.", "family_event": None})
        if mismatch:
            work = {"status": "catalogue_role_mismatch", "reason": "Färre än fyra uppgifter passar den givna verksamheten.",
                    "constraint_refs": ["base:industry"], "compatible_task_ids": []}
        client = PipelineClient(life, work, invalid_first)
        hashes = rp.source_code_hashes()
        manifest = {"recipe": recipe, "n": 1, "editor": "off", "model": client.model, "review_model": None,
                    "request_policy": request_policy(client.model),
                    "source_input_hashes": {},
                    "source_code_hashes": hashes, "registry_sha256": ex.digest(registry),
                    "sample_sha256": ex.digest([row]), "narrative_seed": 31,
                    "generation_contract": rp.generation_contract(style, work_before_life=work_mode,
                        editorial_material=material, writer_brief=writer_brief,
                        everyday_practices=practice_library is not None,
                        practice_interactions=practice_interactions, relationship_context=relationship_context,
                        recipe=recipe),
                    "writer_style": style, "writer_contract": rp.writer_contract(style,
                        integrated=work_mode or material, brief=writer_brief)}
        if writer_brief != "full":
            manifest["writer_brief"] = writer_brief
        if practice_library is not None:
            from rich_practices import freeze_library
            manifest["everyday_practices"] = freeze_library(self.run, practice_library,
                                                           interactions=practice_interactions)
        freeze_request_inputs(self.run, manifest["request_policy"])
        if work_mode:
            manifest["prelife_work"] = rw.assets_contract(assets)
            rw.freeze_inputs(self.run, assets)
        for path, sha in hashes.items():
            target = self.run / "code_snapshot" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / path).read_bytes())
            self.assertEqual(ex.file_hash(target), sha)
        for name, value in (("manifest", manifest), ("registry", registry), ("sampled", [row]), ("failures", [])):
            ex.write_json(self.run / (name + ".json"), value)
        profile = rp.run_person(row, self.run, client, editor=False, narrative_seed=31,
                                writer_style=style, work_assets=assets if work_mode else None,
                                life_material="concrete-notes" if material else "connected", writer_brief=writer_brief,
                                practice_library=practice_library, practice_interactions=practice_interactions,
                                relationship_context=relationship_context, recipe=recipe)
        self.save_profile(profile)
        self.ident, self.profile, self.client = profile["id"], profile, client
        return profile

    def save_profile(self, profile):
        (self.run / "profiles.jsonl").write_text(json.dumps(profile, ensure_ascii=False) + "\n")

    def test_writer_lineage_accepts_declared_naming_contract_and_rejects_mismatch(self):
        # Name reconstruction has separate tests. This exercises the writer's
        # contract gate, which previously rejected the valid new naming key.
        from rich_name_dependencies import KEY, VERSION
        from rich_name_evidence_sampler import KEY as EKEY, VERSION as EVERSION
        profile = self.make_run(writer_brief="budget-canonical", context_refs=True)
        original_manifest = ex.read_json(self.run / "manifest.json")
        folder = self.run / "stages" / self.ident
        life = json.loads(self.client.calls[-2]["messages"][1]["content"])
        prose = json.loads(self.client.calls[-1]["messages"][1]["content"])
        for model, key, version in (("dependent", KEY, VERSION), ("evidence", EKEY, EVERSION)):
            manifest = copy.deepcopy(original_manifest)
            manifest["name_model"] = model
            manifest["generation_contract"][key] = version
            profile["generation_contract"] = copy.deepcopy(manifest["generation_contract"])
            ex._swedish_generation_lineage(profile, folder, manifest, life, prose)
            for field, value in (("name_model", "independent"), ("version", "unrecognized")):
                broken = copy.deepcopy(manifest)
                if field == "version":
                    broken["generation_contract"][key] = value
                else:
                    broken[field] = value
                with self.subTest(model=model, field=field), self.assertRaises(ValueError):
                    ex._swedish_generation_lineage(profile, folder, broken, life, prose)

    def test_budget_writer_reconstructs_selection_and_rejects_tampering(self):
        profile = self.make_run(writer_brief="budget-canonical", context_refs=True)
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])
        path = self.run / "stages" / self.ident / "writer_budget_selection.json"
        selection = ex.read_json(path)
        self.assertEqual(selection["selected"], "full")
        self.assertIsNone(selection["full_budget"])
        selection["selected"] = "canonical"
        ex.write_json(path, selection)
        with self.assertRaisesRegex(ValueError, "writer budget selection"):
            ex.load_run(self.run)

    def test_budget_writer_uses_configured_budget_during_export_reconstruction(self):
        from rich_request_budget import MODEL
        from inference_client import NVIDIA_URL
        with patch.object(PipelineClient, "model", MODEL), patch.object(PipelineClient, "url", NVIDIA_URL):
            profile = self.make_run(writer_brief="budget-canonical")
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])
        path = self.run / "stages" / self.ident / "writer_budget_selection.json"
        selection = ex.read_json(path)
        self.assertTrue(selection["full_budget"]["dispatch_allowed"])
        self.assertEqual(selection["selected"], "full")
        selection["full_budget"]["estimated_prompt_tokens"] += 1
        ex.write_json(path, selection)
        with self.assertRaisesRegex(ValueError, "writer budget selection"):
            ex.load_run(self.run)

    def test_adjacent_pipeline_preserves_work_entrypoint_and_exported_fields(self):
        from rich_statistical_brief import expand_statistics
        from rich_styleguide import build_payload
        profile = self.make_run(writer_brief="adjacent", context_refs=True)
        self.assertEqual(len(self.client.calls), 3)
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])
        actual = json.loads(self.client.calls[-1]["messages"][1]["content"])
        full = build_payload(profile["base"], profile["selected_components"], profile["life_record"],
            profile["narrative_selection"]["anchors"], profile["narrative_selection"]["passages"],
            established_work=profile["established_work"], entrypoint=profile["entrypoint_plan"], precise=True,
            scope_clarifications=True)
        self.assertEqual(expand_statistics(actual), full["statistiska_ramar"])
        self.assertEqual({k:v for k,v in actual.items() if k != "statistiska_ramar"},
                         {k:v for k,v in full.items() if k != "statistiska_ramar"})
        result = ex.export_run(self.run, self.root / "adjacent.parquet", allow_development=True)
        self.assertEqual(result["dropped_records"], 0)
        self.assertEqual(len(self.client.calls), 3)
        hub = pq.read_table(self.root / "adjacent_hub.parquet").to_pylist()[0]
        self.assertEqual({f:hub[f] for f in ex.FIELDS}, profile["texts"])
        for field in ex.LISTS:
            self.assertEqual(hub[field], profile[field])
        self.assertEqual(hub["work_tasks"], profile["established_work"]["work"]["tasks"])

    def test_actual_new_pipeline_exports_exact_work_and_all_texts_without_new_calls(self):
        profile = self.make_run(invalid_first=True)
        self.assertEqual(len(self.client.calls), 4)

        bundle = ex.load_run(self.run)
        self.assertEqual(bundle["profiles"], [profile])
        output = self.root / "personas.parquet"
        result = ex.export_run(self.run, output, allow_development=True)
        self.assertEqual(len(self.client.calls), 4)
        self.assertEqual(result["work_profile_count"], 1)
        self.assertEqual(result["dropped_records"], 0)
        hub = pq.read_table(self.root / "personas_hub.parquet").to_pylist()[0]
        self.assertEqual({f: hub[f] for f in ex.FIELDS}, profile["texts"])
        for field in ex.LISTS:
            self.assertEqual(hub[field], profile[field])
        self.assertEqual(hub["work_tasks"], profile["established_work"]["work"]["tasks"])
        self.assertTrue((self.root / "personas_rich_run/prelife_work_inputs/catalogue.parquet").is_file())
        self.assertEqual(ex.load_run(self.root / "personas_rich_run")["profiles"], [profile])
        with self.assertRaisesRegex(ValueError, "immutable work before life"):
            ex.generate_work(self.run, self.client)
        self.assertEqual(len(self.client.calls), 4)

    def test_work_schema_retry_preserves_raw_response_and_replays_compact_draft(self):
        from rich_request_representation import assistant_text
        profile = self.make_run(invalid_first="semantic")
        first = ex.read_json(self.run / "stages" / self.ident / "work.attempt1.json")["receipt"]["text"]
        self.assertNotEqual(first, assistant_text(first))
        self.assertEqual(self.client.calls[1]["messages"][2]["content"], assistant_text(first))
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])
        self.assertEqual(len(self.client.calls), 4)
        self.assertEqual(ex.read_json(self.run / "stages" / self.ident / "work.attempt1.json")["receipt"]["text"], first)

    def test_work_only_route_and_legacy_writer_replay(self):
        profile = self.make_run(material=False, style="legacy")
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])

    def test_gemma_delivery_preserves_context_assets_and_source_extracts(self):
        from rich_request_budget import MODEL
        from inference_client import NVIDIA_URL
        with patch.object(PipelineClient, "model", MODEL), patch.object(PipelineClient, "url", NVIDIA_URL):
            profile = self.make_run()
        source = self.run / "source_inputs/evidence.json"
        source.parent.mkdir()
        source.write_text('{"offline_test":true}')
        manifest = ex.read_json(self.run / "manifest.json")
        manifest["source_input_hashes"] = {"evidence.json": ex.file_hash(source)}
        ex.write_json(self.run / "manifest.json", manifest)
        ex.export_run(self.run, self.root / "assets.parquet", allow_development=True)
        archive = self.root / "assets_rich_run"
        self.assertEqual(ex.load_run(archive)["profiles"], [profile])
        self.assertEqual((archive / "source_inputs/evidence.json").read_bytes(), source.read_bytes())
        for path in (self.run / "request_budget_inputs").rglob("*"):
            if path.is_file():
                self.assertEqual((archive / path.relative_to(self.run)).read_bytes(), path.read_bytes())

    def test_material_only_route_requires_no_work_inputs(self):
        profile = self.make_run(work_mode=False)
        self.assertEqual(len(self.client.calls), 2)
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])

    def test_unknown_occupation_is_explicit_without_work_inference(self):
        profile = self.make_run(unknown=True)
        self.assertEqual(len(self.client.calls), 2)
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])
        result = ex.export_run(self.run, self.root / "unknown.parquet", allow_development=True)
        self.assertEqual(result["work_profile_count"], 0)
        self.assertEqual(result["rows"], 1)

    def test_mismatch_keeps_person_in_development_and_blocks_acceptance(self):
        profile = self.make_run(mismatch=True)
        result = ex.export_run(self.run, self.root / "mismatch.parquet", allow_development=True)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["work_profile_count"], 0)
        self.assertTrue(any("four compatible" in issue for issue in result["acceptance_issues"]))
        with self.assertRaisesRegex(ValueError, "four compatible"):
            ex.export_run(self.run, self.root / "accepted.parquet")
        self.assertEqual(profile["work_record"]["status"], "catalogue_role_mismatch")

    def test_changed_prior_failed_receipt_is_rejected(self):
        self.make_run(invalid_first=True)
        path = self.run / "stages" / self.ident / "work.attempt1.json"
        value = ex.read_json(path)
        value["receipt"]["text"] = "{}"
        ex.write_json(path, value)
        with self.assertRaisesRegex(ValueError, "stage request replay differs at work.attempt2"):
            ex.load_run(self.run)

    def test_targeted_development_selection_never_claims_population_acceptance(self):
        profile = self.make_run()
        manifest_path = self.run / "manifest.json"
        manifest = ex.read_json(manifest_path)
        manifest["development_selection"] = {"source_pool_size": 48, "full_pool_sha256": "a" * 64,
                                             "indices": [3], "selected_ids": [profile["id"]]}
        ex.write_json(manifest_path, manifest)
        bundle = ex.load_run(self.run)
        self.assertEqual(bundle["profiles"], [profile])
        issue = "targeted-development-selection: selected cases are not a population or validation cohort"
        self.assertIn(issue, bundle["acceptance_issues"])
        result = ex.export_run(self.run, self.root / "selected.parquet", allow_development=True)
        self.assertIn(issue, result["acceptance_issues"])
        self.assertEqual(result["rows"], 1)
        with self.assertRaisesRegex(ValueError, "targeted-development-selection"):
            ex.export_run(self.run, self.root / "accepted.parquet")

    def test_changed_canonical_role_is_rejected_even_when_profile_and_sidecar_agree(self):
        profile = self.make_run()
        profile["work_record"]["work"]["job_title"] = "Different role"
        ex.write_json(self.run / "stages" / self.ident / "work_record.json", profile["work_record"])
        self.save_profile(profile)
        with self.assertRaisesRegex(ValueError, "canonical work record"):
            ex.load_run(self.run)

    def test_downstream_override_and_frozen_asset_tampering_are_rejected(self):
        self.make_run()
        with self.assertRaisesRegex(ValueError, "downstream work ledger"):
            ex.export_run(self.run, self.root / "out.parquet", allow_development=True,
                          work_path=self.root / "unrelated.jsonl")
        path = self.run / "prelife_work_inputs/taxonomy.json"
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            ex.load_run(self.run)

    def test_changed_entrypoint_sidecar_and_profile_cannot_retarget_opening(self):
        profile = self.make_run()
        profile["entrypoint_plan"]["selected"]["text"] = "An invented replacement opening"
        ex.write_json(self.run / "stages" / self.ident / "narrative_entrypoint.json", profile["entrypoint_plan"])
        self.save_profile(profile)
        with self.assertRaisesRegex(ValueError, "entrypoint lineage"):
            ex.load_run(self.run)

    def test_changed_shared_context_is_rejected(self):
        profile = self.make_run()
        profile["established_work"]["work"]["workplace"] = "An unrelated workplace"
        self.save_profile(profile)
        with self.assertRaisesRegex(ValueError, "identical established work"):
            ex.load_run(self.run)

    def test_declared_context_references_export_without_promoting_fiction(self):
        profile = self.make_run(context_refs=True)
        self.assertEqual(profile["generation_contract"]["life_validation"], rp.LIFE_VALIDATION_VERSION)
        self.assertEqual(ex.load_run(self.run)["profiles"], [profile])
        for detail in profile["life_record"]["details"][2:4]:
            self.assertEqual(detail["origin"], "fictional_elaboration")
        result = ex.export_run(self.run, self.root / "context.parquet", allow_development=True)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["work_profile_count"], 1)
        self.assertEqual(len(self.client.calls), 3)

    def test_new_recipe_cannot_omit_its_validation_contract(self):
        self.make_run()
        path = self.run / "manifest.json"
        value = ex.read_json(path)
        value["generation_contract"].pop("life_validation")
        ex.write_json(path, value)
        with self.assertRaisesRegex(ValueError, "generation_contract"):
            ex.load_run(self.run)

    def test_final_life_reference_is_checked_again_at_export(self):
        profile = self.make_run()
        profile["life_record"]["details"][2]["anchor_ids"] = ["not_an_existing_person"]
        self.save_profile(profile)
        with self.assertRaisesRegex(ValueError, "invalid declared life-reference contract"):
            ex.load_run(self.run)

    def test_current_export_rechecks_timeline_shape_and_keeps_complete_cohort_gate(self):
        profile = self.make_run()
        profile["life_record"]["timeline"] = [{"age": 20, "event": {"type": "birth", "person_id": "self"}}]
        self.save_profile(profile)
        with self.assertRaisesRegex(ValueError, "invalid declared life-reference contract"):
            ex.load_run(self.run)
        (self.run / "profiles.jsonl").write_text("")
        with self.assertRaisesRegex(ValueError, "missing or unsafe IDs|complete sampled cohort"):
            ex.export_run(self.run, self.root / "partial.parquet", allow_development=True)

    def test_current_recipe_requires_new_life_validation_policy(self):
        profile = self.make_run()
        manifest = ex.read_json(self.run / "manifest.json")
        manifest["generation_contract"]["life_validation"] = "context-references-0.1"
        profile["generation_contract"] = copy.deepcopy(manifest["generation_contract"])
        self.save_profile(profile)
        ex.write_json(self.run / "manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "generation_contract"):
            ex.load_run(self.run)


if __name__ == "__main__":
    unittest.main()
