"""Opt-in source scope changes presentation, never sampled facts or old payloads."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_context import VERSION_SCOPE, project_components


def row(ident, value, source, year, period, **extra):
    result = {"id": ident, "label_sv": "Testmått", "value": value,
              "value_sv": value, "origin": "empirical_assignment", "unit": "person",
              "reference_period": period, "source_ids": [source],
              "notes": ["Retain original source limitations."],
              "distribution": {"probabilities": {"observed_state": .25}}, "draw": .2}
    if year is not None:
        result["reference_year"] = year
    result.update(extra)
    return result


def rows():
    return [
        row("health_good_general_health", "does_not_meet_measure", "fhm_health_report_2024", 2024, "current self-report"),
        row("health_good_general_health_positive", "future_state", "future_source", 2030, "unknown period"),
        row("ulf_F556", "yes", "scb_leisure_expanded", 2022, "past 12 months"),
        row("household_person_position", {"household_type": "SMUB", "position": "Bsamm"},
            "scb_household_position", None, "31 December 2025"),
        row("young_adult_relationship_status", "single", "fhm_ungkab23", 2023, "current self-report"),
        row("health_good_mental_wellbeing", "meets_measure", "fhm_mental_2024", 2024, "past two weeks"),
    ]


def project(items, reference_year=2025):
    return project_components(items, reference_year, precise=True, scope_clarifications=True)


class ContextScopeTests(unittest.TestCase):
    def test_archived_projection_bytes_remain_unchanged(self):
        # Filled from the pre-change module for exactly rows(), not a new output
        # approved by its own implementation. Include an unknown full fallback.
        expected = {
            False: "7d863282abfbe776120a348e9465528eaab53f001ff816ba2c9a46bdf3604cf2",
            True: "e832c9e847ac21b45fe862a9715040a4cf2a4a93509d9b1d2856c2e4bb5318f5",
        }
        for precise, digest in expected.items():
            old_mode = project_components(rows(), 2025, precise=precise)
            explicit_default = project_components(rows(), 2025, precise=precise, scope_clarifications=False)
            self.assertEqual(old_mode, explicit_default)
            encoded = json.dumps(old_mode, ensure_ascii=False).encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), digest)

    def test_scope_flag_requires_explicit_precise_mode_and_valid_snapshot(self):
        with self.assertRaisesRegex(ValueError, "requires precise=True"):
            project_components(rows(), scope_clarifications=True)
        for flag in (None, 1, "true"):
            with self.assertRaisesRegex(ValueError, "must be a boolean"):
                project_components(rows(), precise=True, scope_clarifications=flag)
        for year in (True, "2025", 2025.0):
            with self.assertRaisesRegex(ValueError, "integer persona"):
                project(rows(), year)
        self.assertEqual(project(rows())["version"], VERSION_SCOPE)

    def test_health_complement_remains_a_broad_category_not_good_health_or_diagnosis(self):
        source = rows()[0]
        for state, categories in (
            ("does_not_meet_measure", "någorlunda, dåligt eller mycket dåligt"),
            ("meets_measure", "bra eller mycket bra"),
        ):
            source["value"] = state
            item = project([source])["items"][0]
            self.assertEqual(item["value"], state)
            self.assertIn(categories, item["measurement_boundary_sv"])
            self.assertIn("ingen enskild kategori är vald", item["measurement_boundary_sv"])
            self.assertIn("psykiskt välbefinnande ändrar inte denna kategori", item["measurement_boundary_sv"])
            self.assertIn("funktionsförmåga är inte bestämda", item["measurement_boundary_sv"])
        mental = rows()[-1]
        self.assertEqual(project([mental])["items"],
                         project_components([mental], 2025, precise=True)["items"])

    def test_holiday_source_year_is_not_the_personal_event_date(self):
        source = rows()[2]
        for state in ("yes", "no"):
            source["value"] = state
            for year in (2025, 2026, None):
                out = project([source], year)
                item = out["items"][0]
                self.assertEqual(item["reference_year"], 2022)
                self.assertEqual(item["reference_period"], "past 12 months")
                self.assertEqual(item["value"], state)
                boundary = item["measurement_boundary_sv"]
                self.assertIn("Källans observation gäller 2022", boundary)
                self.assertIn("de senaste tolv månaderna i personans liv", boundary)
                self.assertIn("Källåret anger inte när personans resa inträffade", boundary)
                self.assertIn("som modellantagande", boundary)
                self.assertIn("reseprevalens har inte mätts på nytt", boundary)
                if year is not None:
                    self.assertIn("personans referensår " + str(year), boundary)
                else:
                    self.assertNotIn("persona_reference_year", out)
                    self.assertIn("aktuella referenstidpunkt", boundary)

    def test_inferred_pair_and_single_self_report_are_preserved_without_reroll(self):
        source = rows()[3:5]
        before = copy.deepcopy(source)
        out = project(source)
        household, relationship = out["items"]
        self.assertEqual(household["value"], {"household_type": "SMUB", "position": "Bsamm"})
        self.assertEqual(relationship["value"], "single")
        self.assertIn("registerklassificering", household["measurement_boundary_sv"])
        self.assertIn("aktuella självbeskrivning", relationship["measurement_boundary_sv"])
        rule = out["shared_rules"]["scope_household_inference"]
        for phrase in ("Även utan gemensamt barn", "minst 18 år", "olika kön", "mindre än 15 år",
                       "inte är nära släkt", "endast ett möjligt sambopar", "ingen särskild förklaring"):
            self.assertIn(phrase, rule)
        self.assertEqual(source, before)
        # No new compulsory narrative content or inferred single/partnered flag.
        self.assertIn("Utelämnande är tillåtet", out["shared_rules"]["scope_realisation"])
        self.assertIn("ej tilldelade uppgifter till säkra nekanden", out["shared_rules"]["scope_realisation"])

    def test_other_household_positions_do_not_become_inferred_pairs(self):
        source = rows()[3]
        for position in ("BBarn", "Bensf", "Bensm", "Bgift", "Bbild", "Bovri"):
            source["value"]["position"] = position
            actual = project([source])
            old = project_components([source], 2025, precise=True)
            self.assertEqual(actual["items"], old["items"])
            self.assertEqual(actual["shared_rules"], old["shared_rules"])

    def test_unreviewed_source_year_state_unit_and_window_keep_full_evidence(self):
        for original in (rows()[0], rows()[2], rows()[3], rows()[4]):
            for change in ({"source_ids": ["replacement_source"]}, {"reference_year": 2030},
                           {"reference_period": "lifetime"}, {"unit": "household"},
                           {"value": "future_state"}):
                source = {**copy.deepcopy(original), **change}
                before = copy.deepcopy(source)
                out = project([source])
                self.assertEqual(out["items"][0], {**source, "projection": "full_assignment_fallback"})
                self.assertEqual(out["shared_rules"], {})
                self.assertEqual(source, before)

    def test_new_projection_only_adds_targeted_boundaries_and_never_changes_assignments(self):
        source = rows()
        before = copy.deepcopy(source)
        legacy = project_components(source, 2025, precise=True)
        out = project(source)
        self.assertEqual(out["global_rules"], legacy["global_rules"])
        for old, new in zip(legacy["items"], out["items"]):
            cleaned = copy.deepcopy(new)
            if "rule_ids" in cleaned:
                cleaned["rule_ids"] = [r for r in cleaned["rule_ids"] if not r.startswith("scope_")]
            cleaned.pop("measurement_boundary_sv", None)
            self.assertEqual(cleaned, old)
        self.assertEqual(source, before)
        out["items"][3]["value"]["position"] = "changed projection only"
        self.assertEqual(source, before)


if __name__ == "__main__":
    unittest.main()
