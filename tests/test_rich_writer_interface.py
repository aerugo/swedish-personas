"""Offline contract checks for Swedish responses and unchanged v3 export values."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from grounded_population import FIELDS
import rich_writer_interface as wi


def response():
    return {"texter": {label: f"{index} Här finns åtta konkreta svenska ord och en avslutande mening. "
                       for index, label in enumerate(wi.FIELD_NAMES)},
            "kunskaper": ["laga cyklar", " läsa noter "], "intressen": ["jazz", "schack"]}


class SwedishWriterInterfaceTest(unittest.TestCase):
    def test_all_eleven_fields_and_lists_map_losslessly(self):
        raw = response()
        before = copy.deepcopy(raw)
        result = wi.normalize_prose(raw)
        self.assertEqual(tuple(wi.FIELD_MAP.values()), FIELDS)
        self.assertEqual(tuple(result["texts"]), FIELDS)
        self.assertEqual(wi.validate_writer_output(raw), [])
        for label, field in wi.FIELD_MAP.items():
            self.assertEqual(result["texts"][field], raw["texter"][label])
        self.assertEqual(result["skills_and_expertise_list"], raw["kunskaper"])
        self.assertEqual(result["hobbies_and_interests_list"], raw["intressen"])
        self.assertEqual(raw, before)
        result["texts"]["persona"] = "new"
        result["skills_and_expertise_list"].append("new")
        self.assertEqual(raw, before)

    def test_invalid_top_shapes_are_errors_not_runtime_failures(self):
        for raw in (None, [], "response", 1, True, {}, {"texter": []}):
            with self.subTest(raw=raw):
                self.assertTrue(wi.validate_writer_output(raw))
                with self.assertRaises(ValueError):
                    wi.normalize_prose(raw)

    def test_contract_rejects_unknown_missing_or_legacy_top_keys(self):
        for change in ("missing", "extra", "legacy"):
            raw = response()
            if change == "missing":
                del raw["kunskaper"]
            elif change == "extra":
                raw["comment"] = "unexpected"
            else:
                raw = wi.normalize_prose(raw)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "top-level"):
                wi.normalize_prose(raw)

    def test_exact_swedish_labels_required(self):
        for change in ("missing", "extra", "english_alias", "wrong_case"):
            raw = response()
            if change == "missing":
                del raw["texter"]["Porträtt"]
            elif change == "extra":
                raw["texter"]["Extra"] = raw["texter"]["Porträtt"]
            else:
                value = raw["texter"].pop("Porträtt")
                raw["texter"]["persona" if change == "english_alias" else "porträtt"] = value
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "eleven Swedish"):
                wi.normalize_prose(raw)

    def test_all_fields_enforce_eight_words_without_rewriting(self):
        for label in wi.FIELD_NAMES:
            for value in (None, [], 42, "", "ett två tre fyra fem sex sju"):
                raw = response()
                raw["texter"][label] = value
                with self.subTest(label=label, value=value), self.assertRaisesRegex(ValueError, "skeletal field"):
                    wi.normalize_prose(raw)
            raw["texter"][label] = "ett två tre fyra fem sex sju åtta"
            self.assertEqual(wi.validate_writer_output(raw), [])

    def test_concrete_lists_reject_empty_or_nonstrings(self):
        for key in wi.LIST_MAP:
            for value in (None, "jazz", [], [""], [" "], [False], [1], ["valid", None]):
                raw = response()
                raw[key] = value
                with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "concrete list"):
                    wi.normalize_prose(raw)

    def test_validation_collects_multiple_errors(self):
        raw = response()
        raw["texter"]["Porträtt"] = "too short"
        raw["texter"]["Hälsa och omsorg"] = None
        raw["kunskaper"] = []
        self.assertEqual(len(wi.validate_writer_output(raw)), 3)


if __name__ == "__main__":
    unittest.main()
