"""Meaningful failure cases for the reporting and comparison contract."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import evaluate_grounded as ev


def sample(rid="fresh-person-1"):
    states = {field: "undisclosed" for field in ev.FIELDS}
    states["persona"] = "known"
    dossier = {"identity": {"name": "Alva Alm", "age": 40, "kommun": "Umeå", "pronouns": None},
               "facts": [{"id": "f01", "text": "Alva bor i Umeå.", "fields": ["persona"], "source_ids": ["scb"]},
                         {"id": "f02", "text": "Alva är 40 år.", "fields": ["persona"], "source_ids": ["scb"]}],
               "field_states": states, "sources": {"scb": {"title": "Population count", "URL": "https://www.scb.se/"}}}
    row = {field: "" for field in ev.FIELDS}
    row.update(uuid=rid, persona="Alva bor i Umeå. Alva är 40 år.", grounded={"input_dossier": dossier, "status": "model_review_passed"})
    return row


def judgment():
    return {"style_verdict": "meets_target", "fidelity_verdict": "no_issue_found",
            "richness_comparison": "less_detail_in_source", "richness_explanation": "Only age and place are supplied.",
            "field_reviews": [{"field": "persona", "style": "meets_target", "evidence": [
                {"quote": "Alva bor i Umeå.", "explanation": "Direct factual Swedish."},
                {"quote": "Alva är 40 år.", "explanation": "Direct wording without embellishment."}], "unsupported_claims": []}],
            "fact_checks": [{"fact_id": "f01", "field": "persona", "status": "retained", "quote": "Alva bor i Umeå.", "explanation": "Matches place."},
                            {"fact_id": "f02", "field": "persona", "status": "retained", "quote": "Alva är 40 år.", "explanation": "Matches age."}],
            "summary": "Clear short factual prose; insufficient input for the richer reference detail."}


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.targets = json.loads(ev.DEFAULT_TARGETS.read_text())

    def test_valid_schema_does_not_certify_population_or_semantic_fidelity(self):
        report = ev.evaluate([sample()], self.targets)
        self.assertTrue(report["schema_and_receipts_pass"])
        self.assertFalse(report["population_certified"])
        self.assertFalse(report["records"][0]["semantic_fidelity_verified_by_code"])
        self.assertEqual(report["records"][0]["target_review"]["status"], "not_run")

    def test_unknown_fields_cannot_be_filled_even_with_plausible_prose(self):
        row = sample()
        row["hobbies_and_interests"] = "Alva tycker om att läsa."
        result = ev.inspect_record(row)
        self.assertIn("hobbies_and_interests:unknown_field_filled", result["errors"])

    def test_missing_source_references_do_not_pass(self):
        row = sample()
        row["grounded"]["input_dossier"]["facts"][0]["source_ids"] = ["made_up_source"]
        self.assertIn("fact:f01:missing_source_receipt", ev.inspect_record(row)["errors"])

    def test_active_field_and_assigned_facts_must_agree(self):
        row = sample()
        row["grounded"]["input_dossier"]["field_states"]["persona"] = "undisclosed"
        self.assertIn("persona:assigned_facts_in_inactive_field", ev.inspect_record(row)["errors"])

    def test_repetition_counts_cross_person_not_within_person_reuse(self):
        row = sample()
        row["persona"] = "Alva läser en bok varje kväll. Alva läser en bok varje kväll."
        self.assertEqual(ev.repeated_ngrams([row])["repeated_window_count"], 0)
        other = copy.deepcopy(row)
        other["uuid"] = "fresh-person-2"
        self.assertGreater(ev.repeated_ngrams([row, other])["repeated_window_count"], 0)

    def test_judge_must_cover_all_fact_field_assignments(self):
        result = judgment()
        result["fact_checks"].pop()
        self.assertIn("fact_check_coverage_mismatch", ev.validate_judgment(sample(), result))

    def test_judge_quote_must_exist_in_exact_field(self):
        result = judgment()
        result["field_reviews"][0]["evidence"][0]["quote"] = "Alva är glad över sitt nya jobb."
        self.assertIn("invalid_or_unexplained_candidate_quote", ev.validate_judgment(sample(), result))

    def test_contradictory_fidelity_pass_is_invalid(self):
        result = judgment()
        result["fact_checks"][0]["status"] = "changed"
        self.assertIn("contradictory_fidelity_pass", ev.validate_judgment(sample(), result))

    def test_malformed_judge_results_fail_without_crashing(self):
        for result in (None, [], {"field_reviews": None}, {"field_reviews": [], "fact_checks": [None]}):
            self.assertTrue(ev.validate_judgment(sample(), result))
        result = judgment()
        result["field_reviews"][0]["evidence"] = [None]
        self.assertIn("evidence_not_object", ev.validate_judgment(sample(), result))

    def test_stale_review_is_not_reused_after_text_edit(self):
        row = sample()
        receipt = {"id": row["uuid"], "record_sha256": ev.digest(row), "targets_sha256": ev.digest(self.targets),
                   "assessment_type": "agent", "reviewer": "test-reviewer", "judgment": judgment()}
        self.assertEqual(ev.evaluate([row], self.targets, [receipt])["records"][0]["target_review"]["status"], "reviewed")
        row["persona"] += " Alva har två hundar."
        result = ev.evaluate([row], self.targets, [receipt])["records"][0]["target_review"]
        self.assertEqual(result["status"], "invalid")
        self.assertIn("stale_record_or_target_binding", result["errors"])
        report = ev.evaluate([row], self.targets, [receipt])
        output = ev.render_report([row], self.targets, report)
        self.assertIn('<code>fresh-person-1</code> · invalid · richness: not accepted for assessment', output)
        self.assertNotIn('<code>fresh-person-1</code> · meets_target', output)
        self.assertIn('Target review rejected:', output)

    def test_targets_have_authored_provenance_and_all_eleven_fields(self):
        for item in self.targets["references"]:
            self.assertFalse(item["provenance"]["statistical_evidence"])
            self.assertEqual(set(item["texts"]), set(ev.FIELDS))
            self.assertEqual(len(item["provenance"]["source_sha256"]), 64)

    def test_report_escapes_text_and_renders_all_fields_and_target_examples(self):
        row = sample()
        row["persona"] = '<script>alert("unsafe")</script>'
        row["grounded"]["input_dossier"]["identity"]["name"] = '<img src=x onerror="unsafe">'
        report = ev.evaluate([row], self.targets)
        output = ev.render_report([row], self.targets, report)
        self.assertNotIn('<script>', output)
        self.assertNotIn('<img src=x', output)
        self.assertIn('&lt;script&gt;', output)
        for field in ev.FIELDS:
            self.assertIn(f'<h3>{field}', output)
        self.assertIn('Agnes Björnfelt', output)
        self.assertIn('not statistical targets', output)

    def test_request_is_bound_and_does_not_treat_reference_subjects_as_targets(self):
        row = sample()
        request = ev.build_judge_request(row, self.targets)
        self.assertEqual(request["record_sha256"], ev.digest(row))
        self.assertIn('NOT targets', request["messages"][0]["content"])
        self.assertIn('less_detail_in_source', request["messages"][1]["content"])

    def test_repeated_record_id_cannot_silently_reduce_denominator(self):
        result = ev.evaluate([sample(), sample()], self.targets)
        self.assertFalse(result["schema_and_receipts_pass"])
        self.assertIn('duplicate_record_ids', result['cohort_errors'])


if __name__ == '__main__':
    unittest.main()
