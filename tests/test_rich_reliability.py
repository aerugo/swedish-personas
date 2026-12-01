"""Actual provenance/editor regressions, terminal receipts and historical defaults."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_pipeline as rp
import rich_generate as cli
import rich_styleguide as sg
import rich_work as rw
from rich_believability import SYSTEM as CLASSIFIER_SYSTEM
from rich_reliability import (REFERENCE_POLICY, EDITOR_POLICY, FixedBaseConflict,
                              empirical_origin_errors, fixed_base_conflict)
from test_rich_styleguide import fixture, raw_prose

FAMILY_RUN = ROOT / "artifacts/rich/gemma_family23_check"
ROBIN = "deb8a3d9d1e218e2903a58faac7b08dc"
ELLEN = "5e6796c4314fd859f227f284093c52db"


class ReliabilityClient:
    model = "offline-reliability-test"
    url = "offline://reliability-test"

    def __init__(self, *, editor_results=(), lives=(), score=1):
        self.editor_results = list(editor_results)
        self.lives = list(lives)
        self.score, self.calls = score, []

    def chat(self, messages, **options):
        system = messages[0]["content"]
        if system == CLASSIFIER_SYSTEM:
            stage, result = "believability", {"score": self.score}
        elif system == rp.editor_system(report_fixed_conflicts=True):
            stage, result = "editor", self.editor_results.pop(0)
        elif system.startswith("Du bygger ett rikt livsunderlag"):
            stage, result = "life", self.lives.pop(0)
        elif system == sg.SYSTEM:
            stage, result = "prose", raw_prose()
        else:
            raise AssertionError("Unexpected work, judge, repair or writer stage")
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append((stage, request))
        return {"text": result if isinstance(result, str) else json.dumps(result, ensure_ascii=False),
                "request": request, "model": self.model, "endpoint": self.url}


class ReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.robin = json.loads((FAMILY_RUN / "profiles" / (ROBIN + ".json")).read_text())
        rows = json.loads((FAMILY_RUN / "sampled.json").read_text())
        cls.robin_row = next(r for r in rows if r["id"] == ROBIN)
        cls.ellen_row = next(r for r in rows if r["id"] == ELLEN)
        cls.ellen_receipts = [json.loads((FAMILY_RUN / "stages" / ELLEN /
                                       f"editor.attempt{i}.json").read_text()) for i in (1, 2, 3)]

    def test_historical_prompts_and_full_editor_payload_remain_exact(self):
        old_life = json.loads((FAMILY_RUN / "stages" / ROBIN / "life.budget1.json").read_text())["request"]
        self.assertEqual(rp.life_system(editorial_material=True, work_before_life=True,
                                       explicit_timeline=True), old_life["messages"][0]["content"])
        old_editor = json.loads((FAMILY_RUN / "stages" / ELLEN / "editor.budget1.json").read_text())["request"]
        self.assertEqual(rp.editor_system(), old_editor["messages"][0]["content"])
        self.assertEqual(rp.editor_payload(self.ellen_row["base"], self.ellen_row["components"]["assignments"]),
                         json.loads(old_editor["messages"][1]["content"]))
        new_life = rp.life_system(editorial_material=True, work_before_life=True,
                                  explicit_timeline=True, reliable_references=True)
        self.assertNotIn("base:-id", new_life)
        self.assertIn("base:background", new_life)
        self.assertIn("base:kommun", new_life)
        self.assertIn("fictional_elaboration", new_life)
        self.assertEqual(rp.LIFE_SYSTEM.count("base:-id"), 2)

    def test_new_contract_is_versioned_without_relabeling_old_contract(self):
        new = rp.generation_contract(sg.STYLE, editorial_material=True)
        old = rp.generation_contract(sg.STYLE, editorial_material=True,
                                     recipe="rich-swedish-development-0.23")
        self.assertEqual(new["life_references"], REFERENCE_POLICY)
        self.assertEqual(new["editor_policy"], EDITOR_POLICY)
        self.assertEqual(new["life_validation"], rp.LIFE_VALIDATION_VERSION)
        self.assertNotIn("life_references", old)
        self.assertNotIn("editor_policy", old)
        self.assertEqual(old["life_validation"], "context-references-timeline-0.2")
        self.assertEqual(new["writer_contract"], old["writer_contract"])

    def test_actual_robin_old_acceptance_new_origin_error_without_fact_mutation(self):
        p = self.robin
        before = copy.deepcopy(p)
        args = dict(schema_version=p["life_schema_version"], context_references=True,
                    require_timeline_shape=True)
        self.assertEqual(rp.validate_life(p["life_record"], p, p["selected_components"], **args), [])
        errors = rp.validate_life(p["life_record"], p, p["selected_components"],
                                  require_source_origins=True, **args)
        self.assertEqual(len(errors), 1)
        self.assertIn("child_registered_family_type", errors[0])
        self.assertIn("model_prior_assignment", errors[0])
        self.assertEqual(p, before)

    def test_actual_bad_base_anchor_is_not_silently_repaired(self):
        ident = "9a6d5a5b0ca0b63a72a004fccdac1211"
        run = ROOT / "artifacts/rich/gemma_child_health22_check"
        profile = json.loads((run / "profiles" / (ident + ".json")).read_text())
        saved = json.loads((run / "stages" / ident / "life.attempt1.json").read_text())
        first = rp.parse_json(saved["receipt"]["text"])
        before = copy.deepcopy(first)
        errors = rp.validate_life(first, profile, profile["selected_components"],
            schema_version=profile["life_schema_version"], context_references=True,
            require_timeline_shape=True, require_source_origins=True)
        self.assertTrue(any("base:-id" in e and "unknown" in e for e in errors))
        self.assertEqual(first, before)

    def test_mixed_support_is_conservative_not_a_ban_on_fiction(self):
        inputs = [{"id": "observed", "origin": "empirical_assignment"},
                  {"id": "modeled", "origin": "model_prior_assignment"}]
        item = {"attribute": "fact", "origin": "empirical_assignment", "component_ids": ["observed"]}
        self.assertEqual(empirical_origin_errors({"major_attributes": [item]}, inputs), [])
        item["component_ids"].append("modeled")
        self.assertEqual(len(empirical_origin_errors({"major_attributes": [item]}, inputs)), 1)
        for origin in ("model_prior_assignment", "derived", "model_plausibility_edit"):
            item["origin"] = origin
            self.assertEqual(empirical_origin_errors({"major_attributes": [item]}, inputs), [])
        row, selected, life, _, _ = fixture()
        life["details"].append({"id": "ordinary", "text": "Hon tappar vanten och går tillbaka för att leta.",
                                "origin": "fictional_elaboration", "anchor_ids": []})
        self.assertEqual(rp.validate_life(life, row, selected, schema_version=rp.LIFE_SCHEMA_VERSION,
                                        require_source_origins=True), [])

    def test_known_base_edits_and_explicit_declarations_only_are_terminal(self):
        base, assignments = rp.base_context(self.ellen_row["base"]), self.ellen_row["components"]["assignments"]
        for saved in self.ellen_receipts:
            proposal = rp.parse_json(saved["receipt"]["text"])
            result = fixed_base_conflict(proposal, base, assignments)
            self.assertEqual(result["assessment_type"], "model_judgment_not_fact")
            self.assertFalse(result["original_facts_changed"])
            self.assertTrue(all(c["ids"][0] in {"base:occupation", "base:occupation_code"}
                                for c in result["conflicts"]))
        declared = {"edits": [], "unresolved_fixed_conflicts": [
            {"ids": ["base:age", "base:occupation"], "reason": "Model disagreement only"}]}
        self.assertIsNotNone(fixed_base_conflict(declared, base, assignments))
        self.assertIsNone(fixed_base_conflict({"edits": [{"id": "unknown_component"}]}, base, assignments))
        with self.assertRaisesRegex(ValueError, "existing base"):
            fixed_base_conflict({"unresolved_fixed_conflicts": [
                {"ids": ["base:unknown"], "reason": "bad reference"}]}, base, assignments)

    def test_actual_ellen_full_pipeline_stops_after_one_editor_and_never_redispatches(self):
        row = copy.deepcopy(self.ellen_row)
        before = copy.deepcopy(row)
        text = self.ellen_receipts[0]["receipt"]["text"]
        client = ReliabilityClient(editor_results=[text])
        assets = rw.load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(2):
                with self.assertRaises(FixedBaseConflict) as caught:
                    rp.run_person(row, tmp, client, writer_style=sg.STYLE, work_assets=assets,
                                  life_material="concrete-notes")
                failure = cli.failure_record(ELLEN, caught.exception)
                self.assertEqual(failure["status"], "unresolved_fixed_base_conflict")
                self.assertEqual(failure["assessment_type"], "model_judgment_not_fact")
            self.assertEqual([s for s, _ in client.calls], ["believability", "editor"])
            folder = Path(tmp) / "stages" / ELLEN
            self.assertFalse((folder / "editor.json").exists())
            for stage in ("editor.attempt2", "candidates", "work_record", "life", "prose"):
                self.assertFalse((folder / (stage + ".json")).exists())
            raw = json.loads((folder / "editor.attempt1.json").read_text())
            self.assertEqual(raw["receipt"]["text"], text)
            diagnostic = json.loads((folder / "editor_conflict.json").read_text())
            self.assertEqual(diagnostic["base_sha256"], rp.digest(rp.base_context(row["base"])))
            self.assertEqual(diagnostic["initial_components_sha256"], rp.digest(row["components"]["assignments"]))
            self.assertEqual(diagnostic["proposal_sha256"], rp.digest(rp.parse_json(text)))
            diagnostic["original_facts_changed"] = True
            rp.write_json(folder / "editor_conflict.json", diagnostic)
            with self.assertRaisesRegex(RuntimeError, "Preserved editor conflict changed"):
                rp.run_person(row, tmp, client, writer_style=sg.STYLE, work_assets=assets,
                              life_material="concrete-notes")
            self.assertEqual(len(client.calls), 2)
        self.assertEqual(row, before)

    def test_noop_unusual_and_permitted_component_edit_still_reach_writer(self):
        for edit in (False, True):
            with self.subTest(edit=edit), tempfile.TemporaryDirectory() as tmp:
                row, selected, life, _, _ = fixture()
                for assignment in selected:
                    assignment["distribution"] = {"states": [copy.deepcopy(assignment["value"])]}
                selected[0]["distribution"] = {"probabilities": {"yes": .3, "no": .7}}
                proposal = {"classification": "unusual_credible", "reason": "Unusual remains credible",
                            "edits": [], "retained_unusual": [], "unresolved_fixed_conflicts": []}
                if edit:
                    proposal["edits"] = [{"id": "church_of_sweden_membership", "value": "yes",
                                          "reason": "Explicit model judgment", "basis": "model_judgment"}]
                    life["details"][0]["text"] = "Hon är medlem i Svenska kyrkan sedan tidigare."
                before = copy.deepcopy(row)
                client = ReliabilityClient(editor_results=[proposal], lives=[life])
                profile = rp.run_person(row, tmp, client, writer_style=sg.STYLE)
                self.assertEqual([s for s, _ in client.calls], ["believability", "editor", "life", "prose"])
                self.assertEqual(profile["selected_components"][0]["value"], "yes" if edit else "no")
                if edit:
                    self.assertEqual(profile["selected_components"][0]["source_assigned_value"], "no")
                    self.assertEqual(profile["selected_components"][0]["origin"], "model_plausibility_edit")
                self.assertEqual(row, before)
                self.assertEqual(client.calls[-1][1]["messages"][0]["content"], sg.SYSTEM)
                self.assertEqual(client.calls[-1][1]["max_tokens"], 8192)

    def test_actual_robin_origin_retry_retains_all_details_and_original_v1_writer(self):
        initial = copy.deepcopy(self.robin["life_record"])
        corrected = copy.deepcopy(initial)
        corrected["major_attributes"][0]["origin"] = "model_prior_assignment"
        client = ReliabilityClient(lives=[initial, corrected])
        before = copy.deepcopy(self.robin_row)
        with tempfile.TemporaryDirectory() as tmp:
            profile = rp.run_person(self.robin_row, tmp, client, editor=False,
                                   writer_style=sg.STYLE, life_material="concrete-notes")
            self.assertEqual([s for s, _ in client.calls], ["life", "life", "prose"])
            self.assertEqual(profile["life_record"], corrected)
            self.assertEqual(profile["life_record"]["details"], initial["details"])
            self.assertEqual(profile["life_record"]["household"], initial["household"])
            self.assertEqual(profile["base"], self.robin_row["base"])
            folder = Path(tmp) / "stages" / ROBIN
            raw = json.loads((folder / "life.attempt1.json").read_text())["receipt"]
            self.assertEqual(rp.parse_json(raw["text"]), initial)
            final = json.loads((folder / "life.json").read_text())
            self.assertIn("child_registered_family_type", final["validation_attempts"][0]["errors"][0])
            self.assertEqual(final["validation_attempts"][1]["errors"], [])
            self.assertEqual([request["max_tokens"] for _, request in client.calls], [8192] * 3)
            self.assertEqual(client.calls[-1][1]["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual(self.robin_row, before)

    def test_malformed_declaration_keeps_normal_schema_retry(self):
        row, selected, life, _, _ = fixture()
        for assignment in selected:
            assignment["distribution"] = {"states": [copy.deepcopy(assignment["value"])]}
        valid = {"classification": "unusual_credible", "reason": "No fixed conflict",
                 "edits": [], "retained_unusual": [], "unresolved_fixed_conflicts": []}
        invalid = {**valid, "unresolved_fixed_conflicts": {}}
        client = ReliabilityClient(editor_results=[invalid, valid], lives=[life])
        with tempfile.TemporaryDirectory() as tmp:
            rp.run_person(row, tmp, client, writer_style=sg.STYLE)
            self.assertEqual([s for s, _ in client.calls], ["believability", "editor", "editor", "life", "prose"])
            folder = Path(tmp) / "stages" / row["id"]
            self.assertFalse((folder / "editor_conflict.json").exists())
            saved = json.loads((folder / "editor.json").read_text())
            self.assertEqual(saved["validation_attempts"][0]["errors"], ["unresolved_fixed_conflicts must be an array"])

    def test_policy_changes_cannot_reuse_same_stage_signature(self):
        client = ReliabilityClient(lives=[{"ok": True}])
        with tempfile.TemporaryDirectory() as tmp:
            runner = rp.StageRunner(tmp, client)
            runner.run("policy-test", "life", rp.LIFE_SYSTEM, {}, lambda _: [], validation_policy="a")
            with self.assertRaisesRegex(ValueError, "Stage inputs changed"):
                runner.run("policy-test", "life", rp.LIFE_SYSTEM, {}, lambda _: [], validation_policy="b")
            self.assertEqual(len(client.calls), 1)


if __name__ == "__main__":
    unittest.main()
