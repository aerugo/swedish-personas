"""Known fictional relationships are usable links, never statistical evidence."""
import copy
import unittest

from test_rich_styleguide import fixture
import rich_pipeline as rp
from rich_salience import passage_selection


class LifeContextReferenceTests(unittest.TestCase):
    def setUp(self):
        self.row, self.assignments, self.life, self.anchors, _ = fixture()
        self.life["details"][2]["anchor_ids"] = ["r1"]

    def errors(self, **options):
        return rp.validate_life(self.life, self.row, self.assignments,
            schema_version=rp.LIFE_SCHEMA_VERSION, context_references=True, **options)

    def test_existing_relative_is_accepted_without_rewriting_or_empirical_promotion(self):
        before = copy.deepcopy(self.life)
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.life, before)
        self.life["major_attributes"].append({"attribute": "family claim", "value": "test",
            "origin": "empirical_assignment", "component_ids": ["r1"], "reason": "fictional relative"})
        self.assertTrue(any("unknown component id" in e for e in self.errors()))

    def test_missing_relative_and_legacy_validation_remain_strict(self):
        legacy = rp.validate_life(self.life, self.row, self.assignments,
                                 schema_version=rp.LIFE_SCHEMA_VERSION)
        self.assertTrue(any("unknown anchors" in e for e in legacy))
        self.life["details"][2]["anchor_ids"] = ["r99"]
        self.assertTrue(any("unknown anchors" in e for e in self.errors()))

    def test_work_reference_requires_actual_supplied_work(self):
        self.life["details"][2]["anchor_ids"] = ["established_work"]
        self.life["established_work"] = {"status": "validated", "work": {"tasks": ["invented"]}}
        self.assertTrue(any("unknown anchors" in e for e in self.errors()))
        for context in (None, {"status": "occupation_not_established", "work": None},
                        {"status": "catalogue_role_mismatch", "work": {"tasks": ["not accepted"]}}):
            self.assertTrue(any("unknown anchors" in e for e in self.errors(established_work=context)))
        self.assertEqual(self.errors(established_work={"status": "validated", "work": {"tasks": ["canonical"]}}), [])

    def test_ambiguous_namespaces_and_duplicate_members_are_rejected(self):
        for collision in ("d3", "church_of_sweden_membership"):
            with self.subTest(collision=collision):
                self.life["household"]["members"][0]["id"] = collision
                self.assertTrue(any("ambiguous anchor ids" in e for e in self.errors()))
        self.life["household"]["members"][0]["id"] = "r1"
        self.life["household"]["members"].append(copy.deepcopy(self.life["household"]["members"][0]))
        self.assertTrue(any("duplicates r1" in e for e in self.errors()))

    def test_context_reference_has_no_statistical_rarity_or_source_alias(self):
        plan = passage_selection(self.row["id"], self.life, self.anchors, variant_seed=7)
        actual = next(c for c in plan["candidates"] if c["id"] == "detail:d3")
        self.life["details"][2]["anchor_ids"] = []
        control = next(c for c in passage_selection(self.row["id"], self.life, self.anchors,
                       variant_seed=7)["candidates"] if c["id"] == "detail:d3")
        self.assertEqual(actual["anchor_ids"], [])
        self.assertEqual(actual["unresolved_anchor_ids"], ["r1"])
        # This field means unresolved statistical ancestry, not a missing relative.
        for key in ("inclusion_probability", "prevalence", "selected", "reasons"):
            self.assertEqual(actual[key], control[key])


if __name__ == "__main__":
    unittest.main()
