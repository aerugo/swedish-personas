import copy
import unittest

from experiments.archive.rich_material_questions import payload_for, select, validate_answers


class MaterialQuestionTests(unittest.TestCase):
    def setUp(self):
        self.profile = {"id": "case", "entrypoint_plan": {"selected": {"detail_id": "d0"}}}
        self.payload = {"givna_forhallanden": {"family": {"name": "A"}},
            "statistiska_ramar": {"aspects": {"volatility": 32}, "all_constraints": ["x", "y"]},
            "berattelsematerial": [{"id": "d"+str(i), "text": "Activity " + str(i),
                "origin": "fictional_elaboration", "anchor_ids": ["som_board_games"]} for i in range(7)]}
        self.payload["berattelsematerial"] += [
            {"id": "history", "text": "history", "origin": "fictional_elaboration", "anchor_ids": ["crime_recorded_lagforing_history"]},
            {"id": "source", "text": "source", "origin": "empirical_assignment", "anchor_ids": ["som_board_games"]}]

    def test_selection_preserves_constraints_and_is_order_independent(self):
        before = copy.deepcopy(self.payload)
        plan, payload = payload_for(self.profile, self.payload, 42)
        self.assertEqual(self.payload, before)
        self.assertEqual(payload["statistiska_ramar"], before["statistiska_ramar"])
        self.assertEqual(payload["givna_forhallanden"], before["givna_forhallanden"])
        self.assertTrue(2 <= len(plan["questions"]) <= 4)
        self.assertFalse({"d0", "source", "history"} & set(plan["eligible_ids"]))
        reordered = copy.deepcopy(self.payload)
        reordered["berattelsematerial"].reverse()
        self.assertEqual(plan["questions"], select(self.profile, reordered, 42)["questions"])
        plans = [select(self.profile, before, seed)["questions"] for seed in range(15)]
        self.assertGreater(len({str(p) for p in plans}), 1)

    def test_answer_contract_rejects_fact_edits_missing_or_duplicate_answers(self):
        plan = select(self.profile, self.payload, 42)
        good = {"svar": [{"id": q["id"], "text": "An ordinary action."} for q in plan["questions"]]}
        self.assertEqual(validate_answers(good, plan), [])
        for bad in ({**good, "family": []}, {"svar": good["svar"][:-1]},
                    {"svar": good["svar"] + good["svar"][:1]}, {"svar": [{"id": "history", "text": "x"}]}):
            self.assertTrue(validate_answers(bad, plan))


if __name__ == "__main__":
    unittest.main()
