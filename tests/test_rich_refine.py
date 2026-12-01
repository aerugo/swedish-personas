import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_refine as refine
from rich_assessment import DIMENSIONS


class OfflineWriter:
    model = "offline-refinement-writer"

    def __init__(self, result):
        self.result, self.calls, self.messages = result, 0, None

    def chat(self, messages, **kwargs):
        self.calls += 1
        self.messages = messages
        return {"text": json.dumps(self.result, ensure_ascii=False), "model": self.model}


class RefineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name)
        from grounded_population import FIELDS
        self.profile = {"id": "abc123", "recipe": "rich-swedish-development-0.30", "registry_sha256": "test",
                        "base": {"name": "Sam", "age": 40, "grounded_dossier": {"population_reference_year": 2025}},
                        "initial_components": [], "selected_components": [], "editor": {}, "life_audit": {"issues": []},
                        "life_record": {"household": {"members": [{"name": "Mira", "relation": "syster"}]},
                                        "timeline": [{"age": 9, "event": "Lärde sig laga punktering med sin syster."}],
                                        "major_attributes": [], "details": [{"id": "d1", "text": "Sam lagar cyklar tillsammans med systern Mira.",
                                                                                "fields": ["persona"], "origin": "fictional_elaboration"}]},
                        "texts": {f: "Sam lagar cyklar tillsammans med systern Mira och hämtar verktyg från källaren." for f in FIELDS},
                        "skills_and_expertise_list": ["laga cyklar"], "hobbies_and_interests_list": ["cyklar"],
                        "review": {"scores": {k: 4 for k in DIMENSIONS}, "issues": [], "new_major_attributes": [], "summary": "test"},
                        "assessment_status": "model_reviewed"}

    def issue(self):
        self.profile["review"]["issues"] = [{"severity": "minor", "category": "genericity", "path": "/texts/persona",
                                            "quote": "Sam lagar cyklar", "component_ids": [], "life_detail_ids": ["d1"],
                                            "reason": "Granskaren anser detaljerna generiska.", "suggestion": "Gör situationen konkretare."}]

    def result(self):
        targets = refine.feedback_targets(self.profile)
        return {**refine.prose_state(self.profile), "adjudications": [
            {"target_id": t["id"], "decision": "retain", "reason": "Systern och aktiviteten stöds redan av d1.", "life_detail_ids": ["d1"]}
            for t in targets]}

    def test_good_portrait_unchanged_without_any_calls(self):
        writer = OfflineWriter({})
        with patch.object(refine, "review_person") as reviewer:
            result = refine.refine_person(self.profile, self.output, writer, object())
        self.assertIs(result, self.profile)
        self.assertEqual(writer.calls, 0)
        reviewer.assert_not_called()

    def test_feedback_keeps_exact_linked_life_evidence_and_all_target_types(self):
        self.issue()
        self.profile["review"]["scores"]["individuality"] = 3
        self.profile["review"]["new_major_attributes"] = [{"attribute": "syster", "path": "/texts/persona", "quote": "systern Mira",
                                                           "life_detail_ids_checked": ["d1"], "reason": "A deliberately wrong reviewer flag"}]
        targets = refine.feedback_targets(self.profile)
        self.assertEqual([t["id"] for t in targets], ["issue:0", "new_attribute:0", "quality:individuality"])
        self.assertEqual(targets[0]["linked_life_details"], self.profile["life_record"]["details"])
        self.assertEqual(targets[1]["linked_life_details"][0]["text"], "Sam lagar cyklar tillsammans med systern Mira.")

    def test_exact_coverage_reason_and_actual_ids_required(self):
        self.issue()
        targets = refine.feedback_targets(self.profile)
        result = self.result()
        self.assertEqual(refine.validate_refinement(result, targets, self.profile["life_record"]), [])
        for mutate in (lambda r: r.update(adjudications=[]),
                       lambda r: r["adjudications"].append(copy.deepcopy(r["adjudications"][0])),
                       lambda r: r["adjudications"][0].update(target_id="issue:99"),
                       lambda r: r["adjudications"][0].update(reason=""),
                       lambda r: r["adjudications"][0].update(life_detail_ids=["invented"]),
                       lambda r: r.update(life_record={}),
                       lambda r: r["texts"].pop("persona"),
                       lambda r: r.update(hobbies_and_interests_list=[])):
            invalid = copy.deepcopy(result)
            mutate(invalid)
            self.assertTrue(refine.validate_refinement(invalid, targets, self.profile["life_record"]))

    def test_one_repair_and_review_preserve_facts_history_and_original_input(self):
        self.issue()
        original = copy.deepcopy(self.profile)
        result = self.result()
        result["texts"]["persona"] = "Sam håller styret medan systern Mira letar efter en ny slang bland verktygen."
        result["adjudications"][0].update(decision="fix", reason="Utvecklar den befintliga cykelstunden med samma syster.")
        writer = OfflineWriter(result)
        reviewed = copy.deepcopy(self.profile["review"])
        reviewed["issues"] = []
        with patch.object(refine, "review_person", return_value=reviewed) as reviewer:
            updated = refine.refine_person(self.profile, self.output, writer, object())
        self.assertEqual(writer.calls, 1)
        reviewer.assert_called_once()
        self.assertEqual(reviewer.call_args.kwargs["stage"], refine.REVIEW_STAGE)
        self.assertEqual(self.profile, original)
        self.assertEqual(refine.fixed_state(updated), refine.fixed_state(original))
        self.assertEqual(updated["prose_history"][0]["prose"], refine.prose_state(original))
        self.assertEqual(updated["review_history"][0]["review"], original["review"])
        self.assertEqual(updated["prose_refinement"]["adjudications"], result["adjudications"])
        self.assertTrue((self.output / "stages/abc123/prose_repair.json").exists())
        self.assertEqual(json.loads((self.output / "profiles/abc123.json").read_text()), updated)

    def test_reviewer_failure_saves_revised_bio_and_resume_only_reviews(self):
        self.issue()
        result = self.result()
        result["texts"]["persona"] += " De delar också på en låda med gamla skruvar."
        writer = OfflineWriter(result)
        def fail_after_read(profile, *args, **kwargs):
            saved = json.loads((self.output / "profiles/abc123.json").read_text())
            self.assertEqual(saved["texts"], result["texts"])
            self.assertNotIn("review", saved)
            raise RuntimeError("offline reviewer unavailable")
        with patch.object(refine, "review_person", side_effect=fail_after_read):
            with self.assertRaises(RuntimeError):
                refine.refine_person(self.profile, self.output, writer, object())
        saved = json.loads((self.output / "profiles/abc123.json").read_text())
        self.assertEqual(saved["prose_refinement"]["status"], "review_failed")
        self.assertEqual(saved["texts"], result["texts"])
        next_writer = OfflineWriter({})
        with patch.object(refine, "review_person", return_value=self.profile["review"]) as reviewer:
            updated = refine.refine_person(saved, self.output, next_writer, object())
        self.assertEqual(next_writer.calls, 0)
        reviewer.assert_called_once()
        self.assertEqual(updated["prose_refinement"]["status"], "reviewed")

    def test_second_failed_quality_review_does_not_start_another_repair(self):
        self.issue()
        writer = OfflineWriter(self.result())
        with patch.object(refine, "review_person", return_value=self.profile["review"]) as reviewer:
            updated = refine.refine_person(self.profile, self.output, writer, object())
            second = refine.refine_person(updated, self.output, writer, object())
        self.assertIs(second, updated)
        self.assertEqual(writer.calls, 1)
        reviewer.assert_called_once()

    def test_replayed_original_input_reuses_saved_repair_without_inference(self):
        self.issue()
        writer = OfflineWriter(self.result())
        with patch.object(refine, "review_person", return_value=self.profile["review"]):
            first = refine.refine_person(self.profile, self.output, writer, object())
            second = refine.refine_person(self.profile, self.output, writer, object())
        self.assertEqual(writer.calls, 1)
        self.assertEqual(first, second)
        self.assertEqual(len(second["review_history"]), 1)
        self.assertEqual(len(second["prose_history"]), 1)

    def test_altered_refined_life_or_text_cannot_reuse_marker(self):
        self.issue()
        with patch.object(refine, "review_person", return_value=self.profile["review"]):
            updated = refine.refine_person(self.profile, self.output, OfflineWriter(self.result()), object())
        for key in ("life_record", "texts"):
            altered = copy.deepcopy(updated)
            altered[key] = {}
            with self.assertRaisesRegex(ValueError, "fixed life changed"):
                refine.refine_person(altered, self.output, OfflineWriter({}), object())

    def test_invalid_feedback_and_missing_reviewer_do_not_trigger_inference(self):
        self.issue()
        writer = OfflineWriter(self.result())
        with self.assertRaisesRegex(ValueError, "subsequent independent"):
            refine.refine_person(self.profile, self.output, writer, None)
        self.profile["review"]["issues"][0]["life_detail_ids"] = ["invented"]
        with self.assertRaisesRegex(ValueError, "invalid review"):
            refine.refine_person(self.profile, self.output, writer, object())
        self.assertEqual(writer.calls, 0)


if __name__ == "__main__":
    unittest.main()
