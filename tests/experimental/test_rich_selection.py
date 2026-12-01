import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from experiments.archive import rich_selection as rs
REGISTRY = {"sources": {"swedish_source": {"publisher": "Offline Swedish evidence fixture", "reference_year": 2025}},
            "input_hashes": {"fixture": "not-real-evidence"}}


def assignment(ident, value, probability=.2, unit="person"):
    return {"id": ident, "value": value, "origin": "empirical_assignment", "unit": unit,
            "source_ids": ["swedish_source"], "reference_period": "2025",
            "distribution": {"kind": "categorical", "target_probabilities": {"yes": probability, "no": 1 - probability},
                             "probabilities": {"yes": probability, "no": 1 - probability}}}


def bank_from(values, changes, classification="very_unlikely", special=None):
    sampled, candidates = [], {}
    for index, original_values in enumerate(values):
        ident = "person_" + str(index)
        original = [assignment(k, v) for k, v in original_values.items()]
        if special:
            special(index, original)
        edited = copy.deepcopy(original)
        edits = []
        for item in edited:
            if item["id"] in changes[index] and not rs.same(item["value"], changes[index][item["id"]]):
                prior = item["value"]
                item.update(value=changes[index][item["id"]], origin="model_plausibility_edit", source_assigned_value=prior)
                edits.append({"id": item["id"], "value": item["value"], "reason": "Offline useful edit", "basis": "model_judgment"})
        sampled.append({"id": ident, "base": {"age": 20 + index, "sex": "Man" if index % 2 else "Kvinna"},
                        "components": {"assignments": original}})
        candidates[ident] = {"original": original, "edited": edited, "proposal": {
            "classification": classification, "reason": "Fallible offline editor judgment", "edits": edits,
            "retained_unusual": [{"ids": list(original_values), "reason": "An unusual but credible combination"}]}}
    return rs.build_candidate_bank(sampled, candidates)


def drift(ident, component, value="yes"):
    return {"id": ident, "component_id": component, "value": value, "target": {"kind": "preserve_original"}}


def count(ident, component, lower, upper, value="yes"):
    return {"id": ident, "component_id": component, "value": value,
            "target": {"kind": "count_band", "lower": lower, "upper": upper},
            "provenance": {"description": "Explicit offline count-control fixture", "source_ids": ["swedish_source"],
                           "unit": "person", "reference_period": "2025"}}


class SelectionTests(unittest.TestCase):
    def compile(self, bank, specs):
        return rs.build_controls(bank, specs, REGISTRY)

    def test_active_edits_retained_with_exact_supported_count(self):
        bank = bank_from([{"activity": "yes"}, {"activity": "no"}],
                         [{"activity": "no"}, {"activity": "yes"}])
        control = self.compile(bank, [drift("activity_count", "activity")])
        result = rs.select_candidates(bank, control)
        self.assertEqual(result["status"], "feasible")
        self.assertEqual(result["changed_people"], 2)
        self.assertEqual([r["candidate"] for r in result["selection"]], ["edited", "edited"])
        self.assertEqual(result["control_report"][0]["selected_count"], 1)
        self.assertEqual(result["control_report"][0]["derivation"]["purpose"], "tiny_cohort_editor_drift_experiment")
        self.assertFalse(result["population_certified"])
        self.assertFalse(result["weights_applied"])

    def test_rare_state_and_unusual_case_preserved_without_erasing_other_edits(self):
        bank = bank_from([{"rare": "yes", "activity": "no"}, {"rare": "no", "activity": "no"}],
                         [{"rare": "no"}, {"activity": "yes"}], classification="incoherent")
        result = rs.select_candidates(bank, self.compile(bank, [drift("rare_count", "rare")]))
        self.assertEqual(result["changed_people"], 1)
        self.assertEqual(result["selection"][0]["candidate"], "original")
        self.assertEqual(result["selection"][0]["model_classification"], "incoherent")
        self.assertEqual(result["selection"][0]["candidate_assessment"][0]["hard_errors"], [])
        self.assertEqual(result["selection"][0]["reason_basis"], "cohort_controls")
        self.assertTrue(result["model_reported_unusual_cases"][0]["retained_in_selection"])
        rare = next(r for r in result["low_count_original_states"] if r["component_id"] == "rare" and r["value"] == "yes")
        self.assertEqual(rare["selected_ids"], ["person_0"])

    def test_minimal_useful_edit_preference_is_explicit_and_parameterized(self):
        bank = bank_from([{"activity": "no", "other": "no"}, {"activity": "no", "other": "no"}],
                         [{"activity": "yes"}, {"activity": "yes", "other": "yes"}])
        result = rs.select_candidates(bank, self.compile(bank, [count("one", "activity", 1, 1)]))
        self.assertEqual([r["candidate"] for r in result["selection"]], ["edited", "original"])
        assessment = result["selection"][0]["candidate_assessment"][1]["utility"]
        self.assertAlmostEqual(assessment["total"], .9)
        self.assertEqual(assessment["classification_bonus"], 0)

    def test_only_actual_constraints_exclude_candidates_and_ids_are_kept(self):
        def dependency(index, assignments):
            assignments[1]["distribution"]["parent_conditioning"] = {"id": "parent", "method": "conditional_subtype"}
        bank = bank_from([{"parent": "no", "child": "yes"}], [{"parent": "yes"}], special=dependency)
        result = rs.select_candidates(bank, self.compile(bank, []))
        self.assertEqual(result["selection"][0]["candidate"], "edited")
        self.assertTrue(result["selection"][0]["candidate_assessment"][0]["hard_errors"])
        blocked = bank_from([{"parent": "no", "child": "yes"}], [{}], special=dependency)
        failed = rs.select_candidates(blocked, self.compile(blocked, []))
        self.assertEqual(failed["status"], "hard_infeasible_candidate_bank")
        self.assertEqual(failed["ids"], ["person_0"])
        self.assertIsNone(failed["selection"][0]["assignments"])
        self.assertEqual(failed["dropped_records"], 0)

    def test_joint_candidate_infeasibility_is_reported_without_widening(self):
        bank = bank_from([{"a": "no", "b": "no"}, {"a": "no", "b": "no"}],
                         [{"a": "yes", "b": "yes"}, {"a": "yes", "b": "yes"}])
        controls = self.compile(bank, [count("a", "a", 1, 1), count("b", "b", 0, 0)])
        result = rs.select_candidates(bank, controls)
        self.assertEqual(result["status"], "control_infeasible_candidate_bank")
        self.assertTrue(result["search"]["exhaustive"])
        self.assertEqual(result["search"]["range_failures"], [])
        self.assertTrue(all(p["status"] == "diagnostic_only" for p in result["selection"]))
        self.assertFalse(result["control_feasible"])
        self.assertEqual(result["control_report"][0]["lower"], 1)
        self.assertEqual(result["control_report"][1]["upper"], 0)

    def test_small_cohort_integer_feasibility_and_explicit_outward_rounding(self):
        bank = bank_from([{"a": "no"}] * 4, [{"a": "yes"}] * 4)
        spec = count("rate", "a", 0, 0)
        spec["target"] = {"kind": "rate_band", "lower": .125, "upper": .125}
        controls = self.compile(bank, [spec])
        c = controls["controls"][0]
        self.assertEqual([c["lower"], c["upper"]], [1, 0])
        self.assertFalse(c["integer_feasible"])
        self.assertEqual(rs.select_candidates(bank, controls)["status"], "control_infeasible_candidate_bank")
        spec["target"]["integer_policy"] = "outward"
        outward = self.compile(bank, [spec])["controls"][0]
        self.assertEqual([outward["lower"], outward["upper"]], [0, 1])
        self.assertEqual(outward["rounding_adjustment"], [-.5, .5])

    def test_marginal_targets_do_not_use_heuristic_latent_probabilities(self):
        def latent(index, assignments):
            p = [.1, .8][index]
            assignments[0]["distribution"]["target_probabilities"] = {"yes": p, "no": 1 - p}
            assignments[0]["distribution"]["probabilities"] = {"yes": .99, "no": .01}
            assignments[0]["distribution"]["resource_conditioning"] = {"kind": "heuristic"}
        bank = bank_from([{"a": "no"}, {"a": "yes"}], [{}, {}], special=latent)
        spec = {"id": "marginal", "component_id": "a", "value": "yes", "target": {"kind": "expected_marginal"}}
        c = self.compile(bank, [spec])["controls"][0]
        self.assertAlmostEqual(c["derivation"]["expected_count"], .9)
        self.assertAlmostEqual(c["sampling_tolerance"]["variance"], .25)
        self.assertEqual(c["measurement_uncertainty"]["status"], "not_supplied")
        self.assertFalse(c["measurement_uncertainty"]["included_in_bounds"])
        spec["target"]["probability_basis"] = "realized_proposal"
        realized = self.compile(bank, [spec])["controls"][0]
        self.assertAlmostEqual(realized["derivation"]["expected_count"], 1.98)

    def test_measurement_uncertainty_is_separate_and_partial_is_not_zero(self):
        bank = bank_from([{"a": "no"}, {"a": "no"}], [{}, {}])
        target = {"kind": "expected_marginal", "sampling_sd": 0, "integer_policy": "outward",
                  "measurement_probability_intervals": {"person_0": [.1, .3]},
                  "measurement_provenance": {"source": "Offline interval fixture"}}
        spec = {"id": "a", "component_id": "a", "value": "yes", "target": target}
        partial = self.compile(bank, [spec])["controls"][0]
        self.assertEqual(partial["measurement_uncertainty"]["status"], "partial_not_applied")
        self.assertEqual(partial["measurement_uncertainty"]["missing_ids"], ["person_1"])
        self.assertEqual(partial["raw_count_bounds"], [.4, .4])
        target["measurement_probability_intervals"]["person_1"] = [.05, .4]
        complete = self.compile(bank, [spec])["controls"][0]
        self.assertAlmostEqual(complete["raw_count_bounds"][0], .15)
        self.assertAlmostEqual(complete["raw_count_bounds"][1], .7)
        self.assertEqual(complete["sampling_tolerance"]["tolerance_count"], 0)

    def test_household_units_and_missing_probabilities_remain_visible(self):
        def household(index, assignments):
            assignments[0]["unit"] = "household"
        bank = bank_from([{"a": "no"}], [{"a": "yes"}], special=household)
        controls = self.compile(bank, [drift("bad_unit", "a")])
        self.assertEqual(len(controls["unavailable"]), 1)
        result = rs.select_candidates(bank, controls)
        self.assertFalse(result["all_requested_controls_available"])
        self.assertFalse(result["alignment_tested"])
        self.assertTrue(result["warnings"])

    def test_rare_erasure_and_zero_edit_selection_are_not_silent(self):
        bank = bank_from([{"rare": "yes"}], [{"rare": "no"}])
        no_control = rs.select_candidates(bank, self.compile(bank, []))
        self.assertTrue(any(r["erased_from_selected_cohort"] for r in no_control["low_count_original_states"]))
        self.assertTrue(any("disappeared" in w for w in no_control["warnings"]))
        preserved = rs.select_candidates(bank, self.compile(bank, [drift("preserve", "rare")]))
        self.assertEqual(preserved["changed_people"], 0)
        self.assertTrue(any("No proposed" in w for w in preserved["warnings"]))

    def test_bounded_search_does_not_claim_infeasibility_when_it_misses_a_solution(self):
        bank = bank_from([{"a": "no", "b": "no"}, {"a": "no", "b": "no"}],
                         [{"a": "yes"}, {"a": "yes", "b": "yes"}])
        controls = self.compile(bank, [count("a", "a", 1, 1), count("b", "b", 1, 1)])
        exact = rs.select_candidates(bank, controls)
        self.assertTrue(exact["control_feasible"])
        bounded = rs.select_candidates(bank, controls, {"max_exact_combinations": 1, "beam_width": 1})
        self.assertEqual(bounded["status"], "no_feasible_selection_found_within_search_budget")
        self.assertFalse(bounded["search"]["exhaustive"])
        self.assertFalse(bounded["search"]["optimality_proven"])
        self.assertFalse(bounded["search"]["range_proves_infeasible"])

    def test_bounded_budget_completes_every_original_id_deterministically(self):
        bank = bank_from([{"a": "no"}] * 10, [{"a": "yes"}] * 10)
        controls = self.compile(bank, [count("five", "a", 5, 5)])
        policy = {"max_exact_combinations": 1, "beam_width": 2, "max_expansions": 6}
        one = rs.select_candidates(bank, controls, policy)
        two = rs.select_candidates(bank, controls, policy)
        self.assertEqual(one, two)
        self.assertEqual(len(one["selection"]), 10)
        self.assertIsNotNone(one["search"]["greedy_completion_from_index"])
        self.assertFalse(one["search"]["optimality_proven"])

    def test_sources_and_input_hashes_cannot_be_silently_changed(self):
        bank = bank_from([{"a": "no"}], [{"a": "yes"}])
        controls = self.compile(bank, [drift("a", "a")])
        altered = copy.deepcopy(controls)
        altered["controls"][0]["upper"] = 100
        with self.assertRaisesRegex(ValueError, "Controls changed"):
            rs.select_candidates(bank, altered)
        altered_bank = copy.deepcopy(bank)
        altered_bank["people"][0]["candidates"][0]["assignments"][0]["value"] = "yes"
        with self.assertRaisesRegex(ValueError, "bank changed"):
            rs.select_candidates(altered_bank, controls)

    def test_scope_uses_fixed_base_and_source_trace_is_retained(self):
        bank = bank_from([{"a": "no"}, {"a": "no"}], [{"a": "yes"}, {"a": "yes"}])
        spec = drift("women", "a")
        spec["base_equals"] = {"sex": "Kvinna"}
        controls = self.compile(bank, [spec])
        self.assertEqual(controls["controls"][0]["eligible_ids"], ["person_0"])
        result = rs.select_candidates(bank, controls)
        self.assertEqual([r["candidate"] for r in result["selection"]], ["original", "edited"])
        self.assertEqual(result["control_report"][0]["source_ids"], ["swedish_source"])


if __name__ == "__main__":
    unittest.main()
