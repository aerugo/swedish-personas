import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from rich_crime_history import PARENT, FRAUD
from rich_pipeline import (sample_rich, generation_contract, edited_assignments,
                           source_code_hashes, JOINT_PERSONALITY_RECIPE, HISTORY_PERSONALITY_RECIPE)
from rich_personality_history_integration import (prepare, history_bundle, validate_row,
                                                  reconstruct, LOCK, MODELS)
from rich_personality_joint import JointPersonalitySampler
from rich_personality_aspects import load_model

ROOT = Path(__file__).resolve().parents[1]
IDS = {"personality_big_five", "personality_bfas_aspects"}


class HistoryIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.registry = sample_rich(64, 2026112998, recipe=HISTORY_PERSONALITY_RECIPE)
        cls.baseline, _ = sample_rich(64, 2026112998, recipe=JOINT_PERSONALITY_RECIPE)
        module = cls.registry["personality_joint_module"]
        joint = JointPersonalitySampler(module["target_weights"], strength=1,
            target_scope=module["target"]["target_scope"])
        cls.sampler = prepare(joint, copy.deepcopy(cls.registry))
        cls.aspects = load_model()
        cls.linked = [r for r in cls.rows if r["components"]["personality_history_receipt"]["status"] == "conditioned_research"]

    @staticmethod
    def profile(row):
        c = row["components"]
        return {"initial_components": copy.deepcopy(c["assignments"]),
                "selected_components": copy.deepcopy(c["assignments"]),
                "personality_joint_receipt": c["personality_joint_receipt"],
                "personality_history_receipt": c["personality_history_receipt"]}

    def test_actual_foundation_and_fallbacks_unchanged(self):
        self.assertTrue(self.linked)
        states = set()
        fallbacks = 0
        for row, old in zip(self.rows, self.baseline):
            self.assertEqual(row["base"], old["base"])
            a, b = row["components"], old["components"]
            self.assertEqual(history_bundle(a["assignments"]), history_bundle(b["assignments"]))
            for x, y in zip(a["assignments"], b["assignments"]):
                if x["id"] not in IDS | {PARENT, FRAUD}:
                    self.assertEqual(x, y)
            if a["personality_history_receipt"]["status"] == "conditioned_research":
                states.add(a["personality_history_receipt"]["observed_history"])
                self.assertEqual(len(next(x for x in a["assignments"] if x["id"] == "personality_bfas_aspects")["value"]), 10)
            else:
                fallbacks += 1
                for key in ("assignments", "personality_receipt", "aspect_receipt", "personality_joint_receipt"):
                    self.assertEqual(a.get(key), b.get(key))
            validate_row(row, self.profile(row), self.sampler, self.aspects)
        self.assertEqual(states, {"yes", "no"})
        self.assertGreater(fallbacks, 0)

    def test_editor_cannot_invalidate_conditioning_and_export_detects_changes(self):
        row = self.linked[0]
        for ident in (PARENT, FRAUD):
            proposal = {"classification": "very_unlikely", "reason": "test",
                "edits": [{"id": ident, "value": "no", "reason": "test", "basis": "model_judgment"}]}
            with self.assertRaisesRegex(ValueError, "fixed"):
                edited_assignments(row["components"]["assignments"], proposal)
            profile = self.profile(row)
            next(a for a in profile["selected_components"] if a["id"] == ident)["value"] = "tampered"
            with self.assertRaisesRegex(ValueError, "conditioning history"):
                validate_row(row, profile, self.sampler, self.aspects)
        for target in ("personality_big_five", "personality_bfas_aspects"):
            profile = self.profile(row)
            value = next(a for a in profile["selected_components"] if a["id"] == target)["value"]
            value[next(iter(value))] += 1
            with self.assertRaisesRegex(ValueError, "personality changed"):
                validate_row(row, profile, self.sampler, self.aspects)

    def test_sources_contract_and_frozen_reconstruction(self):
        contract = generation_contract(recipe=HISTORY_PERSONALITY_RECIPE)
        self.assertIn("personality_history", contract)
        self.assertNotIn("personality_history", generation_contract(recipe=JOINT_PERSONALITY_RECIPE))
        inputs = dict(self.registry["input_hashes"])
        inputs.update(json.loads((ROOT / "data/grounded_sources/manifest.json").read_text())["files"])
        inputs["data/grounded_sources/manifest.json"] = "copied_for_test"
        manifest = {"source_input_hashes": inputs, "source_code_hashes": source_code_hashes()}
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            for relative in inputs:
                dest = run / "source_inputs" / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, dest)
            sampler, aspects = reconstruct(run, manifest, self.registry)
            validate_row(self.linked[0], self.profile(self.linked[0]), sampler, aspects)
            registry = copy.deepcopy(self.registry)
            registry["personality_history_module"]["sampler"]["coefficient"] *= 2
            with self.assertRaisesRegex(ValueError, "receipt differs"):
                reconstruct(run, manifest, registry)
            (run / "source_inputs" / next(iter(MODELS))).write_text("{}")
            with self.assertRaises(ValueError):
                reconstruct(run, manifest, self.registry)


if __name__ == "__main__":
    unittest.main()
