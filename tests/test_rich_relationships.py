"""Source axes and unusual arrangements, without prose guessing or resampling."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_relationships import (VERSION, build_context, life_prompt, prompt_context,
                                validate_interpretation, writer_context)


def sources(state="single", role="Bsamm"):
    return [{"id": "young_adult_relationship_status", "value": state,
             "origin": "empirical_assignment", "unit": "person",
             "source_ids": ["fhm_ungkab23"], "reference_year": 2023,
             "reference_period": "current self-report",
             "distribution": {"probabilities": {"single": .51}},
             "notes": ["Not co-residence or legal marriage"]},
            {"id": "household_person_position",
             "value": {"household_type": "SMUB", "position": role},
             "origin": "empirical_assignment", "unit": "person",
             "source_ids": ["scb_household_position"],
             "reference_period": "31 December 2025"}]


def life(kind="unresolved", explanation=""):
    return {"household": {"description": "Bor med Saga i Södertälje.", "members": [
        {"id": "r1", "name": "Saga", "age": 22, "co_resident": True,
         "relation": "medboende", "registered_own_child": False,
         "household_child_position": False},
        {"id": "r2", "name": "Lena", "relation": "mor", "age": 48,
         "co_resident": False, "registered_own_child": False,
         "household_child_position": False}]},
        "relationship_interpretation": {"member_id": "r1", "interpretation": kind,
                                         "context": explanation},
        "details": [{"id": "d1", "text": "Olof och Saga spelar brädspel.",
                     "origin": "fictional_elaboration"}],
        "timeline": [{"age": 22, "event": "Flyttar in i bostaden."}]}


class RelationshipContextTests(unittest.TestCase):
    def setUp(self):
        self.base = {"age": 23, "marital_status": "ogift"}
        self.assignments = sources()
        self.context = build_context(self.base, self.assignments)

    def test_three_axes_and_raw_provenance_preserved_without_mutation(self):
        original = copy.deepcopy((self.base, self.assignments))
        context = build_context(self.base, self.assignments)
        self.assertTrue(context["applicable"])
        self.assertEqual(context["version"], VERSION)
        self.assertEqual(context["axes"]["legal_marital_status"]["value"], "ogift")
        self.assertEqual(context["axes"]["self_described_relationship"]["provenance"], self.assignments[0])
        self.assertEqual(context["axes"]["registered_household_position"]["provenance"], self.assignments[1])
        context["axes"]["self_described_relationship"]["provenance"]["notes"].append("changed copy")
        self.assertEqual((self.base, self.assignments), original)

    def test_missing_or_unknown_self_description_is_not_single(self):
        for assignments in ([], sources()[1:], sources(state="not_yet_supported")):
            with self.subTest(assignments=assignments):
                context = build_context(self.base, assignments)
                self.assertFalse(context["applicable"])
                self.assertIsNone(prompt_context(context))
                self.assertIsNone(writer_context({}, context))
                self.assertEqual(life_prompt(context), "")
                self.assertEqual(validate_interpretation({}, context), [])
        absent = build_context(self.base, sources()[1:])["axes"]["self_described_relationship"]
        self.assertEqual(absent, {"assigned": False, "value": None, "provenance": None})

    def test_nonpaired_roles_preserve_all_values_without_extension(self):
        for role in ("Bensm", "Bbild", "BBarn", "Bovri", None, []):
            context = build_context({"marital_status": "gift"}, sources(role=role))
            self.assertFalse(context["applicable"])
            self.assertEqual(context["axes"]["registered_household_position"]["value"]["position"], role)
            self.assertEqual(context["axes"]["legal_marital_status"]["value"], "gift")

    def test_unresolved_is_valid_without_explanation_or_breakup(self):
        original = life()
        snapshot = copy.deepcopy(original)
        self.assertEqual(validate_interpretation(original, self.context), [])
        projected = writer_context(original, self.context)
        self.assertEqual(projected["interpretation"]["context"], "")
        self.assertEqual(projected["interpretation"]["interpretation"], "unresolved")
        self.assertEqual(original, snapshot)

    def test_romantic_single_or_other_keeps_unusual_combination_with_context(self):
        for state in ("single", "other"):
            context = build_context(self.base, sources(state=state))
            self.assertIn("explicit fictional context", " ".join(
                validate_interpretation(life("romantic"), context)))
            unusual = life("romantic", "De står varandra romantiskt nära; Olof beskriver ändå sin relationsstatus som singel.")
            self.assertEqual(validate_interpretation(unusual, context), [])
            self.assertEqual(writer_context(unusual, context)["axes"]["self_described_relationship"]["value"], state)

    def test_other_source_states_do_not_force_explanation_or_monogamy(self):
        for state in ("one_relationship", "multiple_parallel_relationships"):
            context = build_context(self.base, sources(state=state))
            self.assertEqual(validate_interpretation(life("romantic"), context), [])
            self.assertEqual(writer_context(life("romantic"), context)["axes"]["self_described_relationship"]["value"], state)

    def test_nonromantic_does_not_erase_legal_marriage_or_register_spouse(self):
        context = build_context({"marital_status": "gift"}, sources(role="Bgift"))
        self.assertEqual(validate_interpretation(life("nonromantic"), context), [])
        axes = writer_context(life("nonromantic"), context)["axes"]
        self.assertEqual(axes["legal_marital_status"]["value"], "gift")
        self.assertEqual(axes["registered_household_position"]["value"]["position"], "Bgift")

    def test_counterpart_must_be_one_named_existing_nonself_coresident(self):
        for member_id in ("self", "missing", "", None):
            current = life()
            current["relationship_interpretation"]["member_id"] = member_id
            self.assertTrue(validate_interpretation(current, self.context))
        current = life()
        current["household"]["members"][0]["co_resident"] = 1
        self.assertIn("co_resident", " ".join(validate_interpretation(current, self.context)))
        current = life()
        current["household"]["members"].append(copy.deepcopy(current["household"]["members"][0]))
        self.assertIn("exactly one", " ".join(validate_interpretation(current, self.context)))

    def test_legacy_relation_cannot_bypass_typed_interpretation(self):
        for label in ("sambo", "partner", "hustru", None):
            current = life()
            current["household"]["members"][0]["relation"] = label
            self.assertIn("medboende", " ".join(validate_interpretation(current, self.context)))
        # Unrelated family labels and all child/chronology facts remain untouched.
        projected = writer_context(life(), self.context)
        self.assertEqual(life()["household"]["members"][1]["relation"], "mor")
        self.assertNotIn("members", projected)

    def test_description_is_preserved_only_as_editable_not_verified_prose(self):
        current = life()
        current["household"]["description"] = "Bor med sin sambo Saga."
        projected = writer_context(current, self.context)
        self.assertEqual(projected["editable_household_description"], {
            "text": "Bor med sin sambo Saga.", "status": "redigerbart fiktivt utkast"})
        # This intentionally exposes the prose boundary: it is not semantic NLP.
        self.assertEqual(validate_interpretation(current, self.context), [])
        self.assertEqual(current["household"]["description"], "Bor med sin sambo Saga.")

    def test_no_rewritten_source_values_can_be_smuggled_into_interpretation(self):
        for extra in ("axes", "self_described_relationship_status", "origin"):
            current = life()
            current["relationship_interpretation"][extra] = "one_relationship"
            self.assertIn("exactly", " ".join(validate_interpretation(current, self.context)))
        for malformed in (None, False, [], {}, {"member_id": "r1"}):
            current = life()
            current["relationship_interpretation"] = malformed
            self.assertTrue(validate_interpretation(current, self.context))

    def test_old_record_readable_without_optin_but_required_extension_missing_fails(self):
        current = life()
        del current["relationship_interpretation"]
        snapshot = copy.deepcopy(current)
        self.assertEqual(validate_interpretation(current, self.context, require_schema=False), [])
        self.assertIn("required", " ".join(validate_interpretation(current, self.context)))
        self.assertEqual(current, snapshot)
        with self.assertRaises(ValueError):
            writer_context(current, self.context)

    def test_compact_axes_keep_measurement_period_and_source_year_distinct(self):
        projected = prompt_context(self.context)
        described = projected["axes"]["self_described_relationship"]
        self.assertEqual(described["reference_year"], 2023)
        self.assertEqual(described["reference_period"], "current self-report")
        self.assertEqual(described["origin"], "empirical_assignment")
        self.assertNotIn("distribution", described)
        self.assertEqual(projected["axes"]["registered_household_position"]["reference_period"], "31 December 2025")
        self.assertEqual(json.loads(json.dumps(self.context)), self.context)

    def test_duplicate_source_or_forged_applicability_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            build_context(self.base, self.assignments + [self.assignments[0]])
        forged = copy.deepcopy(self.context)
        forged["applicable"] = False
        with self.assertRaisesRegex(ValueError, "applicability"):
            prompt_context(forged)

    def test_actual_olof_regression_sources_retained_and_old_sambo_not_validated(self):
        path = ROOT / "artifacts/rich/gemma_interaction20_check/profiles/9155bca38a801fbe2650717a65b0be49.json"
        if not path.exists():
            self.skipTest("Frozen development profile unavailable")
        original_bytes = path.read_bytes()
        profile = json.loads(original_bytes)
        context = build_context(profile["base"], profile["selected_components"])
        self.assertTrue(context["applicable"])
        self.assertEqual(context["axes"]["self_described_relationship"]["value"], "single")
        self.assertEqual(context["axes"]["registered_household_position"]["value"],
                         {"household_type": "SMUB", "position": "Bsamm"})
        current = copy.deepcopy(profile["life_record"])
        current["relationship_interpretation"] = {"member_id": "r1", "interpretation": "unresolved", "context": ""}
        self.assertIn("medboende", " ".join(validate_interpretation(current, context)))
        next(m for m in current["household"]["members"] if m["id"] == "r1")["relation"] = "medboende"
        self.assertEqual(validate_interpretation(current, context), [])
        self.assertEqual(current["timeline"], profile["life_record"]["timeline"])
        self.assertEqual(current["details"], profile["life_record"]["details"])
        self.assertEqual(path.read_bytes(), original_bytes)


if __name__ == "__main__":
    unittest.main()
