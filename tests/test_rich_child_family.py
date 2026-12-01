"""Bounded SCB family counts, modeled joins, and preservation of earlier draws."""
import copy
import hashlib
import json
import math
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_child_family import (ChildFamilySampler, child_family_rng, COMPONENT_ID,
                               SOURCE_ID, RAW, STATES)


class CountingRng:
    def __init__(self, value):
        self.value, self.calls = value, 0

    def random(self):
        self.calls += 1
        return self.value


def base(age=15, sex="1", background="inrikes född med två inrikes födda föräldrar"):
    return {"age": age, "registered_sex_code": sex, "background": background}


def context(age=15, kind="SBMB25"):
    return [
        {"id": "household_person_position", "value": {"household_type": kind, "position": "BBarn"},
         "source_ids": ["scb_household_position"], "origin": "empirical_assignment",
         "reference_period": "31 December 2025", "draw": .31},
        {"id": "parental_loss_by_current_age", "value": "none",
         "source_ids": ["scb_parent_loss_stock_2025"], "event_age_window": [0, age],
         "reference_period": "2025", "origin": "empirical_assignment", "draw": .07},
    ]


class ChildFamilyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = ChildFamilySampler()
        cls.source = json.loads((ROOT / (RAW + "_data.json")).read_text())

    @classmethod
    def source_offset(cls, age, sex, background, family):
        # Independent flattened-coordinate decoder, not the adapter's accessor.
        coordinates = {"Kon": sex, "Alder": str(age), "Familjetyp": family,
                       "UtlBakgrund": background, "UtbNivaForalder": "30",
                       "ContentsCode": "000000UJ", "Tid": "2025"}
        offset = 0
        for dimension, size in zip(cls.source["id"], cls.source["size"]):
            index = cls.source["dimension"][dimension]["category"]["index"]
            offset = offset * size + index[coordinates[dimension]]
        return offset

    def test_real_age15_boy_counts_preserve_full_and_modeled_denominators(self):
        expected = {"Sambo4": 30922, "Sambo5": 3599, "Sambo6": 1714,
                    "EnsamMor": 7880, "EnsamFar": 3937, "Annan": 489}
        empirical = self.sampler.distribution(15, "1", base()["background"])
        self.assertEqual(empirical["state_counts"], expected)
        self.assertEqual(empirical["source_denominator"], 48541)
        for state, count in expected.items():
            self.assertEqual(empirical["empirical_probabilities"][state], count / 48541)
        for kind, denominator, included in [
                ("SBMB25", 36724, {"Sambo4", "Sambo5", "Sambo6", "Annan"}),
                ("ESMB25", 12306, {"EnsamMor", "EnsamFar", "Annan"})]:
            rng = CountingRng(.5)
            result = self.sampler.sample(base(), rng, context(kind=kind))
            assignment = result["assignments"][0]
            distribution = assignment["distribution"]
            self.assertEqual(distribution["state_counts"], expected)
            self.assertEqual(distribution["source_denominator"], 48541)
            self.assertEqual(distribution["model_denominator"], denominator)
            self.assertEqual(set(distribution["compatible_states"]), included)
            self.assertEqual(assignment["origin"], "model_prior_assignment")
            self.assertEqual(assignment["conditioning"]["join_status"], "model_prior_not_measured_joint")
            self.assertEqual(rng.calls, 1)
            for state in STATES:
                self.assertEqual(distribution["probabilities"][state],
                                 expected[state] / denominator if state in included else 0)
                # Excluded categories still have their original positive counts.
                self.assertGreater(distribution["empirical_probabilities"][state], 0)

    def test_all_72_supported_source_slices_match_independent_coordinates(self):
        for age in range(18):
            for registered, source_sex in [("1", "5"), ("2", "6")]:
                for background, source_background in [
                        ("utrikes född", "1"),
                        ("inrikes född med två inrikes födda föräldrar", "2")]:
                    with self.subTest(age=age, registered=registered, background=background):
                        expected = {state: self.source["value"][self.source_offset(
                            age, source_sex, source_background, state)] for state in STATES}
                        actual = self.sampler.distribution(age, registered, background)
                        self.assertEqual(actual["state_counts"], expected)
                        self.assertEqual(actual["source_denominator"], sum(expected.values()))
                        self.assertAlmostEqual(sum(actual["empirical_probabilities"].values()), 1)
        self.assertEqual(self.sampler.distribution(15, "1", "utrikes född"),
                         self.sampler.distribution(15, "1", "inrikes född med två utrikes födda föräldrar"))
        self.assertEqual(self.sampler.distribution(15, "1", "inrikes född med två inrikes födda föräldrar"),
                         self.sampler.distribution(15, "1", "inrikes född med en inrikes och en utrikes född förälder"))

    def test_every_compatible_state_including_annan_is_reachable_without_new_family_claims(self):
        for kind, included in [("SBMB25", ["Sambo4", "Sambo5", "Sambo6", "Annan"]),
                               ("ESMB25", ["EnsamMor", "EnsamFar", "Annan"])]:
            original = context(kind=kind)
            counts = self.sampler.distribution(15, "1", base()["background"])["state_counts"]
            total, cumulative = sum(counts[state] for state in included), 0
            for state in included:
                rng = CountingRng((cumulative + counts[state] / 2) / total)
                result = self.sampler.sample(base(), rng, original)
                assignment = result["assignments"][0]
                self.assertEqual(assignment["value"], state)
                self.assertEqual([a["id"] for a in result["assignments"]], [COMPONENT_ID])
                self.assertFalse({"own_children", "registered_own_child", "custody", "trauma",
                                  "adopted", "foster_care", "separation_date"} & set(assignment))
                self.assertEqual(original, context(kind=kind))
                self.assertEqual(rng.calls, 1)
                cumulative += counts[state]

    def test_suppressed_invalid_or_empty_counts_fail_before_draw_even_when_state_excluded(self):
        # EnsamFar is excluded from a couple restriction, but its missing count
        # still prevents claiming an observed complete six-state distribution.
        offset = self.source_offset(15, "5", "2", "EnsamFar")
        for value in [None, True, -1, "3937", math.nan, math.inf]:
            sampler = copy.deepcopy(self.sampler)
            sampler.table.data["value"][offset] = value
            rng = CountingRng(.2)
            result = sampler.sample(base(), rng, context())
            self.assertEqual(result["assignments"], [])
            self.assertEqual(result["receipt"]["status"], "unavailable")
            self.assertEqual(rng.calls, 0)
        sampler = copy.deepcopy(self.sampler)
        for state in STATES:
            sampler.table.data["value"][self.source_offset(15, "5", "2", state)] = 0
        rng = CountingRng(.2)
        self.assertFalse(sampler.sample(base(), rng, context())["assignments"])
        self.assertEqual(rng.calls, 0)
        # A genuine published zero remains a zero, not an unavailable cell.
        sampler = copy.deepcopy(self.sampler)
        sampler.table.data["value"][self.source_offset(15, "5", "2", "Annan")] = 0
        result = sampler.sample(base(), CountingRng(.999), context())
        self.assertEqual(result["assignments"][0]["distribution"]["state_counts"]["Annan"], 0)

    def test_unsupported_age_sex_or_background_never_uses_a_nearby_or_guessed_cell(self):
        invalid = [base(age=age) for age in [None, True, "15", 15.0, -1, 18, 21, 80]]
        invalid += [base(sex=sex) for sex in [None, True, 1, 2, "male", "3", ""]]
        invalid += [base(background=background) for background in [None, "svensk", "Swedish", "", {}]]
        for person in invalid:
            with self.subTest(person=person):
                person.update(name="Erik", ethnicity="Swedish", gender_identity="man")
                rng = CountingRng(.1)
                result = self.sampler.sample(person, rng, context(age=person["age"]))
                self.assertFalse(result["assignments"])
                self.assertEqual(result["unavailable"][0]["id"], COMPONENT_ID)
                self.assertEqual(rng.calls, 0)

    def test_unknown_household_and_parental_loss_scope_are_not_silently_reconciled(self):
        cases = [[], context()[1:], context()[:1]]
        for kind in ["ÖMB25", "SBUB", "ESUB", "unknown", None]:
            cases.append(context(kind=kind))
        for position in ["Barn", "Bgift", None]:
            values = context(); values[0]["value"]["position"] = position; cases.append(values)
        for value in ["mother", "father", "both", "one_parent", "unknown", None]:
            values = context(); values[1]["value"] = value; cases.append(values)
        for idx in [0, 1]:
            values = context(); values[idx]["source_ids"] = ["unknown_source"]; cases.append(values)
        for period in [None, "2025", "31 December 2024", "past 12 months"]:
            values = context(); values[0]["reference_period"] = period; cases.append(values)
        for window in [None, [0, 14], [0, 18], [1, 15], "0–15"]:
            values = context(); values[1]["event_age_window"] = window; cases.append(values)
        for known in cases:
            before, rng = copy.deepcopy(known), CountingRng(.1)
            result = self.sampler.sample(base(), rng, known)
            self.assertEqual(result["assignments"], [])
            self.assertEqual(known, before)
            self.assertEqual(rng.calls, 0)

    def test_explicit_other_population_year_is_unavailable_without_transport_guess(self):
        for year in [2024, 2026, None, "2025"]:
            person = base(); person["grounded_dossier"] = {"population_reference_year": year}
            rng = CountingRng(.1)
            result = self.sampler.sample(person, rng, context())
            self.assertEqual(result["assignments"], [])
            self.assertEqual(result["receipt"]["reason"], "population_year_outside_2025_scope")
            self.assertEqual(rng.calls, 0)
        person = base(); person["grounded_dossier"] = {"population_reference_year": 2025}
        self.assertEqual(self.sampler.sample(person, CountingRng(.1), context())["receipt"]["status"], "assigned")

    def test_enrichment_is_nonmutating_idempotent_and_preserves_all_earlier_draws(self):
        components = {"assignments": context(), "unavailable": [{"id": "unrelated", "reason": "held"}],
                      "assumptions": ["earlier assumption"], "upstream_receipt": {"draw": .314}}
        before = copy.deepcopy(components)
        enriched = self.sampler.enrich(components, base(), child_family_rng(91, "child"))
        self.assertEqual(components, before)
        self.assertEqual(enriched["assignments"][:-1], before["assignments"])
        self.assertEqual(enriched["upstream_receipt"], before["upstream_receipt"])
        rng = CountingRng(.999)
        self.assertEqual(self.sampler.enrich(enriched, base(), rng), enriched)
        self.assertEqual(rng.calls, 0)
        unavailable = self.sampler.enrich(components, base(age=18), rng)
        self.assertEqual(self.sampler.enrich(unavailable, base(age=18), rng), unavailable)
        self.assertEqual(rng.calls, 0)
        existing = copy.deepcopy(components)
        existing["assignments"].append({"id": COMPONENT_ID, "value": "Annan", "draw": .97,
                                         "source_ids": ["prior_observation"]})
        preserved = self.sampler.enrich(existing, base(), rng)
        self.assertEqual(preserved["assignments"], existing["assignments"])
        self.assertEqual(preserved["child_family_receipt"]["status"], "preserved_existing_assignment")
        self.assertEqual(rng.calls, 0)

    def test_dedicated_stream_is_reproducible_and_order_independent(self):
        upstream = random.Random(42); upstream_state = upstream.getstate(); global_state = random.getstate()
        ids = ["p1", "p2", "p3", "p4"]
        forward = {ident: self.sampler.sample(base(), child_family_rng(9, ident), context()) for ident in ids}
        reverse = {ident: self.sampler.sample(base(), child_family_rng(9, ident), context()) for ident in reversed(ids)}
        self.assertEqual(forward, reverse)
        self.assertEqual(upstream.getstate(), upstream_state)
        self.assertEqual(random.getstate(), global_state)
        self.assertEqual(len({p["assignments"][0]["draw"] for p in forward.values()}), len(ids))
        self.assertNotEqual(child_family_rng(9, "p1").random(), child_family_rng(10, "p1").random())
        for seed, ident in [(True, "p"), (None, "p"), (1, ""), (1, None)]:
            with self.assertRaises(ValueError):
                child_family_rng(seed, ident)

    def test_bad_rng_cannot_emit_a_family_assignment(self):
        for value in [None, True, -.1, 1, "0", math.nan, math.inf]:
            with self.assertRaisesRegex(ValueError, "RNG"):
                self.sampler.sample(base(), CountingRng(value), context())

    def test_hashes_bind_source_and_tampering_is_rejected(self):
        self.assertIn("src/rich_child_family.py", self.sampler.input_hashes)
        for relative, digest in self.sampler.input_hashes.items():
            self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), digest)
        result = self.sampler.sample(base(), CountingRng(.5), context())
        self.assertEqual(result["receipt"]["input_hashes"], self.sampler.input_hashes)
        self.assertEqual(self.sampler.sources[SOURCE_ID]["sha256"], self.sampler.input_hashes[RAW + "_data.json"])
        self.assertEqual(self.sampler.registry_metadata()["components"][0]["id"], COMPONENT_ID)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for suffix in ["data", "metadata", "query", "receipt"]:
                path = Path(RAW + "_" + suffix + ".json")
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            path = root / (RAW + "_data.json")
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "source hash mismatch"):
                ChildFamilySampler(root=root)


if __name__ == "__main__":
    unittest.main()
