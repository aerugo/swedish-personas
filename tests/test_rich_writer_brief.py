"""Boundary tests for a writer-only projection, not tests of prose quality."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_writer_brief as brief
import rich_styleguide as guide
from test_rich_styleguide import fixture


def full_payload():
    row, assignments, life, anchors, passages = fixture()
    return guide.build_payload(row["base"], assignments, life, anchors, passages)


class CanonicalBriefTests(unittest.TestCase):
    def test_every_source_field_rule_and_partition_survives(self):
        full = full_payload()
        unknown = next(i for i in full["statistiska_ramar"]["innehall"] if i["id"] == "unreviewed_measure")
        unknown.update(value={"count": 0, "current": False, "past": None},
                       future_meaning={"eligible_population": [12, 15], "denominator": "households"},
                       source_reference_periods=["2024", "2025"])
        result = brief.build_brief(full)
        self.assertEqual(result["statistiska_ramar"], full["statistiska_ramar"])
        self.assertEqual(brief.expand_statistics(result), full["statistiska_ramar"])
        self.assertEqual(result["givna_forhallanden"], full["givna_forhallanden"])
        self.assertIn("tidsperiod", json.dumps(result["statistiska_ramar"], ensure_ascii=False))
        self.assertIn("reference_period", unknown)

    def test_all_eligible_drafts_remain_in_order_with_origins_links_and_selection(self):
        full = full_payload()
        result = brief.build_brief(full)
        self.assertEqual([d["id"] for d in result["berattelsematerial"]],
                         [d["id"] for d in full["berattelsematerial"]])
        self.assertTrue(any(not d["prioriterad"] for d in result["berattelsematerial"]))
        for before, after in zip(full["berattelsematerial"], result["berattelsematerial"]):
            self.assertEqual(after, {k: v for k, v in before.items()
                                    if k not in {"status", "significance", "entrypoint_candidate"}})
        self.assertIn("modellreferat", result["underlagets_roller"])
        self.assertIn("personlighet, motiv och vanor", result["underlagets_roller"])

    def test_fixed_model_history_family_and_work_are_not_downgraded_or_edited(self):
        full = full_payload()
        life = full["givna_forhallanden"]["liv"]
        life["major_attributes"].append({"attribute": "förlust av far", "value": "vid 9 års ålder",
            "origin": "model_prior_assignment", "component_ids": [], "reason": "Fiktiv vald historia"})
        work = {"status": "validated", "work": {"title": "Automationstekniker",
            "tasks": [{"id": "3113-03", "share": 30, "meaning": "Programmera PLC"}]}}
        full["givna_forhallanden"]["etablerat_arbete"] = work
        full["berattelsematerial"][0]["anchor_ids"].append("established_work")
        full["berattelsematerial"][0]["origin"] = "derived"
        full["berattelsematerial"][1]["anchor_ids"].append("r1")
        result = brief.build_brief(full)
        self.assertEqual(result["givna_forhallanden"], full["givna_forhallanden"])
        self.assertEqual(result["berattelsematerial"][0]["origin"], "derived")
        self.assertIn("större livshändelser", result["underlagets_roller"])

    def test_priority_text_removed_only_when_exactly_reconstructable(self):
        full = full_payload()
        full["givna_forhallanden"]["base"]["education_level"] = "förgymnasial utbildning kortare än 9 år"
        full["prioriterade_uppgifter"] = [
            {"id": "base:education_level", "anchor_ids": ["base:education_level"], "detail_ids": [],
             "content": "Utbildningsbakgrund: förgymnasial utbildning kortare än 9 år; enhet: person", "reason": "draw"},
            {"id": "new_history", "anchor_ids": [], "detail_ids": [],
             "content": "Fadern dog när hon var nio; det är vald modellhistoria.", "reason": "history"},
            {"id": "custom_interpretation", "anchor_ids": ["som_theatre_larp"], "detail_ids": [],
             "content": "Hon gick på teater med sin syster; de började efter flytten.", "reason": "story"}]
        result = brief.build_brief(full)
        self.assertNotIn("content", result["prioriterade_uppgifter"][0])
        for i in (1, 2):
            self.assertEqual(result["prioriterade_uppgifter"][i]["content"],
                             full["prioriterade_uppgifter"][i]["content"])
        self.assertEqual([p["id"] for p in result["prioriterade_uppgifter"]],
                         [p["id"] for p in full["prioriterade_uppgifter"]])
        self.assertTrue(all("reason" not in p for p in result["prioriterade_uppgifter"]))

    def test_source_scope_and_conflicting_draft_both_remain_without_automatic_repair(self):
        full = full_payload()
        item = {"id": "doctor_history", "value": "does_not_meet_measure", "origin": "empirical_assignment",
                "unit": "person", "reference_period": "past 12 months", "reference_year": 2024,
                "sv": "Ingen uppgiven depressionsdiagnos under de senaste tolv månaderna; tidigare historia är okänd."}
        full["statistiska_ramar"]["endast_kontroll"].append(item)
        draft = full["berattelsematerial"][0]
        draft.update(text="Hon har aldrig haft någon depressionsdiagnos.", anchor_ids=["doctor_history"])
        result = brief.build_brief(full)
        self.assertEqual(result["statistiska_ramar"]["endast_kontroll"][-1], item)
        self.assertEqual(result["berattelsematerial"][0]["text"], draft["text"])
        self.assertIn("företräde", result["underlagets_roller"])

    def test_entrypoint_is_a_reference_to_exact_visible_complete_text(self):
        full = full_payload()
        d = full["berattelsematerial"][0]
        full["redaktionell_ingang"] = {"fält": "Bakgrund och sammanhang", "detalj_id": d["id"],
                                      "stoff": d["text"], "instruktion": "Börja här."}
        result = brief.build_brief(full)
        self.assertEqual(result["redaktionell_ingang"], {k: v for k, v in full["redaktionell_ingang"].items() if k != "stoff"})
        full["redaktionell_ingang"]["stoff"] += " Oförankrad förändring."
        with self.assertRaisesRegex(ValueError, "Entrypoint"):
            brief.build_brief(full)

    def test_no_mutation_aliasing_sampling_or_inference(self):
        full = full_payload()
        before = copy.deepcopy(full)
        with patch("rich_salience.anchor_selection", side_effect=AssertionError("No sampling")), \
             patch("rich_salience.passage_selection", side_effect=AssertionError("No sampling")), \
             patch("rich_pipeline.StageRunner.run", side_effect=AssertionError("No inference")):
            result = brief.build_brief(full)
            self.assertEqual(result, brief.build_brief(full))
        self.assertEqual(full, before)
        result["givna_forhallanden"]["liv"]["household"]["members"][0]["age"] = 99
        result["berattelsematerial"][0]["anchor_ids"].append("new")
        recovered = brief.expand_statistics(result)
        recovered["innehall"][0]["value"] = "changed"
        self.assertNotEqual(recovered, result["statistiska_ramar"])
        self.assertEqual(full, before)

    def test_unknown_roles_or_discardable_fields_fail_closed(self):
        mutations = [lambda p: p.update(future_prompt_role="new meaning"),
                     lambda p: p["givna_forhallanden"]["liv"].update(personality="nice"),
                     lambda p: p["berattelsematerial"][0].update(future_diagnostic="may be meaningful"),
                     lambda p: p["prioriterade_uppgifter"][0].update(future_rule="do not discard"),
                     lambda p: p["berattelsematerial"][0].update(status="established fact"),
                     lambda p: p["berattelsematerial"][0].update(prioriterad=1)]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                full = full_payload(); mutation(full)
                with self.assertRaises(ValueError):
                    brief.build_brief(full)

    def test_unknown_and_ambiguous_references_do_not_get_silently_dropped(self):
        mutations = [lambda p: p["berattelsematerial"][0]["anchor_ids"].append("missing"),
                     lambda p: p["prioriterade_uppgifter"][0]["anchor_ids"].append("missing"),
                     lambda p: p["statistiska_ramar"]["innehall"].append(copy.deepcopy(p["statistiska_ramar"]["innehall"][0])),
                     lambda p: p["berattelsematerial"][0].update(id=p["statistiska_ramar"]["innehall"][0]["id"]),
                     lambda p: p["givna_forhallanden"]["liv"]["household"]["members"][0].update(id=p["berattelsematerial"][0]["id"]),
                     lambda p: p["statistiska_ramar"]["innehall"][0].update(rule_ids=["missing"])]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                full = full_payload(); mutation(full)
                with self.assertRaises(ValueError):
                    brief.build_brief(full)

    def test_unsupported_compact_statistics_version_is_rejected(self):
        result = brief.build_brief(full_payload())
        result["writer_brief_version"] = "unknown"
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            brief.expand_statistics(result)


if __name__ == "__main__":
    unittest.main()
