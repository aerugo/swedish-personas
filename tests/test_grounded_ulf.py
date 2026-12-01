"""Source-boundary and Monte Carlo checks; fixtures are not a population sample."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import grounded_ulf as ulf
from grounded_prose import FIELDS


def fake_base(index, age=40, sex="Kvinna"):
    return {"uuid": f"synthetic-unit-fixture-{index}", "age": age, "sex": sex,
            "grounded_dossier": {"identity": {"name": f"Testperson {index}"}, "facts": [],
                                 "sources": {}, "assignments": [],
                                 "field_states": {field: "undisclosed" for field in FIELDS}}}


class ULFEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cache = self.root / "data/grounded_ulf"
        shutil.copytree(ulf.CACHE, self.cache)
        self.root_patch = patch.object(ulf, "ROOT", self.root)
        self.cache_patch = patch.object(ulf, "CACHE", self.cache)
        self.root_patch.start()
        self.cache_patch.start()

    def tearDown(self):
        self.cache_patch.stop()
        self.root_patch.stop()
        self.temp.cleanup()

    def alter_cell(self, name, values):
        """Create a deliberate fixture variant, with its own correct manifest hash."""
        path = self.cache / f"{name}_2025.json"
        table = json.loads(path.read_text())
        cell = table["data"][0]
        cell["values"] = values
        path.write_text(json.dumps(table))
        manifest_path = self.cache / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["sources"][name]["artifacts"][f"data/grounded_ulf/{name}_2025.json"] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest))
        return tuple(cell["key"][:3])

    def test_changed_source_bytes_fail_before_any_assignments(self):
        path = self.cache / "economy_2025.json"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            ulf.enrich_population([fake_base(0)], 33)

    def test_suppressed_cell_is_missing_but_real_zero_remains_zero(self):
        key = self.alter_cell("leisure", ["..", ".."])
        self.assertNotIn(key, ulf.load_sources()[0]["leisure"])
        self.alter_cell("leisure", ["0", "0"])
        self.assertEqual(ulf.load_sources()[0]["leisure"][key]["estimate_percent"], 0)

    def test_age_boundaries_and_no_child_or_unknown_sex_extrapolation(self):
        self.assertEqual([ulf.age_band(age) for age in [0, 15, 16, 24, 25, 34, 35, 84, 85, 100]],
                         [None, None, "16-24", "16-24", "25-34", "25-34", "35-44", "75-84", "85+", "85+"])
        rows = ulf.enrich_population([fake_base(0, 15), fake_base(1, 40, "unknown")], 33)
        for row in rows:
            self.assertEqual(row["grounded_dossier"]["facts"], [])
            self.assertEqual(row["grounded_dossier"]["assignments"], [])

    def test_missing_age_cell_is_not_replaced_by_nearby_or_national_cell(self):
        tables, sources = ulf.load_sources()
        for table in tables.values():
            for key in list(table):
                if key[1] == "35-44":
                    del table[key]
        with patch.object(ulf, "load_sources", return_value=(tables, sources)):
            rows = ulf.enrich_population([fake_base(1, 40)], 44)
        self.assertEqual(rows[0]["grounded_dossier"]["facts"], [])
        self.assertEqual(rows[0]["grounded_dossier"]["assignments"], [])

    def test_contradictory_exclusive_category_rates_are_rejected(self):
        tables, sources = ulf.load_sources()
        for topic in ("economy", "wellbeing"):
            for cell in tables[topic].values():
                cell["estimate_percent"] = 60
        with patch.object(ulf, "load_sources", return_value=(tables, sources)):
            with self.assertRaisesRegex(ValueError, "exceed 100"):
                ulf.enrich_population([fake_base(1)], 44)

    def test_zero_and_residual_categories_do_not_become_life_claims(self):
        tables, sources = ulf.load_sources()
        for table in tables.values():
            for cell in table.values():
                cell["estimate_percent"] = 0
        with patch.object(ulf, "load_sources", return_value=(tables, sources)):
            row = ulf.enrich_population([fake_base(1)], 44)[0]
        self.assertEqual(row["grounded_dossier"]["facts"], [])
        self.assertEqual(len(row["grounded_dossier"]["assignments"]), 2)
        self.assertEqual(row["grounded_dossier"]["assignments"][0]["value"], False)
        self.assertEqual(row["grounded_dossier"]["assignments"][1]["value"], "unexpanded_remainder")

    def test_reordering_people_does_not_change_their_draws(self):
        source = [fake_base(i) for i in range(20)]
        left = ulf.enrich_population(copy.deepcopy(source), 919)
        right = ulf.enrich_population(list(reversed(copy.deepcopy(source))), 919)
        self.assertEqual({r["uuid"]: r for r in left}, {r["uuid"]: r for r in right})

    def test_5000_fixture_draws_match_their_eligible_cell_expectations(self):
        # Purposefully balanced synthetic test cases, NOT Sweden population weights.
        fixtures = [fake_base(i, 16 + i % 85, "Kvinna" if i % 2 else "Man") for i in range(5000)]
        rows = ulf.enrich_population(fixtures, 20261128)
        audit = ulf.audit_ulf(rows)
        self.assertTrue(audit["all_within_simulation_tolerance"], audit)
        self.assertGreater(len(audit["observations"]), 5)
        self.assertIn("Not population representativeness", audit["meaning"])
        observed_values = {a["value"] for r in rows for a in r["grounded_dossier"]["assignments"]}
        self.assertTrue({"E210", "E211", "R830", "R840", "unexpanded_remainder"} <= observed_values)
        for row in rows:
            facts = row["grounded_dossier"]["facts"]
            self.assertFalse({"ulf_E210", "ulf_E211"} <= {fact["id"] for fact in facts})
            self.assertFalse({"ulf_R830", "ulf_R840"} <= {fact["id"] for fact in facts})


if __name__ == "__main__":
    unittest.main()
