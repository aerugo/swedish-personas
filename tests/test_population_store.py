"""Meaningful count, search, missingness and projection checks without inference."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from population_store import PopulationStore, build_identity_index, project_row, merge_catalog, normalize_name
from population_build import biography_indices


def persona(index, name, age, value=None, scores=None):
    first, last = name.split(" ", 1)
    assigned = []
    unavailable = []
    if value is not None:
        assigned.append({"id": "activity", "label_sv": "Aktivitet", "value": value,
            "origin": "empirical_assignment", "unit": "person", "source_ids": ["test"],
            "value_labels": {"yes": "Ja", "no": "Nej"}})
    else:
        unavailable.append({"id": "activity", "reason": "outside measured age eligibility"})
    if scores:
        assigned.append({"id": "personality", "value": scores, "origin": "model_prior_assignment"})
    return {"index": index, "id": f"{index:032x}", "seed": 1,
        "base": {"uuid": f"{index:032x}", "name": name, "first_name": first, "last_name": last,
            "age": age, "sex": "Kvinna" if index % 2 else "Man", "kommun": "Luleå", "lan": "Norrbotten",
            "grounded_dossier": {"do_not_repeat": "source evidence"}},
        "components": {"assignments": assigned, "unavailable": unavailable}}


class PopulationStoreTests(unittest.TestCase):
    def setUp(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        (self.directory / "shards").mkdir()
        self.rows = [persona(0, "Åsa Öberg", 12), persona(1, "Åsa Öberg", 33, "yes", {"openness": 61}),
                     persona(2, "Örjan Andersson", 70, "no", {"openness": 42})]
        catalog = {}
        projections = [project_row(row, catalog) for row in self.rows]
        keys = sorted(set().union(*(row.keys() for row in projections)))
        schema = pa.schema([(k, pa.int64() if k == "index" else pa.string()) for k in keys])
        pq.write_table(pa.Table.from_pylist(projections, schema=schema), self.directory / "shards" / "part-00000000-00000003.parquet")
        (self.directory / "manifest.json").write_text(json.dumps({"population_size": 3}))
        (self.directory / "properties.json").write_text(json.dumps(catalog))
        build_identity_index(self.directory)
        self.store = PopulationStore(self.directory)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_projection_preserves_every_value_and_nested_dimension(self):
        person = self.store.person(1)
        self.assertEqual(person["properties"]["component.personality"], {"openness": 61})
        self.assertEqual(person["properties"]["component.personality.openness"], 61)
        self.assertEqual(person["origins"]["personality"], "model_prior_assignment")
        self.assertFalse(any("dossier" in key for key in person["properties"]))
        self.assertEqual(self.store.catalog["component.activity"]["label"], "Aktivitet")

    def test_missing_is_distinct_from_negative_and_retains_reason(self):
        stats = self.store.distribution("component.activity")
        self.assertEqual((stats["total"], stats["assigned"], stats["missing"]), (3, 2, 1))
        self.assertEqual({row["value"]: row["count"] for row in stats["values"]}, {"yes": 1, "no": 1})
        self.assertEqual(self.store.person(0)["availability"]["activity"], "outside measured age eligibility")
        self.assertEqual(self.store.count({"component.activity": [None]}), 1)

    def test_names_keep_unicode_and_search_folds_accents_surname_and_ids(self):
        results = self.store.search("Asa Oberg")
        self.assertEqual(results["total"], 2)
        self.assertEqual(results["results"][0]["name"], "Åsa Öberg")
        self.assertEqual(self.store.search("Öberg")["total"], 2)
        self.assertEqual(self.store.search("Andersson")["results"][0]["index"], 2)
        self.assertEqual(self.store.search(f"{2:032x}")["results"][0]["index"], 2)
        self.assertEqual(self.store.search("2")["total"], 1)
        self.assertEqual(self.store.search("asa", limit=1, offset=1)["results"][0]["index"], 1)
        self.assertEqual(self.store.search("berg")["total"], 2)
        self.assertEqual(self.store.search("berg asa")["total"], 2)
        self.assertEqual(self.store.search("11111111111111111111111111111111")["total"], 0)
        self.assertIsNone(self.store.person("11111111111111111111111111111111"))
        self.assertEqual(self.store.person(f"{2:032x}")["index"], 2)
        self.assertEqual(self.store.search("berg", mode="prefix")["total"], 0)

    def test_numeric_ranges_and_crosstabs_count_actual_records(self):
        self.assertEqual(self.store.count({"base.age": {"min": 30, "max": 40}}), 1)
        self.assertEqual(self.store.count({"base.age": {"min": 12, "max": 33, "max_exclusive": True}}), 1)
        self.assertEqual(self.store.count({"base.age": {"min": 12, "max": 33}}), 2)
        stats = self.store.distribution("base.age")
        self.assertEqual((stats["min"], stats["max"]), (12, 70))
        self.assertAlmostEqual(stats["mean"], 115/3)
        table = self.store.crosstab("base.sex", "component.activity")
        self.assertEqual(sum(row["count"] for row in table["cells"]), 3)
        filtered = self.store.distribution("component.activity", {"base.age": {"min": 18}})
        self.assertEqual(filtered["total"], 2)
        self.assertEqual(filtered["missing"], 0)

    def test_pagination_reaches_records_beyond_one_hundred_thousand(self):
        self.store.sqlite.close()
        self.store.sqlite = None
        self.store.manifest["population_size"] = 100_005
        self.store.connection.execute('''CREATE OR REPLACE VIEW people AS
            SELECT range AS "index", lpad(to_hex(range),32,'0') AS uuid,
                'Åsa Öberg' AS name, 'asa oberg' AS search_name,
                '33' AS "base.age", 'Kvinna' AS "base.sex",
                'Luleå' AS "base.kommun", 'Norrbotten' AS "base.lan"
            FROM range(100005)''')
        page = self.store.search("berg", offset=100_001, limit=100)
        self.assertEqual(page["total"], 100_005)
        self.assertEqual([row["index"] for row in page["results"]], [100_001, 100_002, 100_003, 100_004])
        self.assertEqual(self.store.search("berg", offset=100_005)["results"], [])
        with self.assertRaises(ValueError):
            self.store.search("berg", offset=100_006)

    def test_sql_injection_and_invalid_filters_are_rejected_or_literal(self):
        self.assertEqual(self.store.search("' OR 1=1 --")["total"], 0)
        with self.assertRaises(ValueError):
            self.store.count({'base.age"; DROP TABLE people; --': [1]})
        with self.assertRaises(ValueError):
            self.store.count({"base.age": {"min": float("nan")}})
        with self.assertRaises(ValueError):
            self.store.search("", limit=10000)
        self.assertEqual(self.store.count(), 3)

    def test_fixed_sample_is_independent_reproducible_unique_and_full_range(self):
        indices = biography_indices(10_000_000)
        self.assertEqual(indices, biography_indices(10_000_000))
        self.assertEqual(len(indices), len(set(indices)))
        self.assertEqual(len(indices), 100)
        self.assertGreater(max(indices), 9_000_000)
        self.assertLess(min(indices), 200_000)


if __name__ == "__main__":
    unittest.main()
