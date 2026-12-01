"""Offline stage proofs for the single-classifier revision gate."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_believability as rb
import rich_pipeline as rp


def fixtures():
    assignment = {"id": "activity", "value": "yes", "origin": "empirical_assignment",
                  "unit": "person", "reference_period": "past 12 months",
                  "source_ids": ["test_source"],
                  "distribution": {"probabilities": {"yes": .6, "no": .4}}}
    row = {"id": "routing-test", "registry_sha256": "test-registry",
           "base": {"age": 35, "grounded_dossier": {"population_reference_year": 2025, "assignments": []}},
           "components": {"assignments": [assignment]}}
    life = {"preferred_name": "Testperson", "pronouns": "hon", "current_activity": "arbete",
            "household": {"members": []}, "timeline": [], "major_attributes": [],
            "family_accounting": {"version": "rich-family-0.1", "own_children_complete": True,
                                  "resident_children_complete": True},
            "details": [{"id": f"d{i}", "text": "En konkret detalj om vardagen hemma.",
                         "fields": [rp.FIELDS[i % len(rp.FIELDS)]],
                         "origin": "fictional_elaboration", "anchor_ids": []} for i in range(18)]}
    prose = {"texts": {field: "Hon läser vid köksbordet medan kaffet svalnar och tar sedan bussen till jobbet."
                        for field in rp.FIELDS},
             "skills_and_expertise_list": ["odla"], "hobbies_and_interests_list": ["läsning"]}
    return row, life, prose


class RoutingClient:
    model = "offline-test-only"

    def __init__(self, score, empty_edit=False, audit_issues=False):
        self.score, self.empty_edit, self.audit_issues = score, empty_edit, audit_issues
        self.calls = []
        _, self.life, self.prose = fixtures()

    def chat(self, messages, **options):
        system = messages[0]["content"]
        stages = {rb.SYSTEM: "believability", rp.editor_system(report_fixed_conflicts=True): "editor", rp.life_system(explicit_timeline=True, reliable_references=True): "life",
                  rp.LIFE_AUDIT_SYSTEM: "life_audit", rp.WRITER_SYSTEM: "prose"}
        if system not in stages:
            raise AssertionError("Unexpected additional inference stage")
        stage = stages[system]
        self.calls.append({"stage": stage, "messages": copy.deepcopy(messages), "options": options})
        if stage == "believability":
            value = {"score": self.score}
        elif stage == "editor":
            value = {"classification": "very_unlikely", "reason": "Test-only contextual edit",
                     "edits": [] if self.empty_edit else [{"id": "activity", "value": "no",
                         "reason": "Test-only adjustment", "basis": "model_judgment"}],
                     "retained_unusual": []}
        elif stage == "life":
            value = self.life
        elif stage == "life_audit":
            issues = [{"severity": "major", "category": "thinness",
                       "path": "/life_record/details/0/text", "quote": self.life["details"][0]["text"],
                       "component_ids": [], "life_detail_ids": ["d0"],
                       "reason": "Test-only critical review", "suggestion": "Test-only rewrite suggestion"}]
            value = {"issues": issues if self.audit_issues else [], "authorized_fiction_examples": [],
                     "uncertain_major_attributes": [], "summary": "Offline diagnostic"}
        else:
            from rich_writer_interface import FIELD_MAP
            value = {"texter": {label: self.prose["texts"][field] for label, field in FIELD_MAP.items()},
                     "kunskaper": self.prose["skills_and_expertise_list"],
                     "intressen": self.prose["hobbies_and_interests_list"]}
        return {"text": json.dumps(value, ensure_ascii=False)}


class ClassifierRoutingTests(unittest.TestCase):
    def test_all_five_scores_only_one_invokes_editor_and_keeps_export_receipts(self):
        for score in range(1, 6):
            with self.subTest(score=score), tempfile.TemporaryDirectory() as tmp:
                row, _, _ = fixtures()
                original = copy.deepcopy(row)
                client = RoutingClient(score)
                profile = rp.run_person(row, tmp, client)
                expected = ["believability"] + (["editor"] if score == 1 else []) + ["life", "prose"]
                self.assertEqual([call["stage"] for call in client.calls], expected)
                self.assertEqual(row, original)
                self.assertEqual(profile["editor_invoked"], score == 1)
                self.assertEqual(profile["believability"]["score"], score)
                self.assertEqual(profile["believability"]["assessment_type"], "model")
                self.assertEqual(profile["believability"]["input_scope"], "base_and_sampled_components_before_editor")
                self.assertFalse(profile["population_certified"])
                self.assertEqual(profile["assessment_status"], "unreviewed")
                self.assertNotIn("provisional_pass", profile)
                self.assertEqual(client.calls[0]["options"], {"temperature": 0, "max_tokens": 32})
                classifier_input = json.loads(client.calls[0]["messages"][1]["content"])
                self.assertEqual(set(classifier_input), {"base", "components"})
                self.assertEqual(classifier_input["components"]["items"][0]["value"], "yes")
                candidate = json.loads((Path(tmp) / "stages/routing-test/candidates.json").read_text())
                self.assertEqual(candidate["original"], profile["initial_components"])
                self.assertEqual(candidate["edited"], profile["selected_components"])
                self.assertEqual(candidate["proposal"], profile["editor"])
                self.assertEqual(candidate["believability"], profile["believability"])
                self.assertEqual(candidate["editor_invoked"], score == 1)
                self.assertEqual(candidate["selected"], "edited" if score == 1 else "original")
                chosen = profile["selected_components"][0]
                self.assertEqual(chosen["distribution"], original["components"]["assignments"][0]["distribution"])
                self.assertEqual(chosen["value"], "no" if score == 1 else "yes")
                if score == 1:
                    self.assertEqual(chosen["source_assigned_value"], "yes")
                else:
                    self.assertEqual(profile["selected_components"], profile["initial_components"])
                    self.assertEqual(profile["editor"]["edits"], [])
                    self.assertIn("not invoked", profile["editor"]["reason"])

    def test_editor_off_skips_classifier_and_editor(self):
        row, _, _ = fixtures()
        client = RoutingClient(1)
        with tempfile.TemporaryDirectory() as tmp:
            profile = rp.run_person(row, tmp, client, editor=False)
            self.assertFalse((Path(tmp) / "stages/routing-test/believability.json").exists())
        self.assertEqual([call["stage"] for call in client.calls], ["life", "prose"])
        self.assertIsNone(profile["believability"])
        self.assertFalse(profile["editor_invoked"])
        self.assertEqual(profile["selected_components"], profile["initial_components"])

    def test_critical_optional_audit_never_opens_repair_or_reclassification(self):
        for score in (1, 3):
            with self.subTest(score=score), tempfile.TemporaryDirectory() as tmp:
                row, life, _ = fixtures()
                client = RoutingClient(score, audit_issues=True)
                profile = rp.run_person(row, tmp, client, review_client=client)
                expected = ["believability"] + (["editor"] if score == 1 else []) + ["life", "life_audit", "prose"]
                self.assertEqual([call["stage"] for call in client.calls], expected)
                self.assertEqual(profile["life_record"], life)
                self.assertEqual(profile["life_audit"]["issues"][0]["severity"], "major")
                self.assertFalse(list((Path(tmp) / "stages/routing-test").glob("life_repair*")))

    def test_score_one_allows_valid_empty_editor_proposal(self):
        row, _, _ = fixtures()
        client = RoutingClient(1, empty_edit=True)
        with tempfile.TemporaryDirectory() as tmp:
            profile = rp.run_person(row, tmp, client)
        self.assertTrue(profile["editor_invoked"])
        self.assertEqual(profile["selected_components"], profile["initial_components"])
        self.assertEqual([call["stage"] for call in client.calls], ["believability", "editor", "life", "prose"])

    def test_invalid_classifier_fails_after_one_call_without_revision_authority(self):
        for score in (True, "1", 0, 6, None):
            with self.subTest(score=score), tempfile.TemporaryDirectory() as tmp:
                row, _, _ = fixtures()
                client = RoutingClient(score)
                with self.assertRaisesRegex(ValueError, "believability failed"):
                    rp.run_person(row, tmp, client)
                self.assertEqual([call["stage"] for call in client.calls], ["believability"])
                folder = Path(tmp) / "stages/routing-test"
                self.assertTrue((folder / "believability.attempt1.json").exists())
                self.assertFalse((folder / "candidates.json").exists())
                self.assertFalse((folder / "believability.json").exists())

    def test_resume_reuses_every_stage_without_more_calls(self):
        row, _, _ = fixtures()
        client = RoutingClient(1)
        with tempfile.TemporaryDirectory() as tmp:
            first = rp.run_person(row, tmp, client)
            second = rp.run_person(row, tmp, client)
        self.assertEqual(first, second)
        self.assertEqual(len(client.calls), 4)

    def test_connected_interface_keeps_all_facts_without_a_field_agenda(self):
        row, _, _ = fixtures()
        client = RoutingClient(3)
        client.life['details'] = [{'id': 'scene', 'text': 'Hon och hennes syster lagar cykeln tillsammans vid köksbordet.',
                                  'origin': 'fictional_elaboration', 'anchor_ids': [], 'significance': 'central'}]
        with tempfile.TemporaryDirectory() as tmp:
            profile = rp.run_person(row, tmp, client)
        life_call = next(c for c in client.calls if c['stage'] == 'life')
        prose_call = next(c for c in client.calls if c['stage'] == 'prose')
        life_input = json.loads(life_call['messages'][1]['content'])
        prose_input = json.loads(prose_call['messages'][1]['content'])
        self.assertNotIn('field_names', life_input)
        self.assertNotIn('style_examples', prose_input)
        self.assertEqual(prose_input['life_record'], client.life)
        self.assertEqual(profile['life_record'], client.life)
        self.assertEqual(profile['life_schema_version'], rp.LIFE_SCHEMA_VERSION)
        self.assertEqual(profile['life_field_diagnostics']['untagged_passages'], 1)
        for payload in (life_input, prose_input):
            self.assertEqual(len(payload['components']['items']), 1)
            item = payload['components']['items'][0]
            for key in ('id', 'value', 'origin', 'unit', 'reference_period'):
                self.assertEqual(item[key], row['components']['assignments'][0][key])
        self.assertEqual(profile['texts'], client.prose['texts'])
        self.assertEqual([c['stage'] for c in client.calls], ['believability', 'life', 'prose'])

    def test_changing_narrative_seed_cannot_overwrite_receipts(self):
        row, _, _ = fixtures()
        client = RoutingClient(3)
        with tempfile.TemporaryDirectory() as tmp:
            first = rp.run_person(row, tmp, client, editor=False, narrative_seed=1)
            path = Path(tmp) / 'stages/routing-test/narrative_anchors.json'
            frozen = path.read_bytes()
            with self.assertRaisesRegex(ValueError, 'Narrative inputs changed'):
                rp.run_person(row, tmp, client, editor=False, narrative_seed=2)
            self.assertEqual(path.read_bytes(), frozen)
        self.assertEqual(first['narrative_selection']['anchors']['variant_seed'], 1)
        self.assertEqual([c['stage'] for c in client.calls], ['life', 'prose'])

    def test_retry_limit_is_validated_and_part_of_cache_signature(self):
        client = RoutingClient(3)
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            for invalid in (0, -1, True, 1.5):
                with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "positive integer"):
                    runner.run("x", "check", rb.SYSTEM, {}, rb.validate_score, max_attempts=invalid)
            runner.run("x", "check", rb.SYSTEM, {}, rb.validate_score, max_attempts=1)
            with self.assertRaisesRegex(ValueError, "Stage inputs changed"):
                runner.run("x", "check", rb.SYSTEM, {}, rb.validate_score, max_attempts=3)
        self.assertEqual(len(client.calls), 1)

    def test_classifier_source_is_in_frozen_hash_set(self):
        relative = "src/rich_believability.py"
        self.assertEqual(rp.source_code_hashes()[relative], hashlib.sha256((rp.ROOT / relative).read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
