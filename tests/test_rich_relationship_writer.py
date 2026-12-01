"""Relationship role projection; structural preservation is not prose fidelity."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_styleguide as sg
from rich_relationships import build_context, prompt_context
from rich_salience import anchor_selection, passage_selection
from test_rich_styleguide import fixture


def active_fixture():
    row, assignments, life, _, _ = fixture()
    row["base"].update(age=24, marital_status="ogift")
    assignments.extend([
        {"id": "young_adult_relationship_status", "value": "single",
         "origin": "empirical_assignment", "source_ids": ["self-report-source"],
         "unit": "person", "reference_period": "current self-description",
         "reference_year": 2025},
        {"id": "household_person_position", "value": {"position": "Bsamm"},
         "origin": "empirical_assignment", "source_ids": ["register-source"],
         "unit": "person", "reference_period": "2025-12-31",
         "reference_year": 2025},
    ])
    life["household"]["members"][0]["age"] = 4
    life["timeline"][0]["age"] = 20
    life["household"]["members"].append(
        {"id": "r2", "name": "Maja", "age": 25, "relation": "medboende",
         "co_resident": True, "registered_own_child": False,
         "household_child_position": False})
    # The free description can still contain a contradictory model expression.
    # Projection must preserve it as editable, not silently repair or certify it.
    life["household"]["description"] = "Bor med sin sambo Maja och sonen Erik."
    life["relationship_interpretation"] = {
        "member_id": "r2", "interpretation": "unresolved", "context": ""}
    anchors = anchor_selection(row, assignments, variant_seed=7)
    passages = passage_selection(row["id"], life, anchors, variant_seed=7)
    context = build_context(row["base"], assignments)
    return row, assignments, life, anchors, passages, context


def payload(inputs, *, context=True):
    row, assignments, life, anchors, passages, relationship = inputs
    return sg.build_payload(row["base"], assignments, life, anchors, passages,
                            relationship_context=relationship if context else None)


class RelationshipWriterTests(unittest.TestCase):
    def test_active_projection_changes_only_the_declared_roles(self):
        inputs = active_fixture()
        original, actual = payload(inputs, context=False), payload(inputs)
        expected_fixed = copy.deepcopy(original["givna_forhallanden"]["liv"])
        expected_fixed["household"].pop("description")
        expected_fixed.pop("relationship_interpretation")
        self.assertEqual(actual["givna_forhallanden"]["liv"], expected_fixed)
        for key in original:
            if key != "givna_forhallanden":
                self.assertEqual(actual[key], original[key])
        self.assertEqual(actual["givna_forhallanden"]["base"], original["givna_forhallanden"]["base"])
        self.assertEqual(set(actual) - set(original), {"relationssammanhang"})
        context = actual["relationssammanhang"]
        self.assertEqual(context["axes"], prompt_context(inputs[-1])["axes"])
        self.assertEqual(context["interpretation"], inputs[2]["relationship_interpretation"])
        self.assertEqual(context["interpretation_origin"], "fictional_elaboration")
        self.assertEqual(context["editable_household_description"], {
            "text": "Bor med sin sambo Maja och sonen Erik.",
            "status": "redigerbart fiktivt utkast"})
        self.assertEqual(actual["givna_forhallanden"]["liv"]["household"]["members"][1]["relation"],
                         "medboende")
        self.assertTrue(actual["givna_forhallanden"]["liv"]["household"]["members"][1]["co_resident"])
        self.assertEqual(context["axes"]["self_described_relationship"]["reference_period"],
                         "current self-description")
        self.assertEqual(context["axes"]["registered_household_position"]["reference_period"], "2025-12-31")

    def test_inactive_context_is_exact_legacy_payload_including_order(self):
        row, assignments, life, anchors, passages = fixture()
        args = (row["base"], assignments, life, anchors, passages)
        context = build_context(row["base"], assignments)
        self.assertFalse(context["applicable"])
        legacy = sg.build_payload(*args)
        opted_in = sg.build_payload(*args, relationship_context=context)
        self.assertEqual(json.dumps(legacy, ensure_ascii=False),
                         json.dumps(opted_in, ensure_ascii=False))
        self.assertNotIn("relationssammanhang", opted_in)

    def test_v1_prompt_unchanged_and_selection_never_rerolled(self):
        inputs = active_fixture()
        with patch("rich_salience.anchor_selection", side_effect=AssertionError("No redraw")), \
             patch("rich_salience.passage_selection", side_effect=AssertionError("No redraw")):
            actual = payload(inputs)
        self.assertEqual(actual["berattelsematerial"], payload(inputs, context=False)["berattelsematerial"])
        self.assertEqual(hashlib.sha256(sg.SYSTEM.encode()).hexdigest(),
                         "14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b")

    def test_lingering_fixed_partner_role_is_rejected_not_rewritten(self):
        inputs = active_fixture()
        inputs[2]["household"]["members"][1]["relation"] = "sambo"
        with self.assertRaisesRegex(ValueError, "medboende"):
            payload(inputs)
        self.assertEqual(inputs[2]["household"]["members"][1]["relation"], "sambo")

    def test_interpretation_requires_valid_link_and_explicit_romantic_context(self):
        for change, message in [
            ({"member_id": "missing"}, "exactly one"),
            ({"interpretation": "romantic", "context": ""}, "explicit fictional context"),
        ]:
            with self.subTest(change=change):
                inputs = active_fixture()
                inputs[2]["relationship_interpretation"].update(change)
                with self.assertRaisesRegex(ValueError, message):
                    payload(inputs)
        inputs = active_fixture()
        del inputs[2]["relationship_interpretation"]
        with self.assertRaisesRegex(ValueError, "required"):
            payload(inputs)

    def test_context_from_other_source_axes_is_rejected(self):
        inputs = active_fixture()
        inputs[-1]["axes"]["legal_marital_status"]["value"] = "gift"
        with self.assertRaisesRegex(ValueError, "differs from supplied source axes"):
            payload(inputs)

    def test_input_immutability_and_independent_output_objects(self):
        inputs = active_fixture()
        before = copy.deepcopy(inputs)
        result = payload(inputs)
        self.assertEqual(inputs, before)
        result["relationssammanhang"]["interpretation"]["context"] = "changed"
        result["relationssammanhang"]["axes"]["registered_household_position"]["value"]["position"] = "changed"
        result["relationssammanhang"]["editable_household_description"]["text"] = "changed"
        result["givna_forhallanden"]["liv"]["household"]["members"][1]["name"] = "changed"
        self.assertEqual(inputs, before)

    def test_missing_optional_household_description_is_not_invented(self):
        inputs = active_fixture()
        del inputs[2]["household"]["description"]
        result = payload(inputs)
        self.assertNotIn("editable_household_description", result["relationssammanhang"])
        self.assertNotIn("description", result["givna_forhallanden"]["liv"]["household"])


if __name__ == "__main__":
    unittest.main()
