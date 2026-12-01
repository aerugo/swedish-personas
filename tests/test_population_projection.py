"""A serving schema migration must preserve values, identities and authored text."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from population_projection import current_directory, project, read, write
from population_store import PopulationStore, project_row


class PopulationProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "population"
        (self.source / "shards").mkdir(parents=True)
        self.target = self.source / "current"
        write(self.source / "manifest.json", {"population_size": 2, "contract_sha256": "fixture", "foundation_outcomes_complete": True})
        rows = [{"index": i, "uuid": str(i), "name": "Person " + str(i),
                 "base.age": str(12 + i), "component.optional": "yes" if i else None,
                 "base.empty_fixture": None, "availability.optional": "assigned" if i else "outside eligibility",
                 "availability.empty_fixture": "unimplemented"} for i in range(2)]
        schema = pa.schema([(key, pa.int64() if key == "index" else pa.string()) for key in rows[0]])
        pq.write_table(pa.Table.from_pylist(rows, schema=schema), self.source / "shards/part-00000000-00000002.parquet")
        catalog = {key: {"id": key, "label": key, "type": "categorical"} for key in ("base.age", "component.optional", "base.empty_fixture")}
        write(self.source / "properties.json", catalog)
        write(self.source / "summary.json", {"population_size": 2, "properties": {
            key: {"assigned": n} for key, n in (("base.age", 2), ("component.optional", 1), ("base.empty_fixture", 0))}})
        write(self.source / "registry.json", {"components": [{"id": "optional", "enabled": True}], "gaps": [{"id": "empty_fixture"}]})
        write(self.source / "biographies.json", {"items": [{"base": {"age": 13, "empty_fixture": None}, "texts": {"persona": "Original text"}}]})

    def test_projection_physically_removes_empty_columns_and_preserves_conditional_values(self):
        original = (self.source / "biographies.json").read_bytes()
        result = project(self.source, self.target)
        self.assertTrue(result["all_retained_values_equal"])
        self.assertEqual(result["statistical_properties"], 2)
        self.assertEqual(current_directory(self.source), self.target)
        store = PopulationStore(self.target)
        self.addCleanup(store.close)
        self.assertEqual(store.person(0)["properties"]["component.optional"], None)
        self.assertEqual(store.person(1)["properties"]["component.optional"], "yes")
        self.assertEqual(store.person(0)["availability"], {"optional": "outside eligibility"})
        self.assertFalse(any("empty_fixture" in column for column in store.columns))
        self.assertTrue(store.metadata()["foundation_outcomes_complete"])
        self.assertEqual((self.source / "biographies.json").read_bytes(), original)
        self.assertEqual(read(self.target / "biographies.json")["items"][0]["texts"], {"persona": "Original text"})
        with self.assertRaises(ValueError):
            project(self.source, self.target)

    def test_mismatched_projection_is_not_selected(self):
        self.target.mkdir()
        write(self.target / "projection-acceptance.json", {"status": "passed", "parent_contract_sha256": "different"})
        with self.assertRaises(ValueError):
            current_directory(self.source)

    def test_stale_summary_cannot_discard_assigned_values(self):
        summary = read(self.source / "summary.json")
        summary["properties"]["component.optional"]["assigned"] = 0
        write(self.source / "summary.json", summary)
        with self.assertRaisesRegex(ValueError, "discard an assigned value"):
            project(self.source, self.target)
        self.assertFalse(self.target.exists())

    def test_empty_base_values_and_module_diagnostics_do_not_create_fields(self):
        catalog = {}
        row = {"index": 0, "id": "test", "base": {"name": "Test Person", "first_name": "Test", "last_name": "Person", "empty_fixture": None},
               "components": {"assignments": [], "unavailable": [{"reason": "module failed"}]}}
        projected = project_row(row, catalog)
        self.assertNotIn("base.empty_fixture", projected)
        self.assertTrue(all(c["role"] == "identifier" for c in catalog.values()))


if __name__ == "__main__":
    unittest.main()
