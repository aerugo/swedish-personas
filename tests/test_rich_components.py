"""Substantive source/denominator/dependency tests for rich sampling."""

import copy
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_components as rc


ROOT = Path(__file__).resolve().parents[1]


def context(age=40, sex="Kvinna", background="inrikes född med två inrikes födda föräldrar"):
    return {"age": age, "registered_sex": sex, "base_background": background,
            "civil_status": "gift", "employee_status": "anställd"}


def by_id(result):
    return {x["id"]: x for x in result["assignments"]}


class ConstantRng:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class RichComponentsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = rc.load_registry()

    def subset(self, *ids):
        result = copy.deepcopy(self.registry)
        result["components"] = [c for c in result["components"] if c["id"] in ids]
        self.assertEqual(set(ids), {c["id"] for c in result["components"]})
        return result

    def mutated_registry(self, filename, mutate):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for relative in rc.FILES:
                value = json.loads((ROOT / relative).read_text())
                if relative.endswith(filename):
                    mutate(value)
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            return rc.load_registry(root)

    def test_registry_has_traceable_sources_and_input_hashes(self):
        r = self.registry
        self.assertGreaterEqual(sum(c["enabled"] for c in r["components"]), 60)
        self.assertEqual(set(r["input_hashes"]), set(rc.FILES))
        for digest in r["input_hashes"].values():
            self.assertEqual(len(digest), 64)
        result = rc.sample_components(r, context(), random.Random(1))
        for a in result["assignments"]:
            self.assertTrue(a["source_ids"])
            self.assertEqual(a["unit"], "person")
            for sid in a["source_ids"]:
                self.assertTrue(r["sources"][sid]["url"].startswith("https://"))
            for key in ("label_sv", "value", "origin", "reference_period", "distribution", "draw", "notes"):
                self.assertIn(key, a)

    def test_only_executable_person_fields_enter_the_registry(self):
        active = {c["id"] for c in self.registry["components"]}
        self.assertTrue(all(c["enabled"] and c["unit"] == "person" for c in self.registry["components"]))
        result = rc.sample_components(self.registry, context(), random.Random(4))
        self.assertLessEqual({r["id"] for r in result["unavailable"]}, active)
        self.assertLessEqual(set(by_id(result)), active)

    def test_age_eligibility_is_not_extrapolated(self):
        registry = self.subset("sexual_orientation_self_description", "som_library", "volunteering", "boating_participation")
        self.assertEqual(set(by_id(rc.sample_components(registry, context(15), random.Random(1)))), {"volunteering"})
        self.assertNotIn("sexual_orientation_self_description", by_id(rc.sample_components(registry, context(85), random.Random(1))))
        self.assertNotIn("boating_participation", by_id(rc.sample_components(registry, context(75), random.Random(1))))

    def test_identity_is_one_categorical_draw_with_raw_rounding(self):
        registry = self.subset("sexual_orientation_self_description", "gender_identity_self_description")
        result = rc.sample_components(registry, context(22, "Man"), random.Random(7))
        self.assertEqual(len(result["assignments"]), 2)
        for a in result["assignments"]:
            self.assertIsInstance(a["value"], str)
            self.assertAlmostEqual(sum(a["distribution"]["probabilities"].values()), 1)
            self.assertIn(a["value"], a["distribution"]["probabilities"])
        gender = by_id(result)["gender_identity_self_description"]
        self.assertAlmostEqual(sum(gender["distribution"]["raw_percent"].values()), 100.1)
        self.assertAlmostEqual(gender["distribution"]["probabilities"]["woman"], 3.6 / 100.1)

    def test_unknown_registered_sex_is_not_majority_default(self):
        result = rc.sample_components(self.subset("gender_identity_self_description"), context(22, "unknown"), random.Random(1))
        self.assertFalse(result["assignments"])
        self.assertIn("conditioning value unavailable", result["unavailable"][0]["reason"])

    def test_childlessness_exact_age_and_origin_only(self):
        registry = self.subset("childlessness_by_age")
        yes = by_id(rc.sample_components(registry, context(40), ConstantRng(0.1)))["childlessness_by_age"]
        self.assertEqual(yes["value"], "yes")
        self.assertAlmostEqual(yes["distribution"]["probabilities"]["yes"], .17)
        self.assertFalse(rc.sample_components(registry, context(41), random.Random(1))["assignments"])
        self.assertFalse(rc.sample_components(registry, context(40, background="utrikes född"), random.Random(1))["assignments"])

    def test_nested_bins_are_differences_not_independent_events(self):
        stat = {"percent": dict(zip(rc.THRESHOLDS, (7, 19, 31, 53)))}
        self.assertEqual(list(rc._nested(stat).values()), [7, 12, 12, 22, 47])
        stat["percent"]["at_least_monthly"] = 6
        with self.assertRaisesRegex(ValueError, "monotone"):
            rc._nested(stat)

    def test_age_annual_rate_preserved_and_frequency_transport_declared(self):
        result = rc.sample_components(self.subset("som_library"), context(20), random.Random(1))
        a = result["assignments"][0]
        p = a["distribution"]["probabilities"]
        self.assertAlmostEqual(1 - p["none_in_year"], .61)
        self.assertAlmostEqual(p["at_least_weekly"], .61 * 7 / 53)
        self.assertTrue(any("transported" in n for n in a["notes"]))
        self.assertTrue(any("transported" in n for n in result["assumptions"]))

    def test_invalid_statistics_fail_closed(self):
        def mutate(doc):
            row = next(r for r in doc["components"] if r["id"] == "som_library")
            row["statistic"]["percent"]["at_least_weekly"] = 80
        with self.assertRaisesRegex(ValueError, "monotone"):
            self.mutated_registry("everyday/components.json", mutate)
        for weights in ({"a": -1, "b": 101}, {"a": math.nan, "b": 100}, {"a": 30, "b": 50}):
            with self.assertRaises(ValueError):
                rc._distribution(weights)

    def test_untraceable_component_cannot_activate(self):
        def mutate(doc):
            doc["sources"] = [s for s in doc["sources"] if s["id"] != "fhm_srhr2024"]
        with self.assertRaisesRegex(ValueError, "missing traceable source"):
            self.mutated_registry("identity/findings.json", mutate)

    def test_volunteer_subsets_preserve_implication_and_marginals(self):
        registry = self.subset("volunteering", "volunteering_sport", "volunteering_culture")
        counts = {k: 0 for k in ("volunteering", "volunteering_sport", "volunteering_culture")}
        rng = random.Random(8921)
        for _ in range(5000):
            rows = by_id(rc.sample_components(registry, context(), rng))
            for ident in counts:
                counts[ident] += rows[ident]["value"] == "yes"
            if rows["volunteering"]["value"] == "no":
                self.assertEqual(rows["volunteering_sport"]["value"], "no")
                self.assertEqual(rows["volunteering_culture"]["value"], "no")
        parent_target = by_id(rc.sample_components(registry, context(), random.Random(3)))["volunteering"]["distribution"]["target_probabilities"]["yes"]
        for ident, target in (("volunteering", parent_target), ("volunteering_sport", .18 / .52 * parent_target), ("volunteering_culture", .07 / .52 * parent_target)):
            self.assertLess(abs(counts[ident] / 5000 - target), .025)

    def test_disjoint_answers_are_one_categorical_bundle(self):
        result = by_id(rc.sample_components(self.registry, context(40), random.Random(33)))
        for old in ("ulf_E210", "ulf_E211", "ulf_F670", "ulf_E241"):
            self.assertNotIn(old, result)
        for new in ("ulf_economic_ease", "ulf_paid_leisure"):
            self.assertIn(new, result)
            self.assertEqual(len(result[new]["distribution"]["probabilities"]), 3)
            self.assertAlmostEqual(sum(result[new]["distribution"]["probabilities"].values()), 1)

    def test_child_joint_cells_and_suppression_are_not_adult_or_zero(self):
        registry = self.subset("child_cinema")
        result = rc.sample_components(registry, context(13), random.Random(1))
        self.assertAlmostEqual(result["assignments"][0]["distribution"]["probabilities"]["yes"], .73)
        self.assertFalse(rc.sample_components(registry, context(11), random.Random(1))["assignments"])
        for cell in registry["components"][0]["joint_cells"]:
            cell["percent"] = None
        result = rc.sample_components(registry, context(13), random.Random(1))
        self.assertFalse(result["assignments"])
        self.assertTrue(result["unavailable"])

    def test_debt_requires_exact_denominator_cell(self):
        registry = self.subset("enforcement_debt")
        result = rc.sample_components(registry, context(13), random.Random(1))
        a = result["assignments"][0]
        cell = a["distribution"]["conditioning"]["cell"]
        self.assertAlmostEqual(a["distribution"]["probabilities"]["yes"], cell["count"] / cell["denominator_count"])
        self.assertFalse(rc.sample_components(registry, context(13, "unknown"), random.Random(1))["assignments"])

    def test_nested_frequency_joint_preserves_both_marginals(self):
        p = dict(zip(rc.FREQUENCY_STATES, [.52, .25, .07, .10, .06]))
        q = dict(zip(rc.FREQUENCY_STATES, [.15, .28, .17, .26, .14]))
        reconstructed = {k: 0.0 for k in rc.FREQUENCY_STATES}
        for i, parent_state in enumerate(rc.FREQUENCY_STATES):
            conditional = rc._conditional_frequency(p, q, parent_state)
            for j, child_state in enumerate(rc.FREQUENCY_STATES):
                if j < i:
                    self.assertEqual(conditional[child_state], 0)
                reconstructed[child_state] += p[parent_state] * conditional[child_state]
        for state in q:
            self.assertAlmostEqual(reconstructed[state], q[state], places=7)
        with self.assertRaisesRegex(ValueError, "violate nesting"):
            rc._conditional_frequency(q, p, "none_in_year")

    def test_joint_age_and_registered_sex_cell_overrides_separate_marginals(self):
        registry = self.subset("boating_participation")
        registry["components"][0]["joint_cells"] = [
            {"age_min": 20, "age_max": 44, "registered_sex": "female", "percent": 12, "margin_percent_points": 2},
            {"age_min": 20, "age_max": 44, "registered_sex": "male", "percent": 27, "margin_percent_points": 3}]
        a = rc.sample_components(registry, context(40), random.Random(1))["assignments"][0]
        self.assertAlmostEqual(a["distribution"]["probabilities"]["yes"], .12)
        self.assertEqual(a["distribution"]["conditioning"]["cell"]["margin_percent_points"], 2)

    def test_source_definition_and_proxy_limits_reach_assignment_notes(self):
        a = rc.sample_components(self.subset("ulf_E212"), context(), random.Random(1))["assignments"][0]
        self.assertTrue(any("Financial difficulties caused arrears" in n for n in a["notes"]))
        self.assertTrue(any("31 December" in n and "proxy" in n for n in a["notes"]))
        child = rc.sample_components(self.subset("child_cinema"), context(13), random.Random(1))["assignments"][0]
        self.assertTrue(any("not an independently verified" in n for n in child["notes"]))

    def test_unknown_sex_cannot_match_malformed_conditional_cell(self):
        self.assertFalse(rc._cell_matches({"age_min": 12, "age_max": 15, "registered_sex": "unknown"}, context(13, "unknown")))

    def test_disclosure_depends_on_orientation_and_remainder_stays_unspecified(self):
        registry = self.subset("sexual_orientation_self_description", "orientation_disclosure")
        self.assertNotIn("orientation_disclosure", by_id(rc.sample_components(registry, context(20), ConstantRng(0))))
        result = by_id(rc.sample_components(registry, context(20), ConstantRng(.99)))
        self.assertEqual(result["orientation_disclosure"]["value"], "remaining_states_not_extracted")

    def test_parent_education_pair_has_explicit_typed_edit_states(self):
        result = rc.sample_components(self.subset("parental_education_background"), context(20), random.Random(1))
        a = result["assignments"][0]
        self.assertEqual(len(a["distribution"]["states"]), 9)
        self.assertIn(a["value"], a["distribution"]["states"])
        self.assertEqual(set(a["draw"]), {"mother", "father"})
        self.assertTrue(any("independent" in x for x in result["assumptions"]))

    def test_reproducible_and_no_registry_mutation(self):
        before = json.dumps(self.registry, sort_keys=True)
        one = rc.sample_components(self.registry, context(), random.Random(45))
        two = rc.sample_components(self.registry, context(), random.Random(45))
        self.assertEqual(one, two)
        self.assertEqual(before, json.dumps(self.registry, sort_keys=True))
        with self.assertRaises(ValueError):
            rc.sample_components(self.registry, context(-1), random.Random(1))


if __name__ == "__main__":
    unittest.main()
