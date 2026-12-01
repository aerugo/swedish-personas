"""Narrative selection tests: editorial randomness must not rewrite a person."""
import copy
import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_salience import (VERSION, POLICY, FREQUENCIES, SUPPORTED_PLAN_VERSIONS, anchor_selection,
                           passage_selection, prompt_selection)


def assignment(ident, value, weights=None, **extra):
    a = {"id": ident, "label_sv": ident, "value": value, "origin": "sampled_evidence",
         "source_ids": ["test_source"], "unit": "person", "reference_period": "past 12 months",
         "eligible_population": "Adults in the eligible survey frame", "distribution": {}}
    if weights is not None:
        a["distribution"]["raw_percent"] = weights
    a.update(extra)
    return a


def activity(annual=3, value="yearly_less_than_quarterly"):
    weights = dict(zip(FREQUENCIES, (annual / 4, annual / 4, annual / 4, annual / 4, 100 - annual)))
    return assignment("som_theatre_larp", value, weights)


def candidate(plan, ident):
    return next(c for c in plan["candidates"] if c["id"] == ident)


def selected_plan(assignments, ident, row=None):
    for seed in range(100):
        plan = anchor_selection(row or {"id": "person"}, assignments, seed)
        if candidate(plan, ident)["selected"]:
            return plan
    raise AssertionError("No selected state in 100 deterministic seeds")


class SalienceTests(unittest.TestCase):
    def test_nonmutation_reproducibility_and_independent_rng(self):
        row = {"id": "person", "base": {"marital_status": "widowed", "education_level": "university"}}
        assignments = [activity(), assignment("new_trait", {"x": 2})]
        before = copy.deepcopy((row, assignments))
        rng_before = random.getstate()
        a = anchor_selection(row, assignments, 7)
        b = anchor_selection(row, assignments, 7)
        self.assertEqual(a, b)
        self.assertEqual(before, (row, assignments))
        self.assertEqual(rng_before, random.getstate())
        a["selected"][0]["content"] = "changed copy"
        self.assertEqual(before, (row, assignments))

    def test_order_independence_and_seed_variation(self):
        values = [activity(), assignment("new_trait", "yes"), assignment("other_trait", "yes")]
        self.assertEqual(anchor_selection({"id": "p"}, values, 4), anchor_selection({"id": "p"}, list(reversed(values)), 4))
        plans = [anchor_selection({"id": "p"}, values, s) for s in range(30)]
        self.assertGreater(len({tuple(c["id"] for c in p["selected"]) for p in plans}), 2)
        self.assertEqual(len({json.dumps([(c["id"], c["value"]) for c in p["candidates"]]) for p in plans}), 1)

    def test_rare_activity_uses_annual_not_tiny_frequency_bin(self):
        rare = candidate(anchor_selection({"id": "p"}, [activity(3)]), "som_theatre_larp")
        self.assertAlmostEqual(rare["prevalence"]["probability"], .03)
        self.assertGreater(rare["inclusion_probability"], .88)
        common = activity(70)
        common["distribution"]["raw_percent"] = dict(zip(FREQUENCIES, (30, 20, 19.99, .01, 30)))
        c = candidate(anchor_selection({"id": "p"}, [common]), "som_theatre_larp")
        self.assertAlmostEqual(c["prevalence"]["probability"], .7)
        self.assertLess(c["inclusion_probability"], .45)

    def test_parent_and_latent_conditionals_do_not_become_marginals(self):
        a = assignment("volunteering_movement_political", "yes", {"yes": 8, "no": 92})
        a["distribution"].update(probabilities={"yes": .999, "no": .001}, source_marginal_probability=.08)
        a["distribution"]["conditioning"] = {"parent": "volunteering", "age_rate": .17}
        p = candidate(anchor_selection({"id": "p"}, [a]), a["id"])["prevalence"]
        self.assertAlmostEqual(p["probability"], .08)
        self.assertEqual(p["basis"], "source_eligible_marginal")
        b = assignment("ulf_E212", "yes", {"yes": 8.1, "no": 91.9})
        b["distribution"]["probabilities"] = {"yes": .00001, "no": .99999}
        self.assertAlmostEqual(candidate(anchor_selection({"id": "p"}, [b]), b["id"])["prevalence"]["probability"], .081)

    def test_negative_missing_unknown_and_objects_receive_no_rarity_bonus(self):
        values = [activity(99.9, "none_in_year"),
                  assignment("unknown_family", "yes", {"yes": .001, "no": 99.999}),
                  assignment("boat_type", "sailboat", {"sailboat": .01, "other": 99.99}, unit="boat"),
                  assignment("missing_trait", "not_stated", {"not_stated": .01, "other": 99.99})]
        p = anchor_selection({"id": "p"}, values)
        self.assertTrue(all(c["prevalence"]["probability"] is None for c in p["candidates"]))
        self.assertEqual(candidate(p, "som_theatre_larp")["inclusion_probability"], 0)
        self.assertLess(candidate(p, "unknown_family")["inclusion_probability"], .45)
        self.assertEqual(candidate(p, "missing_trait")["inclusion_probability"], 0)

    def test_tiny_joint_and_composite_probabilities_are_not_rarity(self):
        row = {"id": "p", "base": {"marital_status": "widowed", "joint_probability": .00000001}}
        a = assignment("parental_education_background", {"mother": "higher", "father": "higher"},
                       distribution={"probabilities": {"joint": .000001, "rest": .999999}})
        p = anchor_selection(row, [a])
        widow = candidate(p, "base:marital_status")
        self.assertIsNone(widow["prevalence"]["probability"])
        self.assertEqual(widow["salience"]["floor"], .88)
        self.assertIsNone(candidate(p, a["id"])["prevalence"]["probability"])
        self.assertEqual(candidate(p, a["id"])["salience"]["basis"], "family_or_life_context")

    def test_screen_positive_and_gambling_semantics(self):
        a = assignment("alcohol_use_and_screen", "less_weekly_screen_positive",
                       {"no_use": 20, "less_weekly_below_screen": 30, "less_weekly_screen_positive": 1,
                        "weekly_below_screen": 40, "weekly_screen_positive": 9})
        p = candidate(anchor_selection({"id": "p"}, [a]), a["id"])["prevalence"]
        self.assertAlmostEqual(p["probability"], .1)
        self.assertEqual(p["event"], "screen_positive")
        self.assertNotIn("dependence", p["event"])
        g = assignment("gambling_participation_and_risk", "gambling_score_zero",
                       {"no_gambling": 46.64, "gambling_score_zero": 50.05, "pgsi_1_2": 2.1, "pgsi_3_7": .8, "pgsi_8_plus": .41})
        p = candidate(anchor_selection({"id": "p"}, [g]), g["id"])["prevalence"]
        self.assertAlmostEqual(p["probability"], .5336)
        self.assertEqual(p["event"], "any_past_year_gambling")

    def test_parental_loss_uses_any_event_not_product_of_parent_risks(self):
        a = assignment("parental_loss_by_age18", "both", origin="model_prior", event_age_window=[0, 18],
                       distribution={"probabilities": {"none": .9603, "mother_only": .0097, "father_only": .0297, "both": .0003}})
        c = candidate(anchor_selection({"id": "p"}, [a]), a["id"])
        self.assertAlmostEqual(c["prevalence"]["probability"], .0397)
        self.assertEqual(c["prevalence"]["basis"], "model_prior_any_parent_loss")
        self.assertIn("without_inferred_trauma", c["salience"]["basis"])
        a["event_age_window"] = [0, 60]
        self.assertIsNone(candidate(anchor_selection({"id": "p"}, [a]), a["id"])["prevalence"]["probability"])

    def test_identity_subgroup_and_religion_prior_status_are_explicit(self):
        a = assignment("gender_identity_self_description", "nonbinary", reference_period="current self-report",
                       distribution={"raw_percent": {"woman": 97, "man": 1, "nonbinary": .5, "declines_categorisation": 1, "uncertain": .5},
                                     "conditioning": {"registered_sex": "Kvinna"}})
        p = candidate(anchor_selection({"id": "p"}, [a]), a["id"])["prevalence"]
        self.assertEqual(p["basis"], "source_sex_conditional")
        self.assertEqual(p["conditioning"], {"registered_sex": "Kvinna"})
        r = assignment("personal_religious_affiliation", "jewish", reference_period="2024", origin="model_prior",
                       distribution={"probabilities": dict(zip(("christian", "muslim", "jewish", "buddhist", "hindu", "other", "unaffiliated", "not_stated"),
                                                               (.5, .03, .0025, .0025, .0025, .0125, .44, .01)))})
        p = candidate(anchor_selection({"id": "p"}, [r]), r["id"])["prevalence"]
        self.assertEqual(p["basis"], "model_assignment_distribution_conditioning_unresolved")
        self.assertIn("not observed rates", p["limitation"])

    def test_invalid_vectors_missing_sources_or_changed_scope_disable_rarity(self):
        for change in ({"source_ids": []}, {"reference_period": "lifetime"},
                       {"distribution": {"raw_percent": {"yes": 3, "no": 97}}}):
            a = activity()
            a.update(change)
            self.assertIsNone(candidate(anchor_selection({"id": "p"}, [a]), a["id"])["prevalence"]["probability"])
        a = activity()
        a["distribution"]["raw_percent"]["none_in_year"] = 40
        self.assertIsNone(candidate(anchor_selection({"id": "p"}, [a]), a["id"])["prevalence"]["probability"])
        a["distribution"]["raw_percent"]["none_in_year"] = float("nan")
        with self.assertRaises(ValueError):
            anchor_selection({"id": "p"}, [a])

    def test_aliases_deduplicate_and_conflicts_fail(self):
        a = assignment("base:civil_status", "widowed", label_sv="Civilstånd")
        b = {**a, "id": "base:marital_status"}
        p = anchor_selection({"id": "p", "base": {"marital_status": "widowed"}}, [a, b])
        self.assertEqual(len(p["candidates"]), 1)
        self.assertEqual(set(p["candidates"][0]["assignment_hashes"]), {a["id"], b["id"]})
        self.assertEqual(p, anchor_selection({"id": "p", "base": {"marital_status": "widowed"}}, [b, a]))
        with self.assertRaises(ValueError):
            anchor_selection({"id": "p"}, [a, {**b, "value": "married"}])

    def test_subtype_includes_broad_history_without_two_narrative_draws(self):
        values = [assignment(i, "yes", reference_period="recorded decisions from age 15 through age 30; later unknown",
                             distribution={"empirical_probabilities": {"yes": p, "no": 1-p},
                                           "probabilities": {"yes": .9, "no": .1}})
                  for i, p in (("crime_recorded_lagforing_history", .104), ("crime_recorded_fraud_history", .004))]
        p = anchor_selection({"id": "p"}, values)
        self.assertEqual(len(p["candidates"]), 1)
        c = p["candidates"][0]
        self.assertEqual(set(c["anchor_ids"]), {v["id"] for v in values})
        self.assertAlmostEqual(c["prevalence"]["probability"], .004)

    def test_minors_do_not_get_adult_marriage_or_education_salience(self):
        p = anchor_selection({"id": "child", "base": {"age": 11, "marital_status": "ogift", "education_level": "grundskola"}}, [])
        self.assertEqual(candidate(p, "base:marital_status")["inclusion_probability"], 0)
        self.assertEqual(candidate(p, "base:education_level")["salience"]["floor"], 0)
        adult = anchor_selection({"id": "adult", "base": {"age": 80, "marital_status": "änka eller änkling"}}, [])
        self.assertEqual(candidate(adult, "base:marital_status")["salience"]["floor"], .88)

    def test_household_overlaps_are_one_unit_but_child_count_scopes_stay_separate(self):
        values = [assignment("household_pet_any", "yes", unit="household"),
                  assignment("household_pet_dog", "yes", unit="household"),
                  assignment("household_dog_count_group", "two", unit="dog_owning_household"),
                  assignment("household_boat", "yes", unit="household"),
                  assignment("boating_participation", "no"),
                  assignment("boat_ownership_use_relationship", "household_ownership_without_reported_recent_use"),
                  assignment("registered_own_child_count_group", "two"),
                  assignment("household_resident_child_count_group", "UB", unit="person_in_household")]
        p = anchor_selection({"id": "p"}, values)
        self.assertEqual(len(p["candidates"]), 6)
        self.assertEqual(set(candidate(p, "household_pet_any")["anchor_ids"]), {"household_pet_any", "household_pet_dog", "household_dog_count_group"})
        boat = candidate(p, "household_boat")
        self.assertEqual(boat["anchor_ids"], ["household_boat"])
        self.assertNotIn("boating_participation", boat["content"])
        self.assertEqual(candidate(p, "boating_participation")["inclusion_probability"], 0)
        self.assertEqual(candidate(p, "boat_ownership_use_relationship")["inclusion_probability"], 0)
        self.assertIsNone(boat["prevalence"]["probability"])
        self.assertEqual(candidate(p, "registered_own_child_count_group")["anchor_ids"], ["registered_own_child_count_group"])
        self.assertEqual(candidate(p, "household_resident_child_count_group")["anchor_ids"], ["household_resident_child_count_group"])
        self.assertEqual(p, anchor_selection({"id": "p"}, list(reversed(values))))

    def test_absence_and_missing_states_never_win_a_floor_or_jitter(self):
        values = [activity(value="none_in_year"),
                  assignment("som_union_membership", "no"),
                  assignment("gambling_participation_and_risk", "no_gambling"),
                  assignment("parental_loss_by_age18", "none"),
                  assignment("registered_own_child_count_group", "zero"),
                  assignment("household_resident_child_count_group", "UB"),
                  assignment("childlessness_by_age", "yes"),
                  assignment("personal_religious_affiliation", "unaffiliated"),
                  assignment("health_depression_doctor_history", "does_not_meet_measure"),
                  assignment("missing_fact", None), assignment("other_missing", "not_stated"),
                  assignment("binary_negative", False), assignment("som_library", 0)]
        before = copy.deepcopy(values)
        for seed in range(64):
            p = anchor_selection({"id": "p"}, values, seed)
            self.assertEqual(p["selected"], [])
            self.assertTrue(all(c["inclusion_probability"] == 0 for c in p["candidates"]))
            self.assertTrue(all(c["narrative_exclusion_reason"] for c in p["candidates"]))
            self.assertEqual(prompt_selection(p), [])
        self.assertEqual(values, before)

    def test_hardship_health_context_and_relationship_loss_remain_eligible(self):
        values = [assignment("health_good_general_health", "does_not_meet_measure"),
                  assignment("health_good_mental_wellbeing", "does_not_meet_measure"),
                  assignment("ulf_E212", "yes"), assignment("ulf_paid_leisure", "cannot_afford"),
                  assignment("ulf_economic_ease", "difficulty"),
                  assignment("parental_loss_by_age18", "father_only"),
                  assignment("crime_recorded_fraud_history", "yes")]
        row = {"id": "p", "base": {"age": 50, "marital_status": "änka eller änkling"}}
        p = anchor_selection(row, values)
        for c in p["candidates"]:
            self.assertIsNone(c["narrative_exclusion_reason"])
            self.assertGreater(c["inclusion_probability"], 0)

    def test_positive_household_priorities_do_not_carry_negative_inventory(self):
        values = [assignment("household_pet_any", "yes"), assignment("household_pet_dog", "yes"),
                  assignment("household_dog_count_group", "one"),
                  assignment("household_pet_cat", "no"), assignment("household_pet_small", "no"),
                  assignment("household_boat", "no"), assignment("boating_participation", "yes"),
                  assignment("boat_ownership_use_relationship", "no_household_ownership_and_recent_use")]
        p = anchor_selection({"id": "p"}, values)
        dog = candidate(p, "household_pet_any")
        self.assertEqual(set(dog["anchor_ids"]), {"household_pet_any", "household_pet_dog", "household_dog_count_group"})
        self.assertNotIn("household_pet_cat", dog["content"])
        self.assertNotIn("household_pet_small", dog["content"])
        self.assertEqual(candidate(p, "boating_participation")["anchor_ids"], ["boating_participation"])
        for ident in ("household_pet_cat", "household_pet_small", "household_boat", "boat_ownership_use_relationship"):
            self.assertFalse(candidate(p, ident)["selected"])
        self.assertEqual(set(p["input_assignment_ids"]), {a["id"] for a in values})

    def test_derived_absence_and_dependencies_do_not_promote_negative_inventory(self):
        values = [assignment("som_union_membership", "no"),
                  assignment("gambling_participation_and_risk", "no_gambling"),
                  assignment("parental_loss_by_age18", "father_only"),
                  assignment("ulf_paid_leisure", "cannot_afford"), activity()]
        life = {"details": [
            {"id": "inventory", "text": "Hon är inte medlem och har inte spelat om pengar.",
             "anchor_ids": ["som_union_membership", "gambling_participation_and_risk"],
             "origin": "derived", "significance": "central"},
            {"id": "indirect_inventory", "text": "Frånvaron av de vanorna är central.",
             "anchor_ids": ["inventory"], "origin": "derived", "significance": "central"},
            {"id": "loss", "text": "Pappan dog när hon var tolv; hon ville inte byta skola då.",
             "anchor_ids": ["parental_loss_by_age18"], "significance": "central"},
            {"id": "constraint", "text": "Hon kan inte betala terminsavgiften för kören.",
             "anchor_ids": ["ulf_paid_leisure"], "significance": "central"},
            {"id": "relationship", "text": "Hon och systern kommer inte överens om vem som ska laga maten.",
             "anchor_ids": [], "significance": "central"},
            {"id": "mixed", "text": "Hon lägger den lediga kvällen på teater med systern.",
             "anchor_ids": ["inventory", "som_theatre_larp"], "significance": "central"}]}
        before = copy.deepcopy((values, life))
        observed = set()
        for seed in range(64):
            p = anchor_selection({"id": "person"}, values, seed)
            s = passage_selection("person", life, p, seed)
            for ident in ("inventory", "indirect_inventory"):
                c = candidate(s, "detail:" + ident)
                self.assertFalse(c["selected"])
                self.assertEqual(c["inclusion_probability"], 0)
                self.assertTrue(c["narrative_exclusion_reason"])
            observed.update(c["id"] for c in s["selected"])
            self.assertFalse(any(x["id"] in {"detail:inventory", "detail:indirect_inventory"}
                                 for x in prompt_selection(s)))
        self.assertTrue({"detail:loss", "detail:constraint", "detail:relationship", "detail:mixed"} <= observed)
        self.assertEqual((values, life), before)

    def test_only_explicit_fiction_can_keep_absence_anchored_material_eligible(self):
        values = [assignment("som_union_membership", "no")]
        for origin in (None, "derived", "model_prior_assignment", "unrecognized", "fictional_elaboration"):
            with self.subTest(origin=origin):
                detail = {"id": "mixed", "text": "Hon lagar dotterns cykel och saknar fackligt medlemskap.",
                          "anchor_ids": ["som_union_membership"], "origin": origin, "significance": "supporting"}
                for seed in range(24):
                    anchors = anchor_selection({"id": "person"}, values, seed)
                    plan = passage_selection("person", {"details": [detail]}, anchors, seed)
                    item = candidate(plan, "detail:mixed")
                    self.assertEqual(anchors["selected"], [])
                    self.assertIsNone(item["prevalence"]["probability"])
                    self.assertNotIn("protected_anchor_bridge", item["reasons"])
                    if origin == "fictional_elaboration":
                        self.assertIsNone(item["narrative_exclusion_reason"])
                        self.assertEqual(item["inclusion_probability"], POLICY["passage_probabilities"]["supporting"])
                        self.assertEqual(item["selected"], item["draw"] < item["inclusion_probability"])
                    else:
                        self.assertTrue(item["narrative_exclusion_reason"])
                        self.assertEqual(item["inclusion_probability"], 0)
                        self.assertFalse(item["selected"])

    def test_mislabeled_absence_fiction_is_not_claimed_as_semantically_detected(self):
        # This limitation is deliberate: provenance does not classify the text.
        # Negative facts stay silent; the fiction draft may remain visible.
        anchors = anchor_selection({"id": "person"}, [assignment("som_union_membership", "no")])
        life = {"details": [{"id": "inventory", "text": "Hon är inte medlem i något fackförbund.",
                             "anchor_ids": ["som_union_membership"], "origin": "fictional_elaboration",
                             "significance": "supporting"}]}
        item = candidate(passage_selection("person", life, anchors), "detail:inventory")
        self.assertIsNone(item["narrative_exclusion_reason"])
        self.assertEqual(anchors["selected"], [])
        self.assertEqual(item["inclusion_probability"], .62)

    def test_actual_asha_mixed_passage_survives_without_rerolling_positive_anchors(self):
        from rich_styleguide import build_payload

        path = Path(__file__).parent / "fixtures/rich_salience/asha_mixed_absence_passage.json"
        fixture = json.loads(path.read_text())
        before = copy.deepcopy(fixture)
        row, values, life = (fixture[k] for k in ("row", "assignments", "life_record"))
        old_anchors, old_passages = fixture["archived_anchors"], fixture["archived_passages"]
        self.assertEqual(old_anchors["version"], "rich-narrative-salience-0.2")
        self.assertIn(old_anchors["version"], SUPPORTED_PLAN_VERSIONS)
        old_payload = build_payload(row["base"], values, life, old_anchors, old_passages)
        self.assertNotIn("d03", [d["id"] for d in old_payload["berattelsematerial"]])
        anchors = anchor_selection(row, values, variant_seed=0)
        # Only policy/version metadata changes for anchors; keep every decision.
        self.assertEqual(anchors["candidates"], old_anchors["candidates"])
        self.assertEqual(anchors["selected"], old_anchors["selected"])
        plan = passage_selection(row["id"], life, anchors, variant_seed=0)
        c = candidate(plan, "detail:d03")
        self.assertEqual(c["inclusion_probability"], .62)
        self.assertIsNone(c["prevalence"]["probability"])
        self.assertIsNone(c["narrative_exclusion_reason"])
        self.assertFalse(c["selected"])  # Actual draw is .709, not forced to win.
        payload = build_payload(row["base"], values, life, anchors, plan)
        material = next(d for d in payload["berattelsematerial"] if d["id"] == "d03")
        original = next(d for d in life["details"] if d["id"] == "d03")
        self.assertEqual({k: material[k] for k in original}, original)
        self.assertIn("byta höger och vänster", material["text"])
        self.assertFalse(material["prioriterad"])
        self.assertNotIn("parental_loss_by_current_age", [p["id"] for p in payload["prioriterade_uppgifter"]])
        self.assertEqual(payload["statistiska_ramar"], old_payload["statistiska_ramar"])
        self.assertEqual(payload["givna_forhallanden"], old_payload["givna_forhallanden"])
        self.assertEqual(fixture, before)

    def test_archived_plan_projection_is_read_only_and_new_draw_requires_current_version(self):
        path = Path(__file__).parent / "fixtures/rich_salience/asha_mixed_absence_passage.json"
        fixture = json.loads(path.read_text())
        for key in ("archived_anchors", "archived_passages"):
            plan = fixture[key]
            before = copy.deepcopy(plan)
            expected = [{"id": c["id"], "anchor_ids": list(c["anchor_ids"]),
                         "detail_ids": list(c["detail_ids"]), "content": c["content"],
                         "reason": "; ".join(c["reasons"][-2:])}
                        for c in sorted(plan["selected"], key=lambda c: c["id"])]
            self.assertEqual(prompt_selection(plan), expected)
            self.assertEqual(plan, before)
        with self.assertRaisesRegex(ValueError, "version mismatch"):
            passage_selection(fixture["row"]["id"], fixture["life_record"], fixture["archived_anchors"])
        bad = copy.deepcopy(fixture["archived_anchors"])
        bad["version"] = "unreviewed-selector"
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            prompt_selection(bad)

    def test_selected_anchor_keeps_whole_relationship_bridge(self):
        p = selected_plan([activity()], "som_theatre_larp")
        text = "Dottern köper biljetter. De grälar om bussen men äter sedan kvällsmat tillsammans."
        life = {"details": [{"id": "d01", "text": text, "anchor_ids": ["som_theatre_larp"],
                             "origin": "ordinary_fiction", "significance": "central"},
                            {"id": "d02", "text": "Teater någon gång.", "anchor_ids": ["som_theatre_larp"],
                             "origin": "derived", "significance": "incidental"}]}
        before = copy.deepcopy(life)
        selected = passage_selection("person", life, p, 92)
        c = candidate(selected, "detail:d01")
        self.assertTrue(c["selected"])
        self.assertEqual(c["content"], text)
        self.assertEqual(c["inclusion_probability"], 1)
        self.assertEqual(selected["unbridged_selected_anchor_ids"], [])
        self.assertEqual(life, before)
        self.assertEqual(selected, passage_selection("person", {"details": list(reversed(life["details"]))}, p, 92))

    def test_unbridged_anchor_survives_and_is_not_rerolled(self):
        p = selected_plan([activity()], "som_theatre_larp")
        for seed in (0, 5, 100):
            s = passage_selection("person", {"details": []}, p, seed)
            self.assertEqual(s["unbridged_selected_anchor_ids"], ["som_theatre_larp"])
            self.assertEqual(candidate(s, "som_theatre_larp"), p["selected"][0])
            self.assertFalse(s["anchors_rerolled"])
            self.assertTrue(any(item["id"] == "som_theatre_larp" for item in prompt_selection(s)))

    def test_indirect_bridges_and_dependencies_keep_connected_material(self):
        p = selected_plan([activity()], "som_theatre_larp")
        life = {"details": [
            {"id": "d01", "text": "Hon går på teater.", "anchor_ids": ["som_theatre_larp"], "significance": "incidental"},
            {"id": "d02", "text": "Systern brukar köpa biljetterna; båda väntar vid kiosken.", "anchor_ids": ["d:d01"], "significance": "central"}]}
        s = passage_selection("person", life, p)
        self.assertTrue(candidate(s, "detail:d01")["selected"])
        self.assertTrue(candidate(s, "detail:d02")["selected"])
        self.assertEqual(candidate(s, "detail:d02")["dependency_detail_ids"], ["d01"])
        self.assertEqual(s["unresolved_anchor_ids"], [])

    def test_invalid_plan_cycles_and_unresolved_links_are_visible(self):
        p = selected_plan([activity()], "som_theatre_larp")
        changed = copy.deepcopy(p)
        changed["selected"][0]["content"] = "tampered"
        with self.assertRaises(ValueError):
            passage_selection("person", {"details": []}, changed)
        with self.assertRaises(ValueError):
            passage_selection("different", {"details": []}, p)
        cycle = {"details": [{"id": "a", "text": "A", "anchor_ids": ["b"]}, {"id": "b", "text": "B", "anchor_ids": ["a"]}]}
        with self.assertRaises(ValueError):
            passage_selection("person", cycle, p)
        s = passage_selection("person", {"details": [{"id": "a", "text": "A", "anchor_ids": ["unrecognized"]}]}, p)
        self.assertEqual(s["unresolved_anchor_ids"], ["unrecognized"])

    def test_timeline_order_and_prompt_projection(self):
        p = anchor_selection({"id": "person"}, [])
        timeline = [{"age": 12, "event": "Flyttade"}, {"age": 3, "event": "Började förskolan"}]
        s = passage_selection("person", {"timeline": timeline}, p)
        self.assertEqual(json.loads(candidate(s, "life:history")["content"])[0]["age"], 3)
        self.assertEqual(s, passage_selection("person", {"timeline": list(reversed(timeline))}, p))
        projection = prompt_selection(s)
        for item in projection:
            self.assertEqual(set(item), {"id", "anchor_ids", "detail_ids", "content", "reason"})
            self.assertEqual(item["content"], candidate(s, item["id"])["content"])
        self.assertEqual(s["version"], VERSION)
        self.assertEqual(s["policy"], POLICY)

    def test_empirical_editorial_rates_and_ordinary_relationship_preservation(self):
        rare = common = central = incidental = 0
        for seed in range(1000):
            rare += candidate(anchor_selection({"id": "p"}, [activity(3)], seed), "som_theatre_larp")["selected"]
            common += candidate(anchor_selection({"id": "p"}, [activity(70)], seed), "som_theatre_larp")["selected"]
            p = anchor_selection({"id": "p"}, [], seed)
            life = {"details": [{"id": "relationship", "text": "Mamman och dottern spelar kort efter maten.", "significance": "central"},
                                {"id": "decoration", "text": "Kortleken är blå.", "significance": "incidental"}]}
            s = passage_selection("p", life, p, seed)
            central += candidate(s, "detail:relationship")["selected"]
            incidental += candidate(s, "detail:decoration")["selected"]
        self.assertTrue(850 <= rare <= 970, rare)
        self.assertTrue(300 <= common <= 500, common)
        self.assertGreater(central, 850)
        self.assertLess(incidental, 260)


if __name__ == "__main__":
    unittest.main()
