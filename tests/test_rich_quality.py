import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_quality as quality
import rich_refine as refine
from grounded_population import FIELDS
from rich_assessment import DIMENSIONS
from rich_pipeline import digest


class Client:
    model = "offline-quality-fixture"

    def __init__(self, mode="valid"):
        self.mode, self.calls = mode, 0

    def chat(self, messages, **options):
        self.calls += 1
        if self.mode == "uncertain":
            raise TimeoutError("offline ambiguous dispatch fixture")
        payload = json.loads(messages[1]["content"])
        result = copy.deepcopy(payload["current_prose"])
        result["texts"]["persona"] = "Sam håller styret medan Mira väljer rätt cykelslang i lådan från källaren."
        result["adjudications"] = [
            {"target_id": item["id"], "decision": "fix", "reason": "Utvecklar samma belagda cykelstund.",
             "life_detail_ids": ["d1"]} for item in payload["feedback_targets"]]
        if self.mode == "invalid_fixed_edit":
            result["life_record"] = {"invented": True}
        return {"text": json.dumps(result, ensure_ascii=False), "model": self.model}


class AutomaticQualityTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name)
        self.profile = {"id": "fixture123", "recipe": "rich-swedish-development-0.30", "registry_sha256": "fixture",
            "base": {"name": "Sam", "age": 40, "grounded_dossier": {"population_reference_year": 2025}},
            "selected_components": [], "initial_components": [], "editor": {},
            "life_audit": {"issues": []}, "work_record": {"occupation": "fixed"},
            "new_future_statistical_field": {"untouched": [1, 2]},
            "narrative_selection": {"anchors": ["d1"]},
            "life_record": {"details": [{"id": "d1", "text": "Sam lagar cyklar med Mira."}],
                            "household": {}, "timeline": [], "major_attributes": []},
            "texts": {f: "Sam lagar cyklar tillsammans med Mira och hämtar verktyg från källaren." for f in FIELDS},
            "skills_and_expertise_list": ["Cykellagning"], "hobbies_and_interests_list": ["Cyklar"],
            "assessment_status": "unreviewed"}
        self.good = {"scores": {key: 4 for key in DIMENSIONS}, "issues": [],
                     "new_major_attributes": [], "summary": "Offline valid assessment"}
        self.bad = copy.deepcopy(self.good)
        self.bad["scores"]["swedish"] = 3
        self.writer, self.reviewer = Client(), Client()

    def run_quality(self, profile=None):
        return quality.automatic_quality(profile or self.profile, self.output, self.writer, self.reviewer)

    def recorded_result(self, needs_refinement=False):
        """Real StageRunner records with explicit offline transport/reference fixtures."""
        outer = self

        class Recorded(Client):
            def __init__(self, role):
                super().__init__(); self.role = role

            def chat(self, messages, **options):
                if self.role == "writer":
                    result = super().chat(messages, **options)
                else:
                    self.calls += 1
                    review = copy.deepcopy(outer.bad if needs_refinement and self.calls == 1 else outer.good)
                    review.update(style_reference_comparison={"reference_ids": ["offline-style"], "reason": "Fixture comparison"},
                                  v3_substance_comparison={"reference_id": "offline-v3", "verdict": "comparable", "reason": "Fixture comparison"})
                    result = {"text": json.dumps(review), "model": self.model}
                request = {"model": self.model, "messages": messages, **options, "stream": False}
                return {**result, "request": request,
                        "request_sha256": hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}

        self.writer, self.reviewer = Recorded("writer"), Recorded("reviewer")
        from rich_request_representation import VERSION
        fixture_hashes = {"src/rich_request_representation.py": "explicit-offline-source-binding-fixture"}
        manifest = {"recipe": self.profile["recipe"], "model": self.writer.model,
                    "review_model": self.reviewer.model, "source_code_hashes": fixture_hashes,
                    "automatic_quality": quality.quality_contract(),
                    "request_policy": {"version": "rich-request-policy-0.2", "json_representation": VERSION}}
        (self.output / "manifest.json").write_text(json.dumps(manifest))
        references = {"style_examples": [{"id": "offline-style", "texts": {"persona": "Offline reference"}}],
                      "v3_example": {"id": "offline-v3", "texts": {"persona": "Offline reference"}}}
        with patch.object(quality.rich_pipeline, "source_code_hashes", return_value=fixture_hashes), \
             patch.object(quality.rich_pipeline, "reference_pack", return_value=references):
            return self.run_quality()

    def test_passing_initial_review_skips_writer_and_terminal_resume_is_call_free(self):
        original = copy.deepcopy(self.profile)
        with patch.object(quality, "review_person", return_value=self.good) as first:
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "accepted")
        self.assertFalse(result["automatic_quality"]["refinement_attempted"])
        self.assertEqual(self.writer.calls, 0)
        self.assertEqual(first.call_count, 1)
        self.assertEqual(original, self.profile)
        self.assertFalse((self.output / "profiles").exists())
        with patch.object(quality, "review_person", side_effect=AssertionError("no second assessment")):
            self.assertEqual(self.run_quality(), result)
            self.assertEqual(self.run_quality(result), result)
        self.assertFalse(result["automatic_quality"]["human_review_claimed"])

    def test_one_refinement_then_rereview_preserves_original_and_all_fixed_fields(self):
        with patch.object(quality, "review_person", return_value=self.bad), \
             patch.object(refine, "review_person", return_value=self.good) as last, \
             patch.object(refine, "StageRunner", wraps=refine.StageRunner) as runner:
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "accepted")
        self.assertEqual(self.writer.calls, 1)
        self.assertEqual(last.call_count, 1)
        self.assertEqual(refine.fixed_state(result), refine.fixed_state(self.profile))
        self.assertEqual(result["prose_history"][0]["prose"], refine.prose_state(self.profile))
        self.assertEqual(result["review_history"][0]["review"], self.bad)
        self.assertEqual(json.loads((self.output / "quality/fixture123/original.json").read_text()), self.profile)
        self.assertFalse((self.output / "profiles").exists())
        self.assertEqual(runner.call_args.kwargs["recipe"], "rich-swedish-development-0.30")
        self.assertTrue((self.output / "stages/fixture123/prose_repair.json").exists())

    def test_persisting_low_score_quarantines_without_second_rewrite_on_resume(self):
        with patch.object(quality, "review_person", return_value=self.bad), \
             patch.object(refine, "review_person", return_value=self.bad):
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "quarantined")
        self.assertEqual(self.writer.calls, 1)
        with patch.object(quality, "review_person", side_effect=AssertionError("no repeat")):
            self.assertEqual(self.run_quality(), result)
        self.assertEqual(self.writer.calls, 1)

    def test_false_provisional_pass_cannot_override_actual_major_issue(self):
        review = copy.deepcopy(self.good)
        review["provisional_pass"] = True
        review["issues"] = [{"severity": "major", "category": "contradiction", "path": "/texts/persona",
            "quote": "Sam", "component_ids": [], "life_detail_ids": ["d1"],
            "reason": "Offline alleged contradiction", "suggestion": "Compare d1"}]
        with patch.object(quality, "review_person", return_value=review), \
             patch.object(refine, "review_person", return_value=review):
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "quarantined")

    def test_remaining_minor_findings_are_visible_in_machine_acceptance(self):
        review = copy.deepcopy(self.good)
        review["issues"] = [{"severity": "minor", "category": "thinness", "path": "/texts/persona",
            "quote": "Sam", "component_ids": [], "life_detail_ids": ["d1"],
            "reason": "Offline minor limitation", "suggestion": "Compare detail"}]
        with patch.object(quality, "review_person", return_value=self.bad), \
             patch.object(refine, "review_person", return_value=review):
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "accepted")
        self.assertEqual(result["review"]["issues"], review["issues"])

    def test_ambiguous_initial_review_quarantines_and_never_redispatches(self):
        with patch.object(quality, "review_person", side_effect=TimeoutError("uncertain fixture")) as call:
            result = self.run_quality()
            repeated = self.run_quality()
        self.assertEqual(call.call_count, 1)
        self.assertEqual(result, repeated)
        self.assertEqual(result["automatic_quality"]["status"], "quarantined")
        self.assertEqual(result["automatic_quality"]["failed_stage"], quality.INITIAL_STAGE)
        self.assertEqual(refine.prose_state(result), refine.prose_state(self.profile))

    def test_ambiguous_repair_retains_dispatch_and_never_repeats(self):
        self.writer = Client("uncertain")
        with patch.object(quality, "review_person", return_value=self.bad):
            result = self.run_quality()
        self.assertEqual(self.writer.calls, 1)
        self.assertTrue((self.output / "stages/fixture123/prose_repair.dispatch1.json").exists())
        self.assertEqual(result["automatic_quality"]["status"], "quarantined")
        self.assertEqual(self.run_quality(), result)
        self.assertEqual(self.writer.calls, 1)

    def test_failed_rereview_keeps_repaired_prose_but_quarantines(self):
        with patch.object(quality, "review_person", return_value=self.bad), \
             patch.object(refine, "review_person", side_effect=TimeoutError("uncertain rereview")):
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "quarantined")
        self.assertEqual(result["automatic_quality"]["failed_stage"], refine.REVIEW_STAGE)
        self.assertNotEqual(result["texts"], self.profile["texts"])
        self.assertEqual(refine.fixed_state(result), refine.fixed_state(self.profile))
        self.assertEqual(self.run_quality(), result)
        self.assertEqual(self.writer.calls, 1)

    def test_model_cannot_edit_fixed_fields_and_validation_attempts_are_bounded(self):
        self.writer = Client("invalid_fixed_edit")
        with patch.object(quality, "review_person", return_value=self.bad):
            result = self.run_quality()
        self.assertEqual(self.writer.calls, 3)
        self.assertEqual(result["automatic_quality"]["status"], "quarantined")
        self.assertEqual(refine.fixed_state(result), refine.fixed_state(self.profile))
        self.assertEqual(self.run_quality(), result)
        self.assertEqual(self.writer.calls, 3)

    def test_changed_input_or_terminal_evidence_fails_closed(self):
        with patch.object(quality, "review_person", return_value=self.good):
            result = self.run_quality()
        for key in ["work_record", "narrative_selection", "new_future_statistical_field"]:
            changed = copy.deepcopy(self.profile); changed[key] = {"changed": True}
            with self.assertRaisesRegex(ValueError, "input changed"):
                self.run_quality(changed)
        terminal = self.output / "quality/fixture123/result.json"
        changed = copy.deepcopy(result); changed["texts"]["persona"] += " Ändrad text."
        terminal.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "fixed state changed"):
            self.run_quality()

    def test_missing_outcome_after_result_publication_is_completed_without_inference(self):
        with patch.object(quality, "review_person", return_value=self.good):
            result = self.run_quality()
        outcome = self.output / "quality/fixture123/outcome.json"; outcome.unlink()
        with patch.object(quality, "review_person", side_effect=AssertionError("no dispatch")):
            self.assertEqual(self.run_quality(), result)
        self.assertEqual(json.loads(outcome.read_text())["final_profile_sha256"], digest(result))

    def test_changed_initial_assessment_rejected_on_terminal_resume(self):
        with patch.object(quality, "review_person", return_value=self.good):
            self.run_quality()
        path = self.output / "quality/fixture123/initial-review.json"
        changed = copy.deepcopy(self.good); changed["summary"] = "Tampered"
        path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "Original automatic-quality assessment changed"):
            self.run_quality()

    def test_collection_verifier_requires_outcome_and_never_completes_it(self):
        result = self.recorded_result()
        self.assertEqual(quality.verify_automatic_quality(result, self.output), result)
        outcome = self.output / "quality/fixture123/outcome.json"; outcome.unlink()
        with self.assertRaisesRegex(ValueError, "Missing or changed"):
            quality.verify_automatic_quality(result, self.output)
        self.assertFalse(outcome.exists())

    def test_collection_authenticates_real_offline_refinement_stage_chain(self):
        result = self.recorded_result(needs_refinement=True)
        self.assertEqual(result["automatic_quality"]["status"], "accepted")
        self.assertEqual((self.writer.calls, self.reviewer.calls), (1, 2))
        self.assertEqual(quality.verify_automatic_quality(result, self.output), result)
        self.assertEqual((self.writer.calls, self.reviewer.calls), (1, 2))

    def test_acceptance_marker_without_actual_review_stage_cannot_be_collected(self):
        with patch.object(quality, "review_person", return_value=self.good):
            result = self.run_quality()
        (self.output / "manifest.json").write_text(json.dumps({"automatic_quality": quality.quality_contract()}))
        with self.assertRaisesRegex(ValueError, "lacks authenticated initial"):
            quality.verify_automatic_quality(result, self.output)

    def test_collection_rejects_changed_provider_stage_and_profile(self):
        with patch.object(quality, "review_person", return_value=self.bad), \
             patch.object(refine, "review_person", return_value=self.good):
            result = self.run_quality()
        path = self.output / "stages/fixture123/prose_repair.attempt1.json"
        path.write_text(path.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "stage evidence changed"):
            quality.verify_automatic_quality(result, self.output)

    def test_drain_propagates_without_terminal_quarantine_or_new_dispatch(self):
        class DrainRequested(RuntimeError):
            pass
        with patch.object(quality.rich_pipeline, "DrainRequested", DrainRequested, create=True), \
             patch.object(quality, "review_person", side_effect=DrainRequested("drain")):
            with self.assertRaises(DrainRequested):
                self.run_quality()
        self.assertFalse((self.output / "quality/fixture123/result.json").exists())
        self.assertFalse((self.output / "quality/fixture123/failure.json").exists())
        self.assertEqual(self.writer.calls, 0)
        with patch.object(quality, "review_person", return_value=self.good):
            self.assertEqual(self.run_quality()["automatic_quality"]["status"], "accepted")

    def test_drain_after_refinement_resumes_only_the_pending_review(self):
        class DrainRequested(RuntimeError):
            pass
        with patch.object(quality.rich_pipeline, "DrainRequested", DrainRequested, create=True), \
             patch.object(quality, "review_person", return_value=self.bad), \
             patch.object(refine, "review_person", side_effect=DrainRequested("drain before rereview")):
            with self.assertRaises(DrainRequested):
                self.run_quality()
        self.assertEqual(self.writer.calls, 1)
        self.assertFalse((self.output / "quality/fixture123/result.json").exists())
        with patch.object(quality, "review_person", side_effect=AssertionError("initial review already saved")), \
             patch.object(refine, "review_person", return_value=self.good) as final:
            result = self.run_quality()
        self.assertEqual(result["automatic_quality"]["status"], "accepted")
        self.assertEqual((self.writer.calls, final.call_count), (1, 1))

    def test_forged_fixed_state_marker_cannot_replace_the_original_work_record(self):
        with patch.object(quality, "review_person", return_value=self.good):
            result = self.run_quality()
        result["work_record"] = {"invented": True}
        result["automatic_quality"]["fixed_state_sha256"] = digest(refine.fixed_state(result))
        (self.output / "quality/fixture123/result.json").write_text(json.dumps(result))
        with self.assertRaisesRegex(ValueError, "fixed state changed"):
            self.run_quality()

    def test_kimi_prose_refinement_has_full_prose_completion_allowance(self):
        from rich_model_policy import KIMI_K31, stage_tokens
        self.assertEqual(stage_tokens(KIMI_K31, "prose_repair", 5000), 16384)
        self.assertEqual(stage_tokens(KIMI_K31, "independent_review", 6000), 8192)
        self.assertEqual(stage_tokens("offline-quality-fixture", "prose_repair", 5000), 5000)


if __name__ == "__main__":
    unittest.main()
