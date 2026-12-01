import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_assessment import quoted_at, validate_assessment, reference_pack


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.document = {"base": {"age": 11}, "components": {"items": [{"id": "church_membership"}]},
                         "life_record": {"details": [{"id": "d1", "text": "Julia är medlem i Svenska kyrkan."}]},
                         "texts": {"cultural_background": "Hela familjen är medlem i Svenska kyrkan."}}
        self.audit = {"issues": [{"severity": "major", "category": "measurement_scope",
                                 "path": "/texts/cultural_background", "quote": "Hela familjen är medlem",
                                 "component_ids": ["church_membership"], "life_detail_ids": ["d1"],
                                 "reason": "Individual membership expanded to family", "suggestion": "Keep individual scope"}],
                      "authorized_fiction_examples": ["d1"], "uncertain_major_attributes": []}

    def test_valid_evidence_location_passes(self):
        self.assertEqual(validate_assessment(self.audit, self.document, life_only=True), [])

    def test_fabricated_or_wrongly_located_quote_is_rejected(self):
        audit = copy.deepcopy(self.audit)
        audit["issues"][0]["quote"] = "Familjen går i kyrkan varje söndag."
        self.assertTrue(validate_assessment(audit, self.document, life_only=True))
        self.assertFalse(quoted_at(self.document, "/life_record/details/0/text", "Hela familjen"))
        self.assertTrue(quoted_at(self.document, "/life_record/details/0/text", "Julia är medlem"))

    def test_nonexistent_support_reference_is_rejected(self):
        audit = copy.deepcopy(self.audit)
        audit["issues"][0]["life_detail_ids"] = ["d999"]
        self.assertTrue(validate_assessment(audit, self.document, life_only=True))

    def test_wrong_index_returns_actual_location_but_invented_quote_still_fails(self):
        audit = copy.deepcopy(self.audit)
        audit["issues"][0].update(path="/life_record/details/1/text", quote="Julia är medlem")
        errors = validate_assessment(audit, self.document, life_only=True)
        self.assertTrue(any('this exact quotation occurs at ["/life_record/details/0/text"]' in e for e in errors))
        self.assertEqual(audit["issues"][0]["path"], "/life_record/details/1/text")
        audit["issues"][0].update(path="/life_record/details/0/text", quote="Julia går aldrig i kyrkan")
        errors = validate_assessment(audit, self.document, life_only=True)
        self.assertTrue(any("quotation not found" in e and "Julia är medlem i Svenska kyrkan." in e for e in errors))

    def test_frozen_comparators_include_four_styles_and_full_v3(self):
        pack = reference_pack(Path(__file__).resolve().parents[1], 11)
        self.assertEqual(len(pack["style_examples"]), 4)
        self.assertEqual(len(pack["v3_example"]["texts"]), 11)
        self.assertTrue(pack["v3_example"]["id"].startswith("v3_frozen_"))

    def test_malformed_nested_objects_return_errors_for_retry(self):
        pack = reference_pack(Path(__file__).resolve().parents[1], 11)
        assessment = {"issues": [], "new_major_attributes": [], "scores": {},
                      "style_reference_comparison": None, "v3_substance_comparison": []}
        self.assertTrue(validate_assessment(assessment, self.document, pack))

    def test_blocking_attribute_flag_requires_explanation(self):
        assessment = {"issues": [], "scores": {k: 4 for k in ["richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing"]},
                      "new_major_attributes": [{"path": "/texts/cultural_background", "quote": "familjen", "life_detail_ids_checked": []}]}
        errors = validate_assessment(assessment, self.document)
        self.assertTrue(any("attribute name and a reason" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
