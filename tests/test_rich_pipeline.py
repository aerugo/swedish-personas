"""Meaningful provenance, chronology, dependency and resumability regressions."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_pipeline as rp
from rich_households import JsonStatTable


class FakeClient:
    model = "test-only"

    def __init__(self, text):
        self.text, self.calls = text, 0

    def chat(self, messages, **kwargs):
        self.calls += 1
        return {"text": self.text, "request": {"model": self.model,
                "messages": copy.deepcopy(messages), **kwargs, "stream": False}, "model": self.model}


class RichPipelineTests(unittest.TestCase):
    def test_duplicate_json_fields_cannot_silently_replace_prose(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON key: Porträtt'):
            rp.parse_json('{"texter":{"Porträtt":"original", "Porträtt":"replacement"}}')

    def test_active_edit_preserves_source_draw_and_marks_judgment(self):
        initial = [{"id": "faith", "value": "yes", "origin": "empirical_assignment",
                    "distribution": {"probabilities": {"yes": .3, "no": .7}}, "source_ids": ["s"]}]
        proposal = {"classification": "very_unlikely", "reason": "context", "edits": [
            {"id": "faith", "value": "no", "reason": "contextual adjustment", "basis": "model_judgment"}]}
        selected = rp.edited_assignments(initial, proposal)
        self.assertEqual(initial[0]["value"], "yes")
        self.assertEqual(selected[0]["value"], "no")
        self.assertEqual(selected[0]["source_assigned_value"], "yes")
        self.assertEqual(selected[0]["origin"], "model_plausibility_edit")
        proposal["edits"][0]["value"] = "unsupported_category"
        with self.assertRaises(ValueError):
            rp.edited_assignments(initial, proposal)

    def test_retaining_unusual_life_is_valid(self):
        result = rp.edited_assignments([], {"classification": "unusual_credible", "reason": "coherent", "edits": []})
        self.assertEqual(result, [])

    def test_edit_cannot_break_nested_component(self):
        parent = {"id": "volunteer", "value": "yes", "distribution": {"probabilities": {"yes": .5, "no": .5}}}
        child = {"id": "sport_volunteer", "value": "yes", "distribution": {"probabilities": {"yes": .2, "no": .8},
                        "parent_conditioning": {"id": "volunteer", "value": "yes"}}}
        with self.assertRaisesRegex(ValueError, "requires"):
            rp.edited_assignments([parent, child], {"classification": "very_unlikely", "reason": "context", "edits": [
                {"id": "volunteer", "value": "no", "basis": "model_judgment", "reason": "context"}]})

    def test_household_counts_include_focal_child(self):
        a = [{"id": "household_person_position", "value": {"position": "BBarn", "household_type": "SBMB25"}},
             {"id": "household_resident_child_count_group", "value": "UB"}]
        self.assertTrue(rp.component_constraints(a))

    def test_jsonstat_dimension_order_and_missingness(self):
        table = JsonStatTable({"id": ["age", "sex"], "size": [2, 2],
                              "dimension": {"age": {"category": {"index": {"20": 0, "40": 1}}},
                                            "sex": {"category": {"index": {"m": 0, "f": 1}}}},
                              "value": [10, 11, None, 41]})
        self.assertEqual(table.get(age="40", sex="f"), 41)
        self.assertIsNone(table.get(age="40", sex="m"))
        with self.assertRaises(ValueError):
            table.get(age="20")

    def test_partial_resume_reuses_receipt_and_rejects_changed_inputs(self):
        client = FakeClient('{"ok":true}')
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            first = runner.run("a", "stage", "system", {"input": 1}, lambda x: [])
            final = Path(tmp) / "stages/a/stage.json"
            final.unlink()  # interrupted after receipt but before validated stage commit
            self.assertEqual(runner.run("a", "stage", "system", {"input": 1}, lambda x: []), first)
            self.assertEqual(client.calls, 1)
            with self.assertRaises(ValueError):
                runner.run("a", "stage", "system", {"input": 2}, lambda x: [])

    def test_terminal_completion_is_archived_and_never_format_retried_even_on_resume(self):
        class TerminalClient:
            model = "test-only"

            def __init__(self, content, reason):
                self.content, self.reason, self.calls = content, reason, 0

            def chat(self, messages, **kwargs):
                self.calls += 1
                return {"text": self.content, "response": {"choices": [{"finish_reason": self.reason,
                        "message": {"content": self.content, "reasoning_content": "diagnostic only"}}]},
                        "usage": {"completion_tokens": 7000}}

        for content, reason in ((None, "length"), ('{"ok":true}', "length"),
                                (None, "stop"), ("  ", "stop"), ([], "stop")):
            with self.subTest(content=content, reason=reason), tempfile.TemporaryDirectory() as tmp:
                client = TerminalClient(content, reason)
                runner = rp.StageRunner(tmp, client)
                for _ in range(2):
                    with self.assertRaisesRegex(ValueError, "No JSON-format retry"):
                        runner.run("a", "stage", "sys", {}, lambda x: [], max_attempts=3)
                folder = Path(tmp) / "stages/a"
                self.assertEqual(client.calls, 1)
                self.assertEqual(len(list(folder.glob("stage.attempt*.json"))), 1)
                self.assertFalse((folder / "stage.json").exists())
                receipt = json.loads((folder / "stage.attempt1.json").read_text())["receipt"]
                self.assertEqual(receipt["text"], content)
                self.assertEqual(receipt["usage"]["completion_tokens"], 7000)

    def test_explicit_request_config_binds_resume_and_prior_receipt_reuse(self):
        class ConfigClient:
            model = "test-only"
            url = "https://example.invalid/v1"

            def __init__(self, effort=None):
                self.reasoning_effort, self.calls = effort, 0

            def chat(self, messages, **kwargs):
                self.calls += 1
                config = {"reasoning_effort": self.reasoning_effort} if self.reasoning_effort is not None else {}
                return {"text": '{"ok":true}', "endpoint": self.url,
                        "request": {"model": self.model, "messages": copy.deepcopy(messages), **kwargs, **config}}

        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            client = ConfigClient()
            runner = rp.StageRunner(parent, client)
            runner.run("a", "stage", "system", {}, lambda x: [])
            first = json.loads((parent / "stages/a/stage.attempt1.json").read_text())
            legacy = {"recipe": rp.RECIPE, "model": client.model, "system": "system", "payload": {},
                      "temperature": .7, "max_tokens": 6000, "max_attempts": 3,
                      "request_representation": rp.REQUEST_REPRESENTATION_VERSION,
                      "code_sha256": rp.digest(rp.source_code_hashes())}
            self.assertEqual(first["input_sha256"], rp.digest(legacy))
            messages = first["receipt"]["request"]["messages"]
            probe = rp.StageRunner(Path(tmp) / "child", client, reuse_run=parent)
            self.assertIsNotNone(probe.matching_prior_receipt("a", "stage", messages, .7, 6000))
            client.reasoning_effort = "none"
            with self.assertRaisesRegex(ValueError, "Stage inputs changed"):
                runner.run("a", "stage", "system", {}, lambda x: [])
            self.assertEqual(client.calls, 1)
            self.assertIsNone(probe.matching_prior_receipt("a", "stage", messages, .7, 6000))
            probe.run("a", "stage", "system", {}, lambda x: [])
            self.assertEqual(client.calls, 2)
            configured = json.loads((Path(tmp) / "child/stages/a/stage.attempt1.json").read_text())
            self.assertNotIn("reused_from", configured)
            self.assertEqual(configured["receipt"]["request"]["reasoning_effort"], "none")
            client.reasoning_effort = "high"
            with self.assertRaisesRegex(ValueError, "Stage inputs changed"):
                probe.run("a", "stage", "system", {}, lambda x: [])
            client.reasoning_effort = None
            reverse = rp.StageRunner(Path(tmp) / "reverse", client, reuse_run=Path(tmp) / "child")
            self.assertIsNone(reverse.matching_prior_receipt("a", "stage", messages, .7, 6000))

    def test_prose_requires_all_fields_and_concrete_lists(self):
        text = "Detta är en tillräckligt lång mening för att passera strukturen."
        record = {"texts": {f: text for f in rp.FIELDS}, "skills_and_expertise_list": ["odla"],
                  "hobbies_and_interests_list": ["kolonilott"]}
        self.assertFalse(rp.validate_prose(record))
        del record["texts"]["culinary_persona"]
        self.assertTrue(rp.validate_prose(record))

    def test_resume_rejects_valid_but_unreceipted_replacement(self):
        client = FakeClient('{"ok":true}')
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            original = runner.run("a", "stage", "system", {}, lambda x: [])
            self.assertEqual(runner.run("a", "stage", "system", {}, lambda x: []), original)
            final = Path(tmp) / "stages/a/stage.json"
            saved = json.loads(final.read_text())
            saved['result'] = {'ok': False}
            final.write_text(json.dumps(saved))
            with self.assertRaisesRegex(ValueError, 'disagrees with its raw'):
                runner.run("a", "stage", "system", {}, lambda x: [])
            self.assertEqual(client.calls, 1)

    def test_resume_missing_receipt_does_not_replace_original_inference(self):
        client = FakeClient('{"ok":true}')
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            runner.run("a", "stage", "system", {}, lambda x: [])
            (Path(tmp) / "stages/a/stage.attempt1.json").unlink()
            with self.assertRaisesRegex(ValueError, 'missing its raw'):
                runner.run("a", "stage", "system", {}, lambda x: [])
            self.assertEqual(client.calls, 1)

    def test_major_issue_cannot_be_hidden_behind_high_scores(self):
        references = rp.reference_pack(rp.ROOT, 40)
        review = {"scores": {k: 5 for k in ("richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing")},
                  "issues": [{"severity": "major", "category": "contradiction", "path": "/texts/persona",
                              "quote": "Barnet är fyra och sex år.", "component_ids": [], "life_detail_ids": [],
                              "reason": "conflicting child ages", "suggestion": "Keep one age"}],
                  "new_major_attributes": [],
                  "style_reference_comparison": {"reference_ids": [references["style_examples"][0]["id"]], "reason": "specific"},
                  "v3_substance_comparison": {"reference_id": references["v3_example"]["id"], "verdict": "mixed", "reason": "specific"}}
        client = FakeClient(json.dumps(review))
        profile = {"id": "a", "base": {"grounded_dossier": {"population_reference_year": 2025, "assignments": []}},
                   "selected_components": [], "life_record": {}, "texts": {"persona": "Barnet är fyra och sex år."}}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(rp.review_person(profile, tmp, client)["provisional_pass"])

    def test_retries_keep_only_latest_invalid_output(self):
        class SequenceClient:
            model = "test-only"

            def __init__(self):
                self.requests = []

            def chat(self, messages, **kwargs):
                self.requests.append(copy.deepcopy(messages))
                return {"text": json.dumps({"attempt": len(self.requests)})}
        client = SequenceClient()
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.StageRunner(tmp, client).run("a", "stage", "sys", {"initial": 1},
                                                   lambda x: [] if x["attempt"] == 3 else ["retry"])
        self.assertEqual(result["attempt"], 3)
        self.assertEqual([len(x) for x in client.requests], [2, 4, 4])
        self.assertEqual(json.loads(client.requests[2][2]["content"])["attempt"], 2)

    def test_prior_development_replay_requires_identical_request_and_revalidates(self):
        class RecordedClient:
            model = "test-only"
            url = "https://example.invalid/v1"

            def __init__(self):
                self.calls = 0

            def chat(self, messages, **kwargs):
                self.calls += 1
                return {"text": json.dumps({"accepted": self.calls > 1}),
                        "endpoint": self.url,
                        "request": {"model": self.model, "messages": copy.deepcopy(messages), **kwargs}}

        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            client = RecordedClient()
            rp.StageRunner(parent, client).run("a", "stage", "system", {"input": 1}, lambda x: [])
            child = Path(tmp) / "child"
            # The old receipt is reusable, but its old acceptance is not: current
            # validation rejects it, and the changed repair request is inferred.
            actual = rp.StageRunner(child, client, reuse_run=parent).run(
                "a", "stage", "system", {"input": 1},
                lambda x: [] if x["accepted"] else ["accepted must be true"])
            self.assertTrue(actual["accepted"])
            self.assertEqual(client.calls, 2)
            first = json.loads((child / "stages/a/stage.attempt1.json").read_text())
            second = json.loads((child / "stages/a/stage.attempt2.json").read_text())
            self.assertEqual(first["reused_from"]["path"], str((parent / "stages/a/stage.attempt1.json").resolve()))
            self.assertEqual(len(first["reused_from"]["sha256"]), 64)
            self.assertNotIn("reused_from", second)
            runner = rp.StageRunner(Path(tmp) / "probe", client, reuse_run=parent)
            messages = first["receipt"]["request"]["messages"]
            self.assertIsNotNone(runner.matching_prior_receipt("a", "stage", messages, .7, 6000))
            self.assertIsNone(runner.matching_prior_receipt("a", "stage", messages, .8, 6000))
            self.assertIsNone(runner.matching_prior_receipt("a", "stage", messages, .7, 7000))
            self.assertIsNone(runner.matching_prior_receipt("a", "stage", messages + [{"role": "user", "content": "changed"}], .7, 6000))
            client.model = "different-model"
            self.assertIsNone(runner.matching_prior_receipt("a", "stage", messages, .7, 6000))
            client.model, client.url = "test-only", "https://elsewhere.invalid/v1"
            self.assertIsNone(runner.matching_prior_receipt("a", "stage", messages, .7, 6000))

    def test_compaction_preserves_every_caveat_and_association(self):
        assignments = [{"id": "a", "notes": ["shared definition", "specific A"]},
                       {"id": "b", "notes": ["shared definition", "specific B"]}]
        compact = rp.compact_components(assignments)
        self.assertEqual(len(compact["shared_notes"]), 3)
        for original, item in zip(assignments, compact["items"]):
            self.assertEqual(original["notes"], [compact["shared_notes"][x] for x in item["note_ids"]])

    def test_connected_fiction_can_reference_existing_detail_without_becoming_empirical(self):
        row = {"base": {"age": 11, "grounded_dossier": {"population_reference_year": 2025, "assignments": []}}}
        life = {"preferred_name": "Julia", "pronouns": "hon", "current_activity": "skola",
                "household": {"members": []}, "timeline": [], "major_attributes": [],
                "details": [{"id": f"d{i}", "text": "En konkret detalj om vardagen.",
                             "fields": [rp.FIELDS[i % len(rp.FIELDS)]], "origin": "fictional_elaboration",
                             "anchor_ids": ["d0"] if i == 1 else []} for i in range(18)]}
        self.assertEqual(rp.validate_life(life, row, []), [])
        self.assertEqual(life["details"][1]["origin"], "fictional_elaboration")
        life["details"][1]["anchor_ids"] = ["d999"]
        self.assertTrue(any("d1 has unknown anchors ['d999']" in x for x in rp.validate_life(life, row, [])))

    def test_zero_age_is_observed_infancy_and_retries_explain_fixed_age(self):
        base = {"age": 0, "grounded_dossier": {"population_reference_year": 2025, "assignments": []}}
        context = rp.base_context(base)
        self.assertEqual(context["age"], 0)
        self.assertIn("spädbarn", context["age_interpretation"])
        unknown = dict(base, age=None)
        self.assertNotIn("age_interpretation", rp.base_context(unknown))
        life = {"preferred_name": "Inger", "pronouns": "hon", "current_activity": "omsorg hemma",
                "household": {"members": []}, "timeline": [{"age": 0, "event": "Föddes"}],
                "major_attributes": [],
                "details": [{"id": f"d{i}", "text": "En konkret detalj om vardagen.",
                             "fields": [rp.FIELDS[i % len(rp.FIELDS)]], "origin": "fictional_elaboration",
                             "anchor_ids": []} for i in range(18)]}
        self.assertEqual(rp.validate_life(life, {"base": base}, []), [])
        life["timeline"] = [{"age": 16, "event": "Började gymnasiet"}]
        errors = rp.validate_life(life, {"base": base}, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("base:age is fixed at 0", errors[0])
        self.assertIn("rebuild all dependent life details", errors[0])
        life["timeline"] = []
        life["major_attributes"] = [{"attribute": "ålder", "value": "21",
                                     "origin": "model_prior_assignment", "component_ids": [],
                                     "reason": "Household child category misinterpreted"}]
        self.assertTrue(any("age override" in x for x in rp.validate_life(life, {"base": base}, [])))
        for value in [0, 0.0, "0", "0 år"]:
            life["major_attributes"][0]["value"] = value
            self.assertEqual(rp.validate_life(life, {"base": base}, []), [])
        life["major_attributes"][0]["value"] = False
        self.assertTrue(any("age override" in x for x in rp.validate_life(life, {"base": base}, [])))


if __name__ == "__main__":
    unittest.main()
