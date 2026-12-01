"""Housing projection preserves measured meaning without changing old inputs."""
import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_context import project_components
from rich_housing import HousingSampler, MEASUREMENT_SEMANTICS_VERSION, STATES
from rich_salience import anchor_selection


class HousingContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assignment = HousingSampler().sample(
            {"county_code": "12", "age": 41, "registered_sex_code": "2"},
            random.Random(5))["assignments"][0]

    def row(self, value):
        row = copy.deepcopy(self.assignment)
        row["value"] = value
        row["value_sv"] = row["value_labels"].get(value, value)
        return row

    def test_all_eight_measured_states_keep_raw_values_and_version(self):
        for state in STATES:
            row = self.row(state)
            before = copy.deepcopy(row)
            for precise in (False, True):
                projected = project_components([row], 2025, precise=precise)
                item = projected["items"][0]
                self.assertNotIn("projection", item)
                for key in ("id", "value", "unit", "origin", "reference_period", "reference_year"):
                    self.assertEqual(item[key], row[key])
                self.assertEqual(item["measurement_semantics_version"], MEASUREMENT_SEMANTICS_VERSION)
                self.assertEqual(item["sv"], "Registrerad boendeform den 31 december 2025: " + row["value_sv"] + ".")
                self.assertEqual(item["rule_ids"], ["registered_housing"])
                self.assertNotIn("distribution", item)
            self.assertEqual(row, before)

    def test_property_tenure_and_composite_categories_remain_distinct(self):
        projection = project_components([self.row("SMAG")])
        rule = projection["shared_rules"]["registered_housing"]
        self.assertIn("inte personens eget ägande", rule)
        self.assertIn("första- eller andrahandskontrakt", rule)
        self.assertIn("Registrerat boende kan skilja sig från faktiskt boende", rule)
        self.assertIn("villa, parhus eller radhus; exakt typ är inte vald", rule)
        self.assertIn("ägarlägenheter", rule)
        self.assertIn("fall där upplåtelseformen saknas; ingen delgrupp är utpekad", rule)
        self.assertIn("Antal rum, hyra, bolån och flyttdatum är inte tilldelade", rule)
        self.assertIn("förenliga vardagsdetaljer får utvecklas som fiktion", rule)
        special = project_components([self.row("SPBO")])["shared_rules"]["registered_housing"]
        self.assertIn("fastställer inte studentstatus, pension, funktionsnedsättning eller diagnos", special)

    def test_unknown_is_not_absence_or_other_housing(self):
        projection = project_components([self.row("ÖVRIGT")])
        self.assertEqual(projection["items"][0]["sv"],
                         "Registrerad boendeform den 31 december 2025: uppgift saknas.")
        self.assertIn("okänd boendeform, inte hemlöshet eller ett berättelseämne", projection["shared_rules"]["registered_housing"])
        other = project_components([self.row("OB")])
        self.assertEqual(other["items"][0]["sv"],
                         "Registrerad boendeform den 31 december 2025: övrigt boende.")
        self.assertNotEqual(projection["items"][0]["value"], other["items"][0]["value"])

    def test_unreviewed_sources_units_periods_states_and_versions_keep_all_evidence(self):
        changes = ({"unit": "household"}, {"reference_period": "31 December 2026"},
                   {"reference_year": 2026}, {"value": "TOT"}, {"value": False},
                   {"value": "new_category"}, {"source_ids": ["different_source"]},
                   {"measurement_semantics_version": "future-version"},
                   {"measurement_semantics_version": None})
        for change in changes:
            row = self.row("SMAG")
            row.update(change)
            projected = project_components([row], precise=True)
            item = projected["items"][0]
            self.assertEqual(item, {**row, "projection": "full_assignment_fallback"})
            self.assertEqual(projected["shared_rules"], {})

    def test_unmarked_housing_and_unreviewed_household_field_keep_fallback(self):
        row = self.row("SMAG")
        del row["measurement_semantics_version"]
        self.assertEqual(project_components([row])["items"][0], {**row, "projection": "full_assignment_fallback"})
        row.update(id="unreviewed_household_fixture", unit="household", reference_period="2024-12-31")
        self.assertEqual(project_components([row])["items"][0], {**row, "projection": "full_assignment_fallback"})

    def test_adding_housing_leaves_existing_projected_items_and_rules_unchanged(self):
        old = [{"id":"som_library", "label_sv":"Biblioteksbesök", "value":"quarterly_less_than_monthly",
                "value_sv":"test", "origin":"empirical_assignment", "unit":"person", "reference_period":"past 12 months"},
               {"id":"future_unreviewed", "value":{"nested":False}, "origin":"model_prior_assignment",
                "unit":"person", "reference_period":"lifetime", "notes":["Keep all scope."]}]
        for precise in (False, True):
            before = project_components(old, 2025, precise=precise)
            after = project_components(old + [self.row("SMAG")], 2025, precise=precise)
            after["items"].pop()
            del after["shared_rules"]["registered_housing"]
            self.assertEqual(after, before)
            self.assertNotIn("registered_housing", before["shared_rules"])

    def test_tiny_conditional_count_is_not_automatically_narrative_rarity(self):
        # The production rarity module is deliberately unchanged. Housing cell
        # weights are sampling weights, not an audited national rarity event.
        row = self.row("SPBO")
        person = {"id": "same-housing-person", "base": {"age": 41}}
        before = anchor_selection(person, [row])["candidates"][0]
        row["distribution"]["selected_probability"] = 1e-12
        row["distribution"]["probabilities"] = {"SPBO":1e-12, "rest":1-1e-12}
        after = anchor_selection(person, [row])["candidates"][0]
        self.assertIsNone(before["prevalence"]["probability"])
        self.assertIsNone(after["prevalence"]["probability"])
        self.assertEqual(before["inclusion_probability"], after["inclusion_probability"])


if __name__ == "__main__":
    unittest.main()
