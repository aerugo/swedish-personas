"""Semantic gate contracts with recorded, deterministic fake API responses."""

import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import grounded_prose as gp


def seed():
    return {
        "uuid": "00000000-0000-0000-0000-000000000001",
        "name": "Rut Testnamn", "age": 40, "kommun": "Uppsala",
        "grounded_dossier": {
            "schema_version": "1.0",
            "identity": {"name": "Rut Testnamn", "age": 40, "kommun": "Uppsala", "pronouns": None},
            "field_states": {field: "known" if field in ("persona", "professional_persona") else "undisclosed" for field in gp.FIELDS},
            "facts": [
                {"id": "f1", "text": "Rut bor i Uppsala kommun.", "fields": ["persona"], "source_ids": ["s1"], "provenance": {"test": True}},
                {"id": "f2", "text": "Rut är anställd.", "fields": ["professional_persona"], "source_ids": ["s1"], "provenance": {"test": True}},
            ],
            "sources": {"s1": {"title": "Test source; not population evidence"}},
            "limitations": ["Unit-test fixture; no demographic claims."],
        },
    }


def prose():
    return {"persona": "Rut bor i Uppsala kommun.", "professional_persona": "Rut är anställd."}


def judgment(output=None):
    output = output or prose()
    return {
        "schema_version": "1.0",
        "fact_checks": [
            {"fact_id": "f1", "field": "persona", "status": "retained", "quote": "Rut bor i Uppsala kommun.", "explanation": "Residence retained."},
            {"fact_id": "f2", "field": "professional_persona", "status": "retained", "quote": "Rut är anställd.", "explanation": "Employee category retained."},
        ],
        "identity_checks": [
            {"attribute": "name", "status": "consistent", "field": "persona", "quote": "Rut", "explanation": "Supplied first name."},
            {"attribute": "age", "status": "not_mentioned", "field": None, "quote": "", "explanation": "Age not mentioned."},
            {"attribute": "kommun", "status": "consistent", "field": "persona", "quote": "Uppsala", "explanation": "Matches municipality."},
            {"attribute": "pronouns", "status": "not_mentioned", "field": None, "quote": "", "explanation": "No personal pronoun inferred."},
        ],
        "unsupported_claims": [],
        "style_checks": [
            {"field": field, "natural_swedish": 5, "register_fit": 5, "sentimental_embellishment": 1,
             "quotes": [], "explanation": "Natural concise factual Swedish."} for field in output
        ],
        "unresolved": [],
    }


class FakeClient:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def chat(self, messages, *, temperature, max_tokens):
        self.calls.append({"messages": copy.deepcopy(messages), "temperature": temperature, "max_tokens": max_tokens})
        if not self.responses:
            raise AssertionError("Unexpected additional inference call")
        value = self.responses.pop(0)
        return {"text": value if isinstance(value, str) else json.dumps(value, ensure_ascii=False),
                "model": "test-model", "usage": {"completion_tokens": 10},
                "authorization": "DO-NOT-RETAIN", "headers": {"Authorization": "DO-NOT-RETAIN"}}


class GroundedProseTests(unittest.TestCase):
    def test_unknown_fields_never_requested_or_filled(self):
        person = seed()
        messages = gp.build_messages(person)
        payload = json.loads(messages[1]["content"])
        self.assertEqual(set(payload["fakta_per_falt"]), {"persona", "professional_persona"})
        self.assertNotIn("healthcare_persona", messages[0]["content"])
        self.assertIsNone(payload["identitet"]["pronouns"])
        writer = FakeClient(prose())
        result = gp.write_grounded(writer, person)
        for field in set(gp.FIELDS) - set(prose()):
            self.assertEqual(result[field], "")
        self.assertEqual(result["skills_and_expertise_list"], [])
        self.assertEqual(result["hobbies_and_interests_list"], [])
        self.assertIsNone(result["work_profile"])
        self.assertEqual(result["grounded"]["status"], "unreviewed")

    def test_invalid_seed_fails_before_any_inference(self):
        bad = seed()
        bad["grounded_dossier"]["facts"][0]["source_ids"] = ["invented"]
        writer = FakeClient()
        with self.assertRaisesRegex(ValueError, "registered upstream source"):
            gp.write_grounded(writer, bad)
        self.assertEqual(writer.calls, [])
        bad = seed()
        bad["grounded_dossier"]["field_states"]["healthcare_persona"] = "known"
        with self.assertRaisesRegex(ValueError, "state disagree"):
            gp.validate_dossier(bad)
        bad = seed()
        bad["age"] = 41
        with self.assertRaisesRegex(ValueError, "ages? differ"):
            gp.validate_dossier(bad)

    def test_extra_fields_cannot_sneak_through_schema(self):
        candidate = {**prose(), "healthcare_persona": "Rut är frisk."}
        writer = FakeClient(candidate)
        result = gp.write_grounded(writer, seed(), max_repairs=0)
        self.assertIn("failed", result)
        self.assertEqual(result["healthcare_persona"], "")
        self.assertIn("structural_errors", result["grounded"]["attempts"][0])

    def test_duplicate_json_keys_and_wrappers_fail(self):
        for text in ('{"persona":"a","persona":"b"}', 'Here is JSON:\n{}', '```json\n{}\n```\nextra', '{"x":NaN}'):
            with self.assertRaises(ValueError):
                gp.parse_json(text)

    def test_complete_valid_assessment_passes_and_receipts_are_safe(self):
        person = seed()
        before = copy.deepcopy(person)
        result = gp.write_grounded(FakeClient(prose()), person, FakeClient(judgment()))
        self.assertEqual(result["grounded"]["status"], "model_review_passed")
        self.assertNotIn("failed", result)
        self.assertEqual(result["completion_tokens"], 20)
        self.assertFalse(result["grounded"]["statistical_validity_checked_by_writer"])
        self.assertEqual(person, before)
        self.assertNotIn("DO-NOT-RETAIN", json.dumps(result))
        self.assertEqual(result["grounded"]["output_sha256"], gp.digest({f: result[f] for f in gp.FIELDS}))

    def test_judge_must_cover_every_pair_and_quote_actual_output(self):
        person = seed()
        output = gp.assemble(person, prose())
        for mutate in (
            lambda a: a["fact_checks"].pop(),
            lambda a: a["fact_checks"].append(copy.deepcopy(a["fact_checks"][0])),
            lambda a: a["fact_checks"][0].update(quote="Rut bor i Göteborg."),
            lambda a: a["identity_checks"].pop(),
            lambda a: a["style_checks"].pop(),
            lambda a: a["style_checks"][0].update(natural_swedish=3),
            lambda a: a["fact_checks"][0].update(quote=""),
        ):
            assessment = judgment()
            mutate(assessment)
            self.assertTrue(gp.validate_assessment(person, output, assessment))

    def test_judge_malformed_bounded_format_retry_fails_closed(self):
        incomplete = judgment()
        incomplete["fact_checks"].pop()
        judge = FakeClient(incomplete, incomplete)
        writer = FakeClient(prose())
        result = gp.write_grounded(writer, seed(), judge)
        self.assertIn("failed", result)
        self.assertEqual(len(writer.calls), 1)
        self.assertEqual(len(judge.calls), 2)
        self.assertEqual(result["grounded"]["status"], "failed")
        retry_data = json.loads(judge.calls[1]["messages"][1]["content"])
        self.assertIn("previous_assessment_format_errors", retry_data)
        self.assertEqual(len(result["grounded"]["attempts"]), 3)

    def test_judge_format_retry_can_recover_without_rewriting_person(self):
        writer = FakeClient(prose())
        judge = FakeClient("not JSON", judgment())
        result = gp.write_grounded(writer, seed(), judge)
        self.assertEqual(result["grounded"]["status"], "model_review_passed")
        self.assertEqual(len(writer.calls), 1)
        self.assertEqual(result["retries"], 0)
        self.assertEqual(result["grounded"]["attempts"][2]["stage"], "judge_format_retry")

    def test_cross_field_leakage_is_targeted_repaired_and_reassessed(self):
        candidate = {**prose(), "persona": "Rut bor i Uppsala kommun. Rut är anställd."}
        review = judgment()
        review["unsupported_claims"] = [{"field": "persona", "quote": "Rut är anställd.",
                                         "explanation": "Employment fact belongs only to professional_persona."}]
        writer = FakeClient(candidate, {"persona": prose()["persona"]})
        judge = FakeClient(review, judgment())
        result = gp.write_grounded(writer, seed(), judge)
        self.assertEqual(result["grounded"]["status"], "model_review_passed")
        self.assertEqual(result["retries"], 1)
        repair_payload = json.loads(writer.calls[1]["messages"][1]["content"])
        self.assertEqual(set(repair_payload["fakta_per_falt"]), {"persona"})
        self.assertNotIn("f2", json.dumps(repair_payload["fakta_per_falt"]))
        self.assertEqual(result["professional_persona"], prose()["professional_persona"])
        self.assertEqual(len(judge.calls), 2)
        self.assertEqual(result["grounded"]["attempts"][1]["computed_pass"], False)

    def test_repair_cannot_modify_other_fields(self):
        candidate = {**prose(), "persona": "Rut bor i Uppsala kommun. Rut är anställd."}
        review = judgment()
        review["unsupported_claims"] = [{"field": "persona", "quote": "Rut är anställd.", "explanation": "Wrong field."}]
        writer = FakeClient(candidate, prose())
        result = gp.write_grounded(writer, seed(), FakeClient(review), max_repairs=1)
        self.assertIn("failed", result)
        self.assertEqual(result["professional_persona"], prose()["professional_persona"])
        self.assertEqual(result["persona"], candidate["persona"])

    def test_repeated_semantic_failure_is_bounded_and_keeps_same_seed(self):
        candidate = {**prose(), "persona": "Rut bor i Uppsala kommun. Rut är anställd."}
        review = judgment()
        review["unsupported_claims"] = [{"field": "persona", "quote": "Rut är anställd.", "explanation": "Wrong field."}]
        writer = FakeClient(candidate, {"persona": candidate["persona"]}, {"persona": candidate["persona"]})
        judge = FakeClient(review, review, review)
        result = gp.write_grounded(writer, seed(), judge, max_repairs=2)
        self.assertIn("failed", result)
        self.assertEqual(len(writer.calls), 3)
        self.assertEqual(len(judge.calls), 3)
        self.assertEqual(result["uuid"], seed()["uuid"])
        self.assertEqual(result["grounded"]["input_sha256"], gp.digest(seed()["grounded_dossier"]))

    def test_explicit_uncertainty_in_judgment_never_counts_as_pass(self):
        assessment = judgment()
        assessment["unresolved"] = [{"field": "professional_persona", "quote": "anställd", "explanation": "Cannot establish correct category rendering."}]
        result = gp.write_grounded(FakeClient(prose()), seed(), FakeClient(assessment), max_repairs=0)
        self.assertIn("failed", result)
        self.assertEqual(result["grounded"]["status"], "failed")

    def test_repaired_candidate_cannot_inherit_previous_judgment(self):
        candidate = {**prose(), "persona": "Rut bor i Uppsala kommun. Rut är anställd."}
        review = judgment()
        review["unsupported_claims"] = [{"field": "persona", "quote": "Rut är anställd.", "explanation": "Wrong field."}]
        writer = FakeClient(candidate, {"persona": prose()["persona"]})
        result = gp.write_grounded(writer, seed(), FakeClient(review, "broken", "broken"))
        self.assertIn("failed", result)
        self.assertEqual(result["persona"], prose()["persona"])
        self.assertIsNone(result["grounded"]["semantic_assessment"])
        self.assertIsNone(result["grounded"]["semantic_assessment_output_sha256"])
        self.assertIn("assessment", result["grounded"]["attempts"][1])

    def test_all_eleven_fields_supported_without_fixed_sentence_counts(self):
        person = seed()
        dossier = person["grounded_dossier"]
        dossier["field_states"] = {field: "known" for field in gp.FIELDS}
        dossier["sources"] = {"s" + str(i): {"title": "Synthetic unit-test evidence " + str(i) + "; NOT real statistics."}
                              for i in range(len(gp.FIELDS))}
        dossier["facts"] = [{"id": "f" + str(i), "text": "Uttryckligen tilldelat testfaktum nummer " + str(i) + ".",
                             "fields": [field], "source_ids": ["s" + str(i)], "provenance": {"test": True}}
                            for i, field in enumerate(gp.FIELDS)]
        output = {field: "Tilldelad kort text." for field in gp.FIELDS}
        result = gp.write_grounded(FakeClient(output), person)
        self.assertEqual({field: result[field] for field in gp.FIELDS}, output)
        self.assertEqual(result["grounded"]["status"], "unreviewed")

    def test_sampler_age_metadata_preserves_open_ended_age(self):
        person = seed()
        person["age"] = 100
        person["age_is_lower_bound"] = True
        identity = person["grounded_dossier"]["identity"]
        identity.update(age=100, age_label="100 år eller äldre", age_is_lower_bound=True)
        person["grounded_dossier"]["facts"][0]["text"] = "Rut är 100 år eller äldre och bor i Uppsala kommun."
        gp.validate_dossier(person)
        payload = json.loads(gp.build_messages(person)[1]["content"])
        self.assertEqual(payload["identitet"]["age_label"], "100 år eller äldre")
        self.assertTrue(payload["identitet"]["age_is_lower_bound"])
        self.assertIn("nedre gräns", gp.build_messages(person)[0]["content"])
        self.assertIn("lower bound", gp.build_judge_messages(person, gp.assemble(person, prose()))[0]["content"])
        identity["age_label"] = "100 år"
        with self.assertRaisesRegex(ValueError, "exact/lower-bound scope"):
            gp.validate_dossier(person)

    def test_optional_age_metadata_must_be_consistent_and_complete(self):
        person = seed()
        identity = person["grounded_dossier"]["identity"]
        identity.update(age_label="40 år", age_is_lower_bound=False)
        gp.validate_dossier(person)
        identity["age_is_lower_bound"] = "false"
        with self.assertRaisesRegex(ValueError, "boolean"):
            gp.validate_dossier(person)
        del identity["age_is_lower_bound"]
        with self.assertRaisesRegex(ValueError, "occur together"):
            gp.validate_dossier(person)
        person = seed()
        person["age_is_lower_bound"] = True
        with self.assertRaisesRegex(ValueError, "bounds differ"):
            gp.validate_dossier(person)

    def test_lists_use_only_explicit_sourced_labels_not_generated_prose(self):
        person = seed()
        dossier = person["grounded_dossier"]
        dossier["field_states"]["hobbies_and_interests"] = "known"
        dossier["facts"].append({"id": "f3", "text": "Rut ägnar sig åt friluftsliv.",
                                 "fields": ["hobbies_and_interests"], "source_ids": ["s1"],
                                 "provenance": {"test": True},
                                 "list_values": {"hobbies_and_interests_list": ["Friluftsliv"]}})
        candidate = {**prose(), "hobbies_and_interests": "Rut är ute i naturen."}
        result = gp.write_grounded(FakeClient(candidate), person)
        self.assertEqual(result["hobbies_and_interests_list"], ["Friluftsliv"])
        self.assertEqual(result["skills_and_expertise_list"], [])
        dossier["facts"][-1]["list_values"] = {"skills_and_expertise_list": ["Friluftsliv"]}
        with self.assertRaisesRegex(ValueError, "matching narrative"):
            gp.validate_dossier(person)
        dossier["facts"][-1]["list_values"] = {"hobbies_and_interests_list": ["Fjällvandring"]}
        with self.assertRaisesRegex(ValueError, "literal substrings"):
            gp.validate_dossier(person)

    def test_single_outer_fence_normalization_is_recorded_with_raw_response(self):
        text = "```json\n" + json.dumps(prose(), ensure_ascii=False) + "\n```"
        result = gp.write_grounded(FakeClient(text), seed())
        self.assertEqual(result["grounded"]["status"], "unreviewed")
        event = result["grounded"]["attempts"][0]
        self.assertEqual(event["response"]["text"], text)
        self.assertEqual(event["json_normalization"], "single_outer_code_fence_removed")

    def test_repeated_full_names_are_contextual_diagnostics_not_automatic_failure(self):
        person = seed()
        output = gp.assemble(person, {
            "persona": "Rut Testnamn bor i Uppsala kommun. Rut Testnamn är 40 år.",
            "professional_persona": "Rut Testnamn är anställd.",
        })
        observations = gp.style_observations(person, output)
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0]["field"], "persona")
        self.assertEqual(observations[0]["full_name_mentions"], 2)
        self.assertEqual(observations[0]["approximate_sentences"], 2)
        payload = json.loads(gp.build_judge_messages(person, output)[1]["content"])
        self.assertEqual(payload["style_observations"], observations)
        output["persona"] = "Rut Testnamn bor i Uppsala kommun. Rut är 40 år."
        self.assertEqual(gp.style_observations(person, output), [])
        output["persona"] = "Rut Testnamn bor i Uppsala kommun. Rut Testnamns ålder är 40 år."
        self.assertEqual(gp.style_observations(person, output)[0]["full_name_mentions"], 2)

    def test_style_only_repair_preserves_all_other_fields_and_uses_no_new_facts(self):
        candidate = {**prose(), "persona": "Rut bor i Uppsala kommun. Rut Testnamn är 40 år. Rut Testnamn bor där."}
        review = judgment()
        review["style_checks"][0].update(register_fit=3, quotes=["Rut Testnamn är 40 år. Rut Testnamn bor där."],
                                          explanation="Unnecessary full-name repetition makes this short paragraph stiff.")
        writer = FakeClient(candidate, {"persona": prose()["persona"]})
        result = gp.write_grounded(writer, seed(), FakeClient(review, judgment()))
        self.assertEqual(result["grounded"]["status"], "model_review_passed")
        self.assertEqual(result["professional_persona"], candidate["professional_persona"])
        repair = json.loads(writer.calls[1]["messages"][1]["content"])
        self.assertEqual(set(repair["fakta_per_falt"]), {"persona"})
        self.assertEqual(repair["granskningsproblem"][0]["kind"], "style")

    def test_grammatical_municipality_inflection_keeps_canonical_identity(self):
        person = seed()
        person["kommun"] = "Stockholm"
        person["grounded_dossier"]["identity"]["kommun"] = "Stockholm"
        person["grounded_dossier"]["facts"][0]["text"] = "Rut bor i Stockholm kommun."
        candidate = {**prose(), "persona": "Rut bor i Stockholms kommun."}
        review = judgment()
        review["fact_checks"][0]["quote"] = candidate["persona"]
        review["identity_checks"][2]["quote"] = "Stockholms kommun"
        result = gp.write_grounded(FakeClient(candidate), person, FakeClient(review))
        self.assertEqual(result["grounded"]["status"], "model_review_passed")
        self.assertEqual(result["grounded"]["input_dossier"]["identity"]["kommun"], "Stockholm")
        self.assertEqual(result["persona"], candidate["persona"])

    def test_municipal_phrases_cover_vowels_consonants_and_exceptions(self):
        expected = {
            "Stockholm": "Stockholms kommun", "Kil": "Kils kommun",
            "Trollhättan": "Trollhättans kommun", "Uppsala": "Uppsala kommun",
            "Eskilstuna": "Eskilstuna kommun", "Norrtälje": "Norrtälje kommun",
            "Örebro": "Örebro kommun", "Malmö": "Malmö kommun",
            "Borås": "Borås kommun", "Kalix": "Kalix kommun",
            "Falun": "Falu kommun", "Kalmar": "Kalmar kommun",
            "Upplands Väsby": "Upplands Väsby kommun", "Lilla Edet": "Lilla Edets kommun",
            "Dals-Ed": "Dals-Eds kommun", "London": "kommunen London",
            "Łódź": "kommunen Łódź",
        }
        for canonical, phrase in expected.items():
            with self.subTest(kommun=canonical):
                self.assertEqual(gp.kommun_phrase(canonical), phrase)
                person = seed()
                person["grounded_dossier"]["identity"]["kommun"] = canonical
                self.assertEqual(gp.language_issues(person, {"persona": "Rut bor i " + phrase + "."}), [])
                self.assertEqual(gp.language_issues(person, {"persona": "Rut bor i kommunen " + canonical + "."}), [])

    def test_bad_municipal_forms_are_not_confused_with_other_genitives(self):
        for canonical, bad in (("Eskilstuna", "Eskilstunas kommun"), ("Norrtälje", "Norrtäljes kommun"),
                               ("Stockholm", "Stockholm kommun"), ("Kalix", "Kalixs kommun"),
                               ("Falun", "Faluns kommun"), ("Kalmar", "Kalmars kommun"),
                               ("London", "Londons kommun")):
            with self.subTest(kommun=canonical):
                person = seed()
                person["grounded_dossier"]["identity"]["kommun"] = canonical
                errors = gp.language_issues(person, {"persona": "Rut bor i " + bad + "."})
                self.assertEqual(len(errors), 1)
                self.assertEqual(errors[0]["quote"], bad)
        person = seed()
        person["grounded_dossier"]["identity"]["kommun"] = "Malmö"
        self.assertEqual(gp.language_issues(person, {"persona": "Malmös invånare bor i Malmö kommun."}), [])

    def test_municipality_language_repair_keeps_person_and_other_fields(self):
        person = seed()
        person["kommun"] = "Eskilstuna"
        person["grounded_dossier"]["identity"]["kommun"] = "Eskilstuna"
        person["grounded_dossier"]["facts"][0]["text"] = "Rut bor i Eskilstuna kommun."
        candidate = {**prose(), "persona": "Rut bor i Eskilstunas kommun."}
        fixed = "Rut bor i Eskilstuna kommun."
        review = judgment()
        review["fact_checks"][0]["quote"] = fixed
        review["identity_checks"][2]["quote"] = "Eskilstuna"
        writer = FakeClient(candidate, {"persona": fixed})
        judge = FakeClient(review)
        result = gp.write_grounded(writer, person, judge)
        self.assertEqual(result["grounded"]["status"], "model_review_passed")
        self.assertEqual(result["grounded"]["input_sha256"], gp.digest(person["grounded_dossier"]))
        self.assertEqual(result["professional_persona"], prose()["professional_persona"])
        self.assertEqual(result["persona"], fixed)
        self.assertEqual(len(judge.calls), 1)
        self.assertEqual([a["stage"] for a in result["grounded"]["attempts"]], ["writer", "repair", "judge"])
        self.assertIn("language_form_errors", result["grounded"]["attempts"][0])
        self.assertEqual(result["grounded"]["language_form_errors"], [])
        repair = json.loads(writer.calls[1]["messages"][1]["content"])
        self.assertEqual(set(repair["fakta_per_falt"]), {"persona"})

    def test_unfixed_punctuation_is_bounded_and_never_reaches_judge(self):
        candidate = {**prose(), "professional_persona": "Rut är anställd inom gruppen ekonomiassistenter m.fl.."}
        writer = FakeClient(candidate, {"professional_persona": candidate["professional_persona"]},
                            {"professional_persona": candidate["professional_persona"]})
        judge = FakeClient()
        result = gp.write_grounded(writer, seed(), judge)
        self.assertIn("failed", result)
        self.assertEqual(len(writer.calls), 3)
        self.assertEqual(len(judge.calls), 0)
        self.assertEqual(result["uuid"], seed()["uuid"])
        self.assertEqual(result["grounded"]["language_form_errors"][0]["quote"], "m.fl..")
        self.assertEqual(gp.language_issues(seed(), {"professional_persona": "Rut hör till gruppen ekonomiassistenter m.fl."}), [])

    def test_sanitized_transport_diagnostics_are_preserved_without_debug_state(self):
        class DiagnosticClient(FakeClient):
            def chat(self, messages, *, temperature, max_tokens):
                reply = super().chat(messages, temperature=temperature, max_tokens=max_tokens)
                reply.update({
                    "transport_errors": [{"status": 503, "detail": "Temporary failure; token=[REDACTED]",
                                          "headers": {"Authorization": "DO-NOT-RETAIN"}},
                                         {"status": "transport", "detail": "Timed out"}],
                    "elapsed_seconds": 3.25, "started_utc": "2026-11-28T22:00:00Z",
                    "request_sha256": "a" * 64,
                    "request": {"headers": {"Authorization": "DO-NOT-RETAIN"}},
                    "key_file": "/private/DO-NOT-RETAIN",
                })
                return reply

        result = gp.write_grounded(DiagnosticClient(prose()), seed())
        event = result["grounded"]["attempts"][0]
        response = event["response"]
        self.assertEqual(response["transport_errors"], [
            {"status": 503, "detail": "Temporary failure; token=[REDACTED]"},
            {"status": "transport", "detail": "Timed out"},
        ])
        self.assertEqual(response["elapsed_seconds"], 3.25)
        self.assertEqual(response["started_utc"], "2026-11-28T22:00:00Z")
        self.assertEqual(response["request_sha256"], "a" * 64)
        self.assertEqual(event["response_sha256"], gp.digest(response))
        self.assertNotIn("DO-NOT-RETAIN", json.dumps(result))

    def test_malformed_transport_metadata_cannot_hide_nested_secrets(self):
        reply = {"transport_errors": [{"status": {"Authorization": "SECRET"}, "detail": "bad"},
                                      {"status": 500, "detail": {"Authorization": "SECRET"}},
                                      {"status": "SECRET", "detail": "unknown status"}],
                 "elapsed_seconds": float("inf"), "started_utc": {"token": "SECRET"},
                 "request_sha256": "https://example.invalid/?token=SECRET"}
        self.assertEqual(gp._transport_metadata(reply), {"transport_errors": []})

    def test_explanation_never_programmatically_overrides_a_failing_status(self):
        review = judgment()
        review["fact_checks"][0].update(status="omitted", quote="",
                                        explanation="On reflection this is retained.")
        result = gp.write_grounded(FakeClient(prose()), seed(), FakeClient(review), max_repairs=0)
        self.assertEqual(result["grounded"]["status"], "failed")
        self.assertIn("failed", result)
        self.assertEqual(result["grounded"]["semantic_assessment"]["fact_checks"][0]["status"], "omitted")


if __name__ == "__main__":
    unittest.main()
