"""Actual stage ordering and immutable shared work in the new writing route."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_pipeline as rp
import rich_styleguide as sg
import rich_work as rw
from rich_context import VERSION_SCOPE
from test_rich_styleguide import fixture, raw_prose


class IntegratedClient:
    model = "offline-integrated-test"
    url = "offline://integrated"

    def __init__(self, life, work, fail_life=False):
        self.life, self.work = life, work
        self.calls = []
        self.fail_life = fail_life

    def chat(self, messages, **options):
        system = messages[0]["content"]
        if system == rw.SYSTEM:
            stage, result = "work", self.work
        elif system.startswith("Du bygger ett rikt livsunderlag"):
            stage, result = "life", self.life
        elif system == sg.SYSTEM:
            stage, result = "prose", raw_prose()
        else:
            raise AssertionError("Unexpected classifier, editor or judge")
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append((stage, request))
        if stage == "life" and self.fail_life:
            self.fail_life = False
            raise RuntimeError("Deliberate transport interruption after work")
        return {"text": json.dumps(result, ensure_ascii=False), "request": request,
                "model": self.model, "endpoint": self.url}


class IntegratedPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = rw.load_assets()

    def inputs(self, employed=True):
        row, selected, life, _, _ = fixture()
        if employed:
            row["base"].update(occupation_code="2273", occupation="Arbetsterapeuter",
                employment_status="anställd", industry="Vård och omsorg", kommun="Malmö",
                education_level="eftergymnasial utbildning, 3 år eller mer")
        life["details"][1]["entrypoint_candidate"] = True
        work = {"job_title": "Arbetsterapeut", "workplace": "Kommunal mottagning i Malmö",
                "seniority": "erfaren", "tools": ["Journal", "Bedömningsstöd"],
                "tasks": [{"task_id": task["task_id"], "share_percent": 25, "detail": task["task"]}
                          for task in self.assets["catalogue"]["groups"]["2273"]["tasks"][:4]]}
        return row, selected, life, work

    def run_profile(self, row, client, folder, **options):
        return rp.run_person(row, folder, client, editor=False, writer_style=sg.STYLE,
                             work_assets=self.assets, **options)

    def test_work_precedes_both_stages_and_context_is_identical(self):
        row, selected, life, work = self.inputs()
        life["details"][2]["anchor_ids"] = ["r1", "established_work"]
        before = copy.deepcopy(row)
        client = IntegratedClient(life, work)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp)
            self.assertEqual([stage for stage, _ in client.calls], ["work", "life", "prose"])
            payloads = [json.loads(request["messages"][1]["content"]) for _, request in client.calls]
            context = profile["established_work"]
            self.assertEqual(payloads[1]["established_work"], context)
            self.assertEqual(payloads[2]["givna_forhallanden"]["etablerat_arbete"], context)
            self.assertEqual(profile["work_record"]["origin"], "model_prior_assignment")
            self.assertEqual(profile["work_record"]["status"], "validated")
            self.assertEqual(profile["context_version"], VERSION_SCOPE)
            self.assertEqual(payloads[0]["components"], payloads[1]["components"])
            frame = payloads[2]["statistiska_ramar"]
            self.assertEqual({item["id"]: item for item in frame["innehall"] + frame["endast_kontroll"]},
                             {item["id"]: item for item in payloads[1]["components"]["items"]})
            from rich_family import TIMELINE_PROMPT_VERSION, TIMELINE_PROMPT
            self.assertEqual(profile["generation_contract"]["life_prompt"], TIMELINE_PROMPT_VERSION)
            self.assertIn(TIMELINE_PROMPT, client.calls[1][1]["messages"][0]["content"])
            self.assertEqual(profile["generation_contract"]["work"], rw.VERSION)
            self.assertEqual(profile["writer_contract"]["prompt_sha256"], sg.PROMPT_SHA256)
            self.assertEqual(profile["writer_contract"]["payload_version"], "role-separated-writer-1.1")
            self.assertEqual(payloads[1]["base"], payloads[2]["givna_forhallanden"]["base"])
            self.assertTrue(payloads[1]["base"]["measurement_notes"])
            self.assertEqual(rp.run_person(row, tmp, client, editor=False, writer_style=sg.STYLE,
                             work_assets=self.assets), profile)
            self.assertEqual(len(client.calls), 3)
        self.assertEqual(row, before)
        self.assertEqual(profile["selected_components"], selected)

    def test_uncertain_life_interruption_preserves_work_and_does_not_redispatch(self):
        row, _, life, work = self.inputs()
        client = IntegratedClient(life, work, fail_life=True)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "transport interruption"):
                self.run_profile(row, client, tmp)
            self.assertTrue((Path(tmp) / "stages" / row["id"] / "work_record.json").exists())
            with self.assertRaisesRegex(ValueError, "terminal uncertain"):
                self.run_profile(row, client, tmp)
            folder = Path(tmp) / "stages" / row["id"]
            self.assertTrue((folder / "life.dispatch1.json").exists())
            self.assertFalse((folder / "life.attempt1.json").exists())
        self.assertEqual([stage for stage, _ in client.calls], ["work", "life"])

    def test_unknown_occupation_needs_no_work_inference(self):
        row, _, life, work = self.inputs(employed=False)
        client = IntegratedClient(life, work)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp)
            self.assertFalse((Path(tmp) / "stages" / row["id"] / "work.json").exists())
        self.assertEqual([stage for stage, _ in client.calls], ["life", "prose"])
        self.assertIsNone(profile["work_record"]["work"])
        self.assertEqual(profile["work_record"]["status"], "occupation_not_established")

    def test_mismatch_is_terminal_work_result_without_losing_person(self):
        row, _, life, _ = self.inputs()
        mismatch = {"status": "catalogue_role_mismatch",
                    "reason": "De givna uppgifterna bildar inte fyra kompatibla moment i denna verksamhet.",
                    "constraint_refs": ["base:industry"], "compatible_task_ids": []}
        client = IntegratedClient(life, mismatch)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp)
        self.assertEqual([stage for stage, _ in client.calls], ["work", "life", "prose"])
        self.assertEqual(profile["id"], row["id"])
        self.assertEqual(profile["work_record"]["status"], "catalogue_role_mismatch")
        self.assertIsNone(profile["work_record"]["work"])
        self.assertEqual(len(profile["texts"]), 11)

    def test_entrypoint_is_logged_without_another_model_call(self):
        from rich_material import choose_entrypoint, prompt_entrypoint, MATERIAL_VERSION
        row, _, life, work = self.inputs()
        client = IntegratedClient(life, work)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp, life_material="concrete-notes", narrative_seed=31)
            entrypoint = choose_entrypoint(life, row["id"], 31)
            self.assertEqual(profile["entrypoint_plan"], entrypoint)
            saved = Path(tmp) / "stages" / row["id"] / "narrative_entrypoint.json"
            self.assertEqual(json.loads(saved.read_text()), entrypoint)
            self.assertEqual(profile["generation_contract"]["life_material"], MATERIAL_VERSION)
            payload = json.loads(client.calls[-1][1]["messages"][1]["content"])
            self.assertEqual(payload["redaktionell_ingang"], prompt_entrypoint(entrypoint))
            self.assertEqual(client.calls[-1][1]["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual([stage for stage, _ in client.calls], ["work", "life", "prose"])

    def test_misplaced_family_event_retries_life_before_unchanged_v1_writer(self):
        row, selected, corrected, work = self.inputs()
        malformed = copy.deepcopy(corrected)
        first_event = malformed["timeline"][0]
        first_event["description"] = first_event["event"]
        first_event["event"] = first_event.pop("family_event")
        original_inputs = copy.deepcopy((row, malformed, corrected))

        class LifeRetryClient(IntegratedClient):
            def chat(self, messages, **options):
                if messages[0]["content"].startswith("Du bygger ett rikt livsunderlag"):
                    prior_lives = sum(stage == "life" for stage, _ in self.calls)
                    self.life = malformed if prior_lives == 0 else corrected
                return super().chat(messages, **options)

        client = LifeRetryClient(malformed, work)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp, life_material="concrete-notes")
            self.assertEqual([stage for stage, _ in client.calls],
                             ["work", "life", "life", "prose"])
            stage_dir = Path(tmp) / "stages" / row["id"]
            first = json.loads((stage_dir / "life.attempt1.json").read_text())["receipt"]
            second = json.loads((stage_dir / "life.attempt2.json").read_text())["receipt"]
            accepted = json.loads((stage_dir / "life.json").read_text())
            self.assertEqual(first["text"], json.dumps(malformed, ensure_ascii=False))
            self.assertEqual(second["text"], json.dumps(corrected, ensure_ascii=False))
            self.assertEqual(accepted["result"], corrected)
            self.assertEqual(profile["life_record"], corrected)
            first_errors = accepted["validation_attempts"][0]["errors"]
            self.assertEqual(len(first_errors), 1)
            self.assertIn("timeline[0].event must be a nonempty prose string", first_errors[0])
            self.assertIn("timeline[0].family_event, alongside event", first_errors[0])
            self.assertEqual(accepted["validation_attempts"][1], {"attempt": 2, "errors": []})
            self.assertFalse((stage_dir / "life.attempt3.json").exists())
            self.assertFalse((stage_dir / "prose.attempt2.json").exists())

            first_request, retry_request, writer_request = [request for _, request in client.calls[1:]]
            self.assertEqual(retry_request["messages"][:2], first_request["messages"])
            self.assertEqual([m["role"] for m in retry_request["messages"]],
                             ["system", "user", "assistant", "user"])
            self.assertEqual(json.loads(retry_request["messages"][2]["content"]), malformed)
            self.assertIn(first_errors[0], retry_request["messages"][3]["content"])
            self.assertEqual([request["max_tokens"] for request in
                              (first_request, retry_request, writer_request)], [8192, 8192, 8192])
            self.assertEqual(writer_request["temperature"], 0.7)
            original_guide = (ROOT / "research/rich_personas/methods/writer_styleguide_sv_v1.txt").read_text().strip()
            self.assertEqual(writer_request["messages"][0]["content"], original_guide)
            writer_payload = json.loads(writer_request["messages"][1]["content"])
            self.assertEqual(writer_payload["givna_forhallanden"]["liv"],
                             {key: value for key, value in corrected.items() if key != "details"})
            self.assertEqual(profile["family_diagnostics"]["timeline_shape_policy"], "timeline-prose-event-0.1")
            self.assertEqual(profile["family_diagnostics"]["checkable_linked_events"], 1)
            self.assertEqual(profile["family_diagnostics"]["errors"], [])
            self.assertEqual(profile["generation_contract"]["life_validation"], rp.LIFE_VALIDATION_VERSION)
            self.assertEqual(profile["selected_components"], selected)
            self.assertEqual(self.run_profile(row, client, tmp, life_material="concrete-notes"), profile)
            self.assertEqual(len(client.calls), 4)
        self.assertEqual((row, malformed, corrected), original_inputs)

    def test_altered_context_cannot_replace_saved_writer(self):
        row, selected, life, work = self.inputs()
        client = IntegratedClient(life, work)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp)
            altered = copy.deepcopy(profile["established_work"])
            altered["injected_role"] = "other work"
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                rp.write_person_prose(row, selected, life, tmp, client, established_work=altered,
                                     precise=True, anchors=profile["narrative_selection"]["anchors"],
                                     passages=profile["narrative_selection"]["passages"])
        self.assertEqual(len(client.calls), 3)

    def test_precision_without_its_generation_contract_fails_before_inference(self):
        row, selected, life, work = self.inputs()
        client = IntegratedClient(life, work)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "generation contract"):
                rp.write_person_prose(row, selected, life, tmp, client, precise=True)
        self.assertFalse(client.calls)


if __name__ == "__main__":
    unittest.main()
