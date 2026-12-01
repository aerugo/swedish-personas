"""Released-v3 contract fingerprints and legacy/current import compatibility.

Fingerprints were recorded before extraction on 1 December 2026. They protect
column types/order and exact model requests, not implementation formatting.
"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import dataset_schema as data
import work_contracts as work


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class SharedContractTests(unittest.TestCase):
    def test_staged_legacy_writer_remains_standard_library_only(self):
        source = Path(__file__).resolve().parents[1] / "src"
        with tempfile.TemporaryDirectory() as temporary:
            for name in ("prose_generate.py", "work_contracts.py"):
                shutil.copy2(source / name, Path(temporary) / name)
            result = subprocess.run([sys.executable, "-S", str(Path(temporary) / "prose_generate.py"),
                                     "--help"], capture_output=True, text=True, check=True)
        self.assertIn("--catalogue", result.stdout)

    def test_storage_and_work_schema_match_pre_extraction_contract(self):
        contract = {
            "schemas": {name: [(f.name, str(f.type), f.nullable) for f in getattr(data, name)]
                        for name in ("SCHEMA", "SEED_SCHEMA", "CONDITION_SCHEMA")},
            "fields": {"STRUCTURED": data.STRUCTURED, "SEED": data.SEED,
                       "TEXT": data.TEXT, "INTS": sorted(data.INTS)},
            "work": {"COMPUTER": work.COMPUTER, "SENIORITY": work.SENIORITY,
                     "schema": work.profile_schema(["1234-01", "1234-02"], ["Exempelyrke"])},
        }
        self.assertEqual(fingerprint(contract),
                         "867606cd659b635d336c1437caaeac61174c92207c5d325257e8dc2fad9aadb3")

    def test_current_and_legacy_imports_share_one_contract(self):
        import generate
        import prose_generate
        import export_hub
        import export_hub_v3
        import rich_export
        import rich_work
        for module in (generate, rich_export):
            self.assertIs(module.SCHEMA, data.SCHEMA)
            self.assertIs(module.SEED_SCHEMA, data.SEED_SCHEMA)
        for module in (export_hub, export_hub_v3, rich_export):
            self.assertIs(module.STRUCTURED, data.STRUCTURED)
            self.assertIs(module.TEXT, data.TEXT)
        for module in (prose_generate, rich_export, rich_work):
            self.assertIs(module.profile_schema, work.profile_schema)
        self.assertIs(prose_generate.work_profile, work.work_profile)

    def test_legacy_work_request_and_rounding_are_unchanged(self):
        seed = {"occupation_code": "1234", "first_name": "Åsa", "last_name": "Öberg",
                "sex": "Kvinna", "age": 42, "kommun": "Malmö", "lan": "Skåne",
                "education_level": "eftergymnasial", "employment_status": "anställd",
                "occupation": "Exempelyrke", "industry": "Tillverkning"}
        tasks = ["Kontrollera ett underlag", "Förbereda en leverans",
                 "Samordna ett arbetslag", "Dokumentera utfört arbete"]
        catalogue = {"1234": {"tasks": [{"task_id": f"1234-0{i + 1}", "task": task}
                                       for i, task in enumerate(tasks)]}}
        taxonomy = {"1230": {"titles": ["Exempelyrke"], "label": "Exempel",
                             "definition": "En provgrupp", "skills": []}}
        result = {"job_title": "Exempelyrke", "workplace": "En verkstad", "seniority": "erfaren",
                  "tools": ["En mätare", "En journal"],
                  "tasks": [{"task_id": f"1234-0{i + 1}", "share_percent": share,
                             "detail": "Kontrollera den aktuella uppgiften."}
                            for i, share in enumerate((10, 20, 20, 20))]}
        case = self

        class Client:
            def attempt(self, system, user, schema, seed, check):
                case.assertEqual(fingerprint(dict(system=system, user=user, schema=schema, seed=seed)),
                                 "df7055f2ea5bad976c976256e330ba21aa272d7d1cf487606e0876023d2608ef")
                case.assertEqual(check(result), [])
                return copy.deepcopy(result), 123, 0, []

        actual, tokens, retries, errors = work.work_profile(Client(), seed, catalogue, taxonomy, 99)
        self.assertEqual((tokens, retries, errors), (123, 0, []))
        self.assertEqual([(t["task_id"], t["share_percent"]) for t in actual["tasks"]],
                         [("1234-02", 28), ("1234-03", 29), ("1234-04", 29), ("1234-01", 14)])
        self.assertEqual(work.work_profile(None, seed, {}, taxonomy, 99),
                         (None, 0, 0, ["no catalogue for occupation"]))


if __name__ == "__main__":
    unittest.main()
