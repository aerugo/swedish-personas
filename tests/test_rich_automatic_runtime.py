"""Offline provider doubles exercise real retry, checkpoint and batch boundaries."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_pipeline as rp
import rich_styleguide as sg
from rich_batch import run_bounded
from rich_generate import failure_record
from test_rich_styleguide import fixture, raw_prose
from test_rich_stage_dispatch import RecordedClient


class CycleClient:
    model = "offline-automatic-life-test"
    url = "offline://automatic-life-test"

    def __init__(self, life, correct_after=1):
        self.life = life
        self.correct_after = correct_after
        self.calls = []

    def chat(self, messages, **options):
        stage = "prose" if messages[0]["content"] == sg.SYSTEM else "life"
        result = raw_prose() if stage == "prose" else copy.deepcopy(self.life)
        if stage == "life" and sum(s == "life" for s, _ in self.calls) < self.correct_after:
            details = {d["id"]: d for d in result["details"]}
            details["d3"]["anchor_ids"] = ["d5"]
            details["d5"]["anchor_ids"] = ["d3"]
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append((stage, request))
        return {"text": json.dumps(result, ensure_ascii=False), "request": request,
                "model": self.model, "endpoint": self.url}


class AutomaticLifeTests(unittest.TestCase):
    def run_profile(self, row, client, directory):
        return rp.run_person(row, directory, client, editor=False, writer_style=sg.STYLE)

    def test_anton_shaped_cycle_repairs_automatically_before_prose_without_new_draw(self):
        row, assignments, life, _, _ = fixture()
        before = copy.deepcopy(row)
        client = CycleClient(life)
        with tempfile.TemporaryDirectory() as tmp:
            profile = self.run_profile(row, client, tmp)
            self.assertEqual([s for s, _ in client.calls], ["life", "life", "prose"])
            self.assertEqual(profile["selected_components"], assignments)
            self.assertEqual(profile["base"], row["base"])
            self.assertEqual(profile["life_record"], life)
            feedback = client.calls[1][1]["messages"][-1]["content"]
            self.assertIn("Cyclic life-detail references", feedback)
            self.assertIn("d3", feedback)
            self.assertIn("d5", feedback)
            stage = Path(tmp) / "stages" / row["id"]
            first = (stage / "life.attempt1.json").read_bytes()
            self.assertEqual(self.run_profile(row, client, tmp), profile)
            self.assertEqual(len(client.calls), 3)
            self.assertEqual((stage / "life.attempt1.json").read_bytes(), first)
        self.assertEqual(row, before)

    def test_cycle_exhaustion_is_bounded_replayable_and_never_reaches_prose(self):
        row, _, life, _, _ = fixture()
        client = CycleClient(life, correct_after=100)
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(2):
                with self.assertRaises(rp.StageValidationExhausted) as caught:
                    self.run_profile(row, client, tmp)
                record = failure_record(row["id"], caught.exception)
                self.assertEqual(record["status"], "validation_exhausted")
                self.assertEqual(record["stage"], "life")
                self.assertEqual(len(record["validation_attempts"]), 3)
            folder = Path(tmp) / "stages" / row["id"]
            self.assertEqual(len(client.calls), 3)
            self.assertFalse((folder / "life.json").exists())
            self.assertEqual(list(folder.glob("prose*")), [])
            self.assertEqual(len(list(folder.glob("life.attempt*.json"))), 3)

    def test_crash_after_valid_receipt_resumes_without_duplicate_inference(self):
        row, _, life, _, _ = fixture()
        client = CycleClient(life, correct_after=0)
        publish = rp.StageRunner._durable_json_new
        with tempfile.TemporaryDirectory() as tmp:
            def crash(path, value):
                if path.name == "life.json":
                    raise OSError("simulated checkpoint interruption")
                return publish(path, value)
            with patch.object(rp.StageRunner, "_durable_json_new", side_effect=crash):
                with self.assertRaisesRegex(OSError, "checkpoint interruption"):
                    self.run_profile(row, client, tmp)
            folder = Path(tmp) / "stages" / row["id"]
            receipt = (folder / "life.attempt1.json").read_bytes()
            self.assertFalse((folder / "life.json").exists())
            profile = self.run_profile(row, client, tmp)
            self.assertEqual(profile["life_record"], life)
            self.assertEqual([s for s, _ in client.calls], ["life", "prose"])
            self.assertEqual((folder / "life.attempt1.json").read_bytes(), receipt)

    def test_crash_between_invalid_receipt_and_retry_replays_feedback(self):
        row, _, life, _, _ = fixture()
        client = CycleClient(life)
        dispatch = rp.StageRunner._new_attempt
        with tempfile.TemporaryDirectory() as tmp:
            def crash(runner, binding, *args):
                if binding["stage"] == "life" and binding["attempt"] == 2:
                    raise OSError("pre-dispatch interruption")
                return dispatch(runner, binding, *args)
            with patch.object(rp.StageRunner, "_new_attempt", new=crash):
                with self.assertRaisesRegex(OSError, "pre-dispatch interruption"):
                    self.run_profile(row, client, tmp)
            self.assertEqual(len(client.calls), 1)
            self.run_profile(row, client, tmp)
            self.assertEqual([s for s, _ in client.calls], ["life", "life", "prose"])
            self.assertIn("Cyclic life-detail references", client.calls[1][1]["messages"][-1]["content"])

    def test_drain_after_cycle_receipt_defers_next_request_and_replays_feedback_on_resume(self):
        row, _, life, _, _ = fixture()
        client = CycleClient(life)
        client.stop_requested = lambda: len(client.calls) >= 1
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(rp.DrainRequested):
                self.run_profile(row, client, tmp)
            folder = Path(tmp) / "stages" / row["id"]
            first = (folder / "life.attempt1.json").read_bytes()
            self.assertEqual(len(client.calls), 1)
            self.assertEqual(list(folder.glob("life.*2.json")), [])
            self.assertEqual(list(folder.glob("*.failure*.json")), [])
            client.stop_requested = lambda: False
            profile = self.run_profile(row, client, tmp)
            self.assertEqual([s for s, _ in client.calls], ["life", "life", "prose"])
            self.assertIn("Cyclic life-detail references", client.calls[1][1]["messages"][-1]["content"])
            self.assertEqual((folder / "life.attempt1.json").read_bytes(), first)
            client.stop_requested = lambda: True
            self.assertEqual(self.run_profile(row, client, tmp), profile)
            self.assertEqual(len(client.calls), 3)

    def test_predispatch_drain_creates_no_budget_dispatch_failure_or_receipt(self):
        row, _, life, _, _ = fixture()
        client = CycleClient(life)
        client.stop_requested = lambda: True
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(rp.DrainRequested):
                self.run_profile(row, client, tmp)
            folder = Path(tmp) / "stages" / row["id"]
            self.assertEqual(len(client.calls), 0)
            for pattern in ("*.budget*.json", "*.dispatch*.json", "*.failure*.json", "*.attempt*.json"):
                self.assertEqual(list(folder.glob(pattern)), [])

    def test_one_exhausted_person_does_not_stop_others_or_replace_their_draws(self):
        row, _, life, _, _ = fixture()
        rows = [copy.deepcopy(row) for _ in range(2)]
        for i, item in enumerate(rows):
            item["id"] = item["base"]["uuid"] = "person" + str(i)
        clients = {rows[0]["id"]: CycleClient(life, 100), rows[1]["id"]: CycleClient(life, 1)}
        with tempfile.TemporaryDirectory() as tmp:
            outcomes = list(run_bounded(rows, lambda r: self.run_profile(r, clients[r["id"]], tmp), 2))
            result = {r["id"]: (p, error) for r, p, error in outcomes}
            self.assertIsInstance(result["person0"][1], rp.StageValidationExhausted)
            self.assertIsNone(result["person1"][1])
            self.assertEqual(result["person1"][0]["selected_components"], row["components"]["assignments"])
            self.assertEqual(len(clients["person0"].calls), 3)
            self.assertEqual([s for s, _ in clients["person1"].calls], ["life", "life", "prose"])

    def test_quality_reviewer_reads_both_lists_work_and_component_policy(self):
        row, assignments, life, _, _ = fixture()
        assignments[0]["narrative_policy"] = "Do not infer attendance from membership."
        profile = {"id": row["id"], "base": row["base"], "selected_components": assignments,
                   "life_record": life, "texts": {"persona": "Ett fullständigt testporträtt."},
                   "skills_and_expertise_list": ["Cykler utan stödhjul"],
                   "hobbies_and_interests_list": ["Teater"],
                   "work_record": {"status": "catalogue_role_mismatch", "work": None},
                   "established_work": {"status": "catalogue_role_mismatch", "work": None}}
        references = rp.reference_pack(rp.ROOT, row["base"]["age"])
        assessment = {"scores": {k: 4 for k in ("richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing")},
                      "issues": [{"severity": "minor", "category": "language",
                          "path": "/skills_and_expertise_list/0", "quote": "Cykler", "component_ids": [],
                          "life_detail_ids": [], "reason": "Verb inflection", "suggestion": "Cyklar"}],
                      "new_major_attributes": [],
                      "style_reference_comparison": {"reference_ids": [references["style_examples"][0]["id"]], "reason": "Concrete wording"},
                      "v3_substance_comparison": {"reference_id": references["v3_example"]["id"], "verdict": "mixed", "reason": "Fixture comparison"}}
        client = RecordedClient([assessment])
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.review_person(profile, tmp, client)
        self.assertEqual(result["issues"][0]["path"], "/skills_and_expertise_list/0")
        sent = json.loads(client.calls[0]["messages"][1]["content"])
        for key in ("skills_and_expertise_list", "hobbies_and_interests_list", "work_record", "established_work"):
            self.assertEqual(sent[key], profile[key])
        self.assertEqual(sent["component_narrative_policies"][assignments[0]["id"]], assignments[0]["narrative_policy"])
        self.assertEqual(len(client.calls), 1)


if __name__ == "__main__":
    unittest.main()
