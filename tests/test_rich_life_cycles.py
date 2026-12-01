"""Reject circular life support inside validation, before passage selection."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from test_rich_styleguide import fixture
import rich_pipeline as rp
from rich_salience import passage_selection


class LifeCycleTests(unittest.TestCase):
    def setUp(self):
        self.row, self.assignments, self.life, self.anchors, _ = fixture()
        self.details = {detail["id"]: detail for detail in self.life["details"]}

    def errors(self, life=None):
        return rp.validate_life(self.life if life is None else life,
            self.row, self.assignments, schema_version=rp.LIFE_SCHEMA_VERSION)

    def test_two_node_cycle_is_rejected_without_mutating_life(self):
        self.details["d3"]["anchor_ids"] = ["d5"]
        self.details["d5"]["anchor_ids"] = ["d3"]
        before = copy.deepcopy(self.life)
        errors = self.errors()
        self.assertTrue(any("Cyclic life-detail references" in e and
                            "d3" in e and "d5" in e for e in errors), errors)
        self.assertEqual(self.life, before)
        with self.assertRaisesRegex(ValueError, "Cyclic life-detail references"):
            passage_selection(self.row["id"], self.life, self.anchors)

    def test_longer_cycle_is_rejected_after_an_unrelated_valid_branch(self):
        self.details["d3"]["anchor_ids"] = ["d2"]
        for source, target in (("d4", "d5"), ("d5", "d6"), ("d6", "d7"), ("d7", "d4")):
            self.details[source]["anchor_ids"] = [target]
        errors = self.errors()
        self.assertTrue(any("Cyclic life-detail references" in e and
                            all(ident in e for ident in ("d4", "d5", "d6", "d7"))
                            for e in errors), errors)

    def test_valid_chain_keeps_transitive_detail_support(self):
        self.details["d3"]["anchor_ids"] = ["d4"]
        self.details["d4"]["anchor_ids"] = ["d2"]
        self.assertEqual(self.errors(), [])
        plan = passage_selection(self.row["id"], self.life, self.anchors)
        candidate = next(c for c in plan["candidates"] if c["id"] == "detail:d3")
        self.assertEqual(candidate["dependency_detail_ids"], ["d2", "d4"])

    def test_valid_diamond_can_reuse_a_shared_detail(self):
        self.details["d3"]["anchor_ids"] = ["d4", "d5"]
        self.details["d4"]["anchor_ids"] = ["d2"]
        self.details["d5"]["anchor_ids"] = ["d2"]
        before = copy.deepcopy(self.life)
        self.assertEqual(self.errors(), [])
        plan = passage_selection(self.row["id"], self.life, self.anchors)
        candidate = next(c for c in plan["candidates"] if c["id"] == "detail:d3")
        self.assertEqual(candidate["dependency_detail_ids"], ["d2", "d4", "d5"])
        self.assertEqual(self.life, before)

    def test_prefixed_detail_cycle_matches_selector_without_relaxing_unknown_ids(self):
        self.details["d3"]["anchor_ids"] = ["d:d5"]
        self.details["d5"]["anchor_ids"] = ["d3"]
        errors = self.errors()
        self.assertTrue(any("Cyclic life-detail references" in e for e in errors), errors)
        # The prefix is understood by passage selection; this change does not
        # broaden the life schema's pre-existing allowed anchor spellings.
        self.assertTrue(any("unknown anchors ['d:d5']" in e for e in errors), errors)
        with self.assertRaisesRegex(ValueError, "Cyclic life-detail references"):
            passage_selection(self.row["id"], self.life, self.anchors)

    def test_existing_self_unknown_and_malformed_anchor_errors_remain(self):
        for anchors, expected in ((["d3"], "cannot support itself"),
                                  (["d999"], "unknown anchors ['d999']"),
                                  ("d2", "anchor_ids must be an array"),
                                  ([3], "anchor_ids must be an array")):
            with self.subTest(anchors=anchors):
                self.details["d3"]["anchor_ids"] = anchors
                self.assertTrue(any(expected in e for e in self.errors()))

    def test_stage_runner_retries_cycle_and_preserves_original_response(self):
        corrected = copy.deepcopy(self.life)
        self.details["d3"]["anchor_ids"] = ["d5"]
        self.details["d5"]["anchor_ids"] = ["d3"]
        responses = [copy.deepcopy(self.life), corrected]

        class OfflineClient:
            model = "offline-life-cycle-test"

            def __init__(self):
                self.requests = []

            def chat(self, messages, **options):
                request = {"model": self.model, "messages": copy.deepcopy(messages),
                           **options, "stream": False}
                self.requests.append(request)
                return {"text": json.dumps(responses[len(self.requests) - 1], ensure_ascii=False),
                        "request": request, "model": self.model}

        client = OfflineClient()
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.StageRunner(tmp, client).run(self.row["id"], "life", "offline test",
                {"base": self.row["base"]}, self.errors, max_attempts=2)
            folder = Path(tmp) / "stages" / self.row["id"]
            stage = json.loads((folder / "life.json").read_text())
            original = json.loads((folder / "life.attempt1.json").read_text())
            self.assertEqual(result, corrected)
            self.assertEqual(original["receipt"]["text"], json.dumps(responses[0], ensure_ascii=False))
            self.assertTrue(any("Cyclic life-detail references" in e
                                for e in stage["validation_attempts"][0]["errors"]))
            self.assertEqual(stage["validation_attempts"][1], {"attempt": 2, "errors": []})
            self.assertIn("Cyclic life-detail references", client.requests[1]["messages"][-1]["content"])
            # The accepted result now reaches passage selection normally.
            passage_selection(self.row["id"], result, self.anchors)
        self.assertEqual(len(client.requests), 2)


if __name__ == "__main__":
    unittest.main()
