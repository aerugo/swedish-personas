"""Current export and pre-life work contracts retain their storage shapes."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import dataset_schema as data
import work_contracts as work


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class SharedContractTests(unittest.TestCase):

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




if __name__ == "__main__":
    unittest.main()
