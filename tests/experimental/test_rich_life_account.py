"""Experimental material contracts against fixed sources and malformed outputs."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from experiments.archive import rich_life_account as la
import rich_styleguide as sg
from rich_context import project_components
from rich_pipeline import base_context
from rich_salience import anchor_selection, passage_selection, prompt_selection
from test_rich_styleguide import fixture


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def fixed_fixture():
    row, assignments, life, anchors, _ = fixture()
    core = {k: copy.deepcopy(life[k]) for k in la.CORE_KEYS}
    return row, assignments, core, anchors, life["details"]


def notes_result(details=None):
    return {"details": details if details is not None else [
        {"id": "new_note", "text": "Hon och Erik delar på disken efter middagen.",
         "origin": "fictional_elaboration", "anchor_ids": ["r1"], "significance": "supporting"}],
        "major_attribute_additions": []}


def account_result(text="Hon och Erik delar på disken efter middagen.\n\nSedan väljer han kvällens film."):
    return {"life_account_sv": text, "major_attribute_additions": []}


class LifeAccountContractTests(unittest.TestCase):
    def test_same_user_input_and_common_rules_for_both_arms(self):
        row, assignments, core, anchors, _ = fixed_fixture()
        original = canonical((row, assignments, core, anchors))
        payload = la.life_payload(row, assignments, anchors, core)
        self.assertEqual(canonical(payload), canonical(la.life_payload(row, assignments, anchors, core)))
        self.assertEqual(payload["fixed_core"], core)
        self.assertEqual(payload["narrative_priorities"], prompt_selection(anchors))
        self.assertNotIn("arm", payload)
        self.assertNotIn("details", payload["fixed_core"])
        self.assertEqual(original, canonical((row, assignments, core, anchors)))
        common = la.life_system("notes").split("\n\nBygg först ett förråd")[0]
        self.assertTrue(la.life_system("account").startswith(common + "\n\n"))
        self.assertNotEqual(la.life_system("notes"), la.life_system("account"))
        self.assertEqual(la.ARMS, ("notes", "account"))

    def test_assembly_preserves_typed_core_and_does_not_alias(self):
        row, assignments, core, _, _ = fixed_fixture()
        raw = account_result()
        raw["major_attribute_additions"] = [{"attribute": "nytt modellantagande",
            "value": {"a": False, "b": 0, "c": 1.0, "d": None},
            "origin": "model_prior_assignment", "component_ids": [], "reason": "Fiktivt antagande."}]
        before = canonical((core, raw))
        self.assertEqual(la.validate_result(raw, row, assignments, core, "account"), [])
        life = la.assemble_life(core, raw, "account")
        for key in la.CORE_KEYS:
            if key != "major_attributes":
                self.assertEqual(canonical(life[key]), canonical(core[key]))
        self.assertEqual(canonical(life["major_attributes"][:-1]), canonical(core["major_attributes"]))
        self.assertEqual(type(life["major_attributes"][-1]["value"]["a"]), bool)
        self.assertEqual(type(life["major_attributes"][-1]["value"]["c"]), float)
        life["household"]["members"][0]["name"] = "Changed output"
        life["major_attributes"][-1]["value"]["a"] = 0
        self.assertEqual(before, canonical((core, raw)))

    def test_raw_core_overrides_and_cross_arm_material_are_rejected(self):
        row, assignments, core, _, _ = fixed_fixture()
        for arm, raw, extra in (("account", account_result(), {"household": core["household"]}),
                                ("notes", notes_result(), {"preferred_name": "Annan"}),
                                ("account", account_result(), {"details": []}),
                                ("notes", notes_result(), {"life_account_sv": "Annan text"})):
            with self.subTest(arm=arm, extra=list(extra)):
                raw.update(extra)
                self.assertTrue(la.validate_result(raw, row, assignments, core, arm))
                with self.assertRaises(ValueError):
                    la.assemble_life(core, raw, arm)

    def test_new_ledger_values_cannot_claim_empirical_origin_or_replace_ids(self):
        row, assignments, core, _, _ = fixed_fixture()
        good = {"attribute": "ny historik", "value": "ett nytt förenligt antagande",
                "origin": "model_prior_assignment", "component_ids": [], "reason": "Fiktion."}
        for change in ({"origin": "empirical_assignment"}, {"origin": "derived"},
                       {"origin": "model_plausibility_edit"}, {"attribute": "household"},
                       {"attribute": core["major_attributes"][0]["attribute"]},
                       {"attribute": "base:age"}, {"attribute": assignments[0]["id"]},
                       {"component_ids": ["invented-source"]}, {"component_ids": None},
                       {"reason": ""}):
            with self.subTest(change=change):
                raw = account_result()
                raw["major_attribute_additions"] = [{**good, **change}]
                self.assertTrue(la.validate_result(raw, row, assignments, core, "account"))

    def test_linked_family_error_rejects_both_arms_without_repairing_core(self):
        row, assignments, core, _, _ = fixed_fixture()
        core["timeline"][0]["age"] = 5  # Parent 42 / child 12 implies birth at about 30.
        before = canonical(core)
        for arm, raw in (("notes", notes_result()), ("account", account_result())):
            errors = la.validate_result(raw, row, assignments, core, arm)
            self.assertTrue(any("birth age conflicts" in e for e in errors), errors)
        self.assertEqual(before, canonical(core))

    def test_free_text_truth_and_richness_are_not_claimed_validated(self):
        row, assignments, core, _, _ = fixed_fixture()
        # These are unacceptable as final portraits but intentionally outside
        # typed-core validation: no semantic judge or minimum account length.
        for text in ("Kort.", "Hon har fem barn trots att den fasta familjen anger något annat."):
            self.assertEqual(la.validate_result(account_result(text), row, assignments, core, "account"), [])
        for text in ("", "  ", None, ["text"]):
            self.assertTrue(la.validate_result(account_result(text), row, assignments, core, "account"))

    def test_invalid_shapes_return_validation_errors(self):
        row, assignments, core, _, _ = fixed_fixture()
        for raw in (None, [], {}, {"life_account_sv": "text", "major_attribute_additions": None},
                    {"life_account_sv": "text", "major_attribute_additions": [None]},
                    {"life_account_sv": float("nan"), "major_attribute_additions": []}):
            with self.subTest(raw=repr(raw)):
                self.assertTrue(la.validate_result(raw, row, assignments, core, "account"))
        for key, value in (("household", None), ("timeline", None), ("major_attributes", None)):
            broken = {**core, key: value}
            self.assertTrue(la.validate_result(account_result(), row, assignments, broken, "account"))

    def test_notes_reuse_origin_anchor_and_annotation_validation(self):
        row, assignments, core, _, _ = fixed_fixture()
        self.assertEqual(la.validate_result(notes_result(), row, assignments, core, "notes"), [])
        for changes in ({"origin": "derived", "anchor_ids": []},
                        {"anchor_ids": ["unknown"]}, {"anchor_ids": ["new_note"]},
                        {"entrypoint_candidate": "yes"}, {"text": "etikett"}):
            raw = notes_result()
            raw["details"][0].update(changes)
            self.assertTrue(la.validate_result(raw, row, assignments, core, "notes"))

    def test_notes_selection_matches_existing_method_exactly(self):
        row, assignments, core, anchors, details = fixed_fixture()
        life = la.assemble_life(core, notes_result(details), "notes")
        expected_plan = passage_selection(row["id"], life, anchors, variant_seed=7)
        expected = sg.build_payload(row["base"], assignments, life, anchors, expected_plan, precise=True)
        actual, plan = la.writer_payload(row, assignments, life, anchors, "notes", narrative_seed=7)
        self.assertEqual(canonical(plan), canonical(expected_plan))
        self.assertEqual(canonical(actual), canonical(expected))

    def test_whole_account_is_editable_exact_text_not_fixed_or_ranked(self):
        row, assignments, core, anchors, _ = fixed_fixture()
        raw = account_result("  Hon dröjer kvar i köket.\n\nErik ropar från hallen.  ")
        life = la.assemble_life(core, raw, "account")
        before = canonical((life, anchors))
        payload, metadata = la.writer_payload(row, assignments, life, anchors, "account", narrative_seed=7)
        self.assertEqual(len(payload["berattelsematerial"]), 1)
        material = payload["berattelsematerial"][0]
        self.assertEqual(material["text"], raw["life_account_sv"])
        self.assertNotIn("life_account_sv", payload["givna_forhallanden"]["liv"])
        self.assertEqual(canonical(payload["givna_forhallanden"]["liv"]), canonical(core))
        for key in ("anchor_ids", "detail_ids", "significance", "prioriterad"):
            self.assertNotIn(key, material)
        self.assertFalse(metadata["passage_selection_applied"])
        for key in ("candidates", "selected", "diagnostics"):
            self.assertNotIn(key, metadata)
        self.assertEqual(metadata["priority_coverage"], "not_assessed")
        self.assertEqual(payload["prioriterade_uppgifter"], prompt_selection(anchors))
        self.assertEqual(before, canonical((life, anchors)))

    def test_arms_share_full_statistics_fixed_context_and_priorities(self):
        row, assignments, core, anchors, _ = fixed_fixture()
        payloads = []
        for arm, raw in (("notes", notes_result()), ("account", account_result())):
            life = la.assemble_life(core, raw, arm)
            payload, _ = la.writer_payload(row, assignments, life, anchors, arm, narrative_seed=7)
            payload.pop("berattelsematerial")
            payloads.append(payload)
        self.assertEqual(canonical(payloads[0]), canonical(payloads[1]))
        projected = project_components(assignments, 2025, precise=True)
        frame = payloads[0]["statistiska_ramar"]
        actual = {x["id"]: x for x in frame["innehall"] + frame["endast_kontroll"]}
        self.assertEqual(canonical(actual), canonical({x["id"]: x for x in projected["items"]}))

    def test_invalid_arm_seed_person_or_account_in_ledger_fails(self):
        row, assignments, core, anchors, _ = fixed_fixture()
        life = la.assemble_life(core, account_result(), "account")
        with self.assertRaises(ValueError):
            la.life_system("other")
        for seed in (0, True):
            with self.assertRaises(ValueError):
                la.writer_payload(row, assignments, life, anchors, "account", narrative_seed=seed)
        wrong = {**anchors, "person_id": "another-person"}
        with self.assertRaises(ValueError):
            la.life_payload(row, assignments, wrong, core)
        with self.assertRaises(ValueError):
            la.writer_payload(row, assignments, {**life, "details": []}, anchors, "account", narrative_seed=7)
        with self.assertRaises(ValueError):
            la.life_payload(row, assignments, anchors, {**core, "life_account_sv": "old draft"})


class FrozenFourCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "research/rich_personas/methods/continuous_life_cores.json"
        if not path.exists():
            raise unittest.SkipTest("Local frozen development cohort is not distributed with this checkout")
        cls.document = json.loads(path.read_text())
        cls.cases = cls.document["cases"]
        if hashlib.sha256(canonical(cls.cases).encode()).hexdigest() != cls.document["cases_sha256"]:
            raise AssertionError("Fixed cohort content no longer matches its frozen cases hash")

    def test_declared_four_cases_have_valid_shared_core_and_context(self):
        self.assertEqual([c["row"]["base"]["name"] for c in self.cases],
                         ["Martin De Geer", "Yvonne Grufman", "Asha Persson", "Fredrik Pettersson"])
        for case in self.cases:
            with self.subTest(person=case["id"]):
                assignments = case["source_profile"]["selected_components"]
                before = canonical(case)
                payload = la.life_payload(case["row"], assignments, case["anchors"],
                                          case["core"], case["established_work"])
                self.assertEqual(payload["fixed_core"], case["core"])
                self.assertEqual(payload["base"], base_context(case["row"]["base"], precise=True))
                self.assertEqual(payload["established_work"], case["established_work"])
                self.assertEqual(before, canonical(case))

    def test_both_writer_roles_preserve_real_source_values_work_and_archive_entrypoint(self):
        for case in self.cases:
            with self.subTest(person=case["id"]):
                assignments = case["source_profile"]["selected_components"]
                before = canonical(case)
                # This test builds new material under today's selector. Keep the
                # historical plan untouched; never relabel old decisions as new.
                anchors = anchor_selection(case["row"], assignments,
                                           variant_seed=case["anchors"]["variant_seed"])
                source_notes = case["source_profile"]["life_record"]["details"]
                for arm, raw in (("notes", notes_result(source_notes)), ("account", account_result())):
                    life = la.assemble_life(case["core"], raw, arm)
                    payload, _ = la.writer_payload(case["row"], assignments, life, anchors, arm,
                        narrative_seed=case["anchors"]["variant_seed"],
                        established_work=case["established_work"], entrypoint=case["source_profile"]["entrypoint_plan"])
                    self.assertEqual(canonical(payload["givna_forhallanden"]["liv"]), canonical(case["core"]))
                    self.assertEqual(canonical(payload["givna_forhallanden"]["etablerat_arbete"]),
                                     canonical(case["established_work"]))
                    plan = case["source_profile"]["entrypoint_plan"]
                    selected = plan["selected"]
                    opening = payload["redaktionell_ingang"]
                    self.assertNotIn("detalj_id", opening)
                    if selected:
                        self.assertEqual(opening["stoff"], selected["text"])
                        self.assertEqual(opening["arkiverat_ursprung"]["source_detail_id"], selected["detail_id"])
                    self.assertEqual(opening["arkiverat_ursprung"]["source_life_sha256"], plan["life_sha256"])
                    frame = payload["statistiska_ramar"]
                    actual = {x["id"]: x for x in frame["innehall"] + frame["endast_kontroll"]}
                    expected = project_components(assignments, case["row"]["base"]["grounded_dossier"]["population_reference_year"], precise=True)
                    self.assertEqual(canonical(actual), canonical({x["id"]: x for x in expected["items"]}))
                self.assertEqual(canonical(case), before)

    def test_real_health_child_and_education_meanings_survive(self):
        by_name = {c["row"]["base"]["name"]: c for c in self.cases}
        fredrik = by_name["Fredrik Pettersson"]
        payload = la.life_payload(fredrik["row"], fredrik["source_profile"]["selected_components"],
                                  fredrik["anchors"], fredrik["core"], fredrik["established_work"])
        self.assertTrue(any("Obesitas" in item["indicator"] and item["value"] is True
                            for item in payload["base"]["health_observations"]))
        self.assertTrue(any(m["age"] == 8 and m["registered_own_child"] is True and m["co_resident"] is False
                            for m in payload["fixed_core"]["household"]["members"]))
        martin = by_name["Martin De Geer"]
        self.assertIn("kortare än 9 år", martin["row"]["base"]["education_level"])
        self.assertTrue(any(m["name"] == "Leo" and m["registered_own_child"] is False
                            and m["household_child_position"] is True
                            for m in martin["core"]["household"]["members"]))

    def test_writer_system_and_budget_remain_user_preferred_v1(self):
        expected = (ROOT / "research/rich_personas/methods/writer_styleguide_sv_v1.txt").read_text().strip()
        self.assertEqual(sg.SYSTEM, expected)
        self.assertEqual(hashlib.sha256(sg.SYSTEM.encode()).hexdigest(), sg.PROMPT_SHA256)
        self.assertEqual((sg.MAX_TOKENS, sg.TEMPERATURE), (8192, 0.7))


if __name__ == "__main__":
    unittest.main()
