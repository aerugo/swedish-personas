"""Real-pipeline housing integration against the frozen pre-housing cohort."""
import copy
import json
import random
import sys
import unittest
from provenance_parity import refresh_implementation_provenance
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_pipeline as rp
from rich_housing import HousingSampler, COMPONENT_ID, SOURCE_ID, ASSUMPTIONS
from rich_salience import anchor_selection

BASELINE = ROOT / "artifacts/rich/housing_integration_baseline_2026_11_29.json"


def serialized(value):
    # The frozen JSON normalizes Python tuple/list representation; keep JSON
    # types exact rather than relying on False == 0 or 1 == 1.0 comparisons.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def remove_housing(row):
    row = copy.deepcopy(row)
    components = row["components"]
    new = components["assignments"].pop()
    if new["id"] != COMPONENT_ID:
        raise AssertionError("Housing must be the only appended assignment")
    suffix = components["assumptions"][-len(ASSUMPTIONS):]
    if suffix != list(ASSUMPTIONS):
        raise AssertionError("Only the exact housing assumptions may be removed")
    del components["assumptions"][-len(ASSUMPTIONS):]
    components.pop("housing_receipt")
    row.pop("recipe")
    row.pop("registry_sha256")
    return row


class HousingIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = json.loads(BASELINE.read_text())
        cls.seed = cls.baseline["seed"]
        cls.rows, cls.registry = rp.sample_rich(30, cls.seed, include_child_health=False, include_child_family=False)
        cls.housing = HousingSampler()

    def test_all_thirty_prior_draws_and_receipts_are_exactly_preserved(self):
        self.assertEqual(self.seed, 2026112803)
        self.assertEqual(len(self.baseline["rows"]), len(self.rows))
        for old, new in zip(self.baseline["rows"], self.rows):
            before = refresh_implementation_provenance(old, self.baseline["registry"])
            before.pop("recipe")
            before.pop("registry_sha256")
            self.assertEqual(serialized(remove_housing(new)), serialized(before), old["id"])
            self.assertEqual(new["recipe"], rp.RECIPE)
            self.assertEqual(new["registry_sha256"], rp.digest(self.registry))
            self.assertEqual(len(new["components"]["assignments"]), len(old["components"]["assignments"]) + 1)

    def test_registry_additions_are_limited_to_housing_evidence_and_contract(self):
        cleaned = copy.deepcopy(self.registry)
        module = cleaned.pop("housing_module")
        self.assertEqual(module["rng_scope"], "rich-housing:{seed}:{persona_uuid}")
        self.assertEqual(module["sampling_unit"], "person")
        self.assertEqual(module["components"][0]["id"], COMPONENT_ID)
        self.assertEqual(cleaned["sources"].pop(SOURCE_ID), self.housing.sources[SOURCE_ID])
        for path, sha in self.housing.input_hashes.items():
            self.assertEqual(cleaned["input_hashes"].pop(path), sha)
        self.assertEqual(serialized(cleaned), serialized(refresh_implementation_provenance(self.baseline["registry"], self.baseline["registry"])))

    def test_every_housing_assignment_replays_from_its_own_recorded_stream(self):
        for row in self.rows:
            scope = f"rich-housing:{self.seed}:{row['id']}"
            expected = self.housing.sample(row["base"], random.Random(scope))
            receipt = row["components"]["housing_receipt"]
            self.assertEqual(receipt, {**expected["receipt"], "rng_scope": scope})
            self.assertEqual(row["components"]["assignments"][-1], expected["assignments"][0])
            self.assertEqual(receipt["rng_draws"], 1)
            self.assertEqual(receipt["input_hashes"], self.housing.input_hashes)
            self.assertEqual(receipt["coordinates"]["Region"], row["base"]["county_code"])
            self.assertEqual(receipt["coordinates"]["Kon"], row["base"]["registered_sex_code"])
            self.assertEqual(receipt["state_sum"] - receipt["published_total"], receipt["sum_minus_published_total"])

    def test_unknown_housing_is_silent_without_becoming_absence_or_a_rare_trait(self):
        a = copy.deepcopy(self.rows[0]["components"]["assignments"][-1])
        a.update(value="ÖVRIGT", value_sv="uppgift saknas")
        for seed in range(25):
            candidate = anchor_selection({"id":"housing-missing-fixture"}, [a], seed)["candidates"][0]
            self.assertEqual(candidate["value"], "ÖVRIGT")
            self.assertEqual(candidate["narrative_exclusion_reason"], "missing_state_is_constraint_only")
            self.assertEqual(candidate["inclusion_probability"], 0)
            self.assertFalse(candidate["selected"])
            self.assertIsNone(candidate["prevalence"]["probability"])

    def test_other_and_special_housing_remain_eligible_without_cell_rarity_bonus(self):
        a = copy.deepcopy(self.rows[0]["components"]["assignments"][-1])
        for state in ("OB", "SPBO", "SMAG"):
            a.update(value=state, value_sv=a["value_labels"][state])
            before = anchor_selection({"id":"housing-known-fixture"}, [a])["candidates"][0]
            self.assertIsNone(before["narrative_exclusion_reason"])
            self.assertIsNone(before["prevalence"]["probability"])
            self.assertGreater(before["inclusion_probability"], 0)
            self.assertEqual(before["salience"]["floor"], 0)
            a["distribution"]["selected_probability"] = 1e-15
            after = anchor_selection({"id":"housing-known-fixture"}, [a])["candidates"][0]
            self.assertEqual(after["inclusion_probability"], before["inclusion_probability"])
            self.assertIsNone(after["prevalence"]["probability"])
        # The missing code is meaningful only for this reviewed component.
        a.update(id="future_unreviewed_code", value="ÖVRIGT")
        self.assertIsNone(anchor_selection({"id":"housing-other-id-fixture"}, [a])["candidates"][0]["narrative_exclusion_reason"])

    def test_extra_housing_rng_use_cannot_change_prior_modules(self):
        original = HousingSampler.sample
        def consume_more(sampler, base, rng):
            for _ in range(50):
                rng.random()
            return original(sampler, base, rng)
        with patch.object(HousingSampler, "sample", consume_more):
            changed, _ = rp.sample_rich(4, self.seed, include_child_health=False, include_child_family=False)
        for before, after in zip(self.rows, changed):
            self.assertEqual(serialized(remove_housing(before)), serialized(remove_housing(after)))


if __name__ == "__main__":
    unittest.main()
