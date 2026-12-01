"""Opt-in writer facts, input roles, provenance, and exact-request isolation."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import rich_generate as cli
import rich_pipeline as rp
import rich_styleguide as sg
from rich_context import project_components
from rich_salience import anchor_selection, passage_selection
from rich_writer_interface import FIELD_MAP


def fixture():
    def assignment(ident, value, period="past 12 months", **extra):
        return {"id": ident, "label_sv": ident, "value": value,
                "origin": "empirical_assignment", "source_ids": ["test-evidence"],
                "unit": "person", "reference_period": period, **extra}
    assignments = [
        assignment("church_of_sweden_membership", "no", "year-end 2025"),
        assignment("som_theatre_larp", "yearly_less_than_quarterly"),
        assignment("health_good_general_health", "meets_measure", "current self-report"),
        assignment("alcohol_use_and_screen", "weekly_screen_positive"),
        assignment("unreviewed_measure", {"nested": [1, None, "some"]},
                   source_reference_periods=["2024"], notes=["Do not broaden this unknown measure"],
                   definition={"population": "eligible group", "threshold": 2}),
    ]
    base = {"uuid": "styleguide-test", "name": "Testperson", "age": 42, "sex": "Kvinna",
            "education_level": "Eftergymnasial utbildning kortare än 3 år",
            "occupation": None, "country_of_birth": None, "background": "foreign_background",
            "grounded_dossier": {"population_reference_year": 2025, "assignments": []}}
    row = {"id": base["uuid"], "base": base, "registry_sha256": "test",
           "components": {"assignments": assignments}}
    life = {"preferred_name": "Testperson", "pronouns": "hon", "current_activity": "vardagen",
            "household": {"description": "Bor med sin son.", "members": [
                {"id": "r1", "name": "Erik", "relation": "son", "age": 12, "co_resident": True,
                 "registered_own_child": True, "household_child_position": True}]},
            "family_accounting": {"version": "rich-family-0.1", "own_children_complete": True,
                                  "resident_children_complete": True},
            "timeline": [{"age": 30, "event": "Sonen föddes.",
                          "family_event": {"type": "birth", "person_id": "r1"}}],
            "major_attributes": [{"attribute": "tidigare kyrkomedlemskap", "value": "okänd historia",
                "origin": "model_prior_assignment", "component_ids": [], "reason": "Testuppgift i liggaren"}],
            "details": [
                {"id": "d1", "text": "Hon är inte medlem i Svenska kyrkan.",
                 "anchor_ids": ["church_of_sweden_membership"], "origin": "derived", "significance": "central"},
                {"id": "d2", "text": "Hon gick på teater med sin syster under året.",
                 "anchor_ids": ["som_theatre_larp"], "origin": "fictional_elaboration", "significance": "supporting"},
            ] + [{"id": "d" + str(i), "text": "Hon och Erik lagar mat och pratar vid köksbordet.",
                  "anchor_ids": [], "origin": "fictional_elaboration", "significance": "incidental"}
                 for i in range(3, 13)]}
    anchors = anchor_selection(row, assignments, variant_seed=7)
    passages = passage_selection(row["id"], life, anchors, variant_seed=7)
    return row, assignments, life, anchors, passages


def raw_prose():
    return {"texter": {label: "Hon lagar ofta middag med Erik och de pratar om dagen vid köksbordet."
                        for label in FIELD_MAP}, "kunskaper": ["Laga mat"], "intressen": ["Teater"]}


class WriterClient:
    model = "offline-writer-test"
    url = "offline://test"

    def __init__(self, life=None):
        self.calls, self.life = [], life

    def chat(self, messages, **options):
        system = messages[0]["content"]
        if system == rp.life_system(explicit_timeline=True, reliable_references=True) and self.life is not None:
            result = self.life
        elif system in (sg.SYSTEM, sg.SYSTEM_V3, rp.WRITER_SYSTEM):
            result = raw_prose()
        else:
            raise AssertionError("Unexpected classifier, editor, or extra stage")
        request = {"model": self.model, "messages": copy.deepcopy(messages), **options}
        self.calls.append(request)
        return {"text": json.dumps(result, ensure_ascii=False), "request": request,
                "model": self.model, "endpoint": self.url}


class StyleguidePayloadTests(unittest.TestCase):
    def test_frozen_prompt_is_exact_successful_diagnostic_prompt(self):
        expected = (ROOT / "research/rich_personas/methods/writer_styleguide_sv_v1.txt").read_text().strip()
        self.assertEqual(sg.SYSTEM, expected)
        self.assertEqual(hashlib.sha256(sg.SYSTEM.encode()).hexdigest(), sg.PROMPT_SHA256)
        self.assertEqual(sg.contract()["max_tokens"], 8192)

    def test_v3_is_separately_versioned_and_frozen(self):
        expected = (ROOT / "research/rich_personas/methods/writer_styleguide_sv_v3.txt").read_text().strip()
        self.assertEqual(sg.system_prompt(sg.STYLE_V3), expected)
        self.assertNotEqual(sg.contract()["prompt_sha256"], sg.contract(sg.STYLE_V3)["prompt_sha256"])
        self.assertEqual(sg.contract()["payload_version"], sg.contract(sg.STYLE_V3)["payload_version"])
        with self.assertRaisesRegex(ValueError, "Unsupported writer style"):
            sg.contract("unregistered")

    def test_measurement_categories_windows_and_unknown_provenance_are_preserved(self):
        row, assignments, life, anchors, passages = fixture()
        payload = sg.build_payload(row["base"], assignments, life, anchors, passages)
        constraints = payload["statistiska_ramar"]
        expected = project_components(assignments, 2025)
        by_id = {i["id"]: i for i in constraints["innehall"] + constraints["endast_kontroll"]}
        self.assertEqual(by_id, {i["id"]: i for i in expected["items"]})
        for key in ("version", "global_rules", "shared_rules", "persona_reference_year"):
            self.assertEqual(constraints[key], expected[key])
        for original in assignments:
            for key in ("id", "value", "unit", "origin", "reference_period"):
                self.assertEqual(by_id[original["id"]][key], original[key])
        unknown = by_id["unreviewed_measure"]
        for key, value in assignments[-1].items():
            self.assertEqual(unknown[key], value)
        base = payload["givna_forhallanden"]["base"]
        self.assertEqual(base["education_level"], row["base"]["education_level"])
        self.assertIsNone(base["occupation"])
        self.assertIsNone(base["country_of_birth"])
        self.assertIn("general_health", constraints["shared_rules"])
        self.assertIn("screen", constraints["shared_rules"])
        self.assertIn("frequency", constraints["shared_rules"])

    def test_fixed_family_history_and_every_major_attribute_survive_without_person_hacks(self):
        row, assignments, life, anchors, passages = fixture()
        payload = sg.build_payload(row["base"], assignments, life, anchors, passages)
        self.assertEqual(payload["givna_forhallanden"]["liv"],
                         {key: value for key, value in life.items() if key != "details"})
        self.assertEqual(payload["givna_forhallanden"]["liv"]["major_attributes"], life["major_attributes"])

    def test_all_nonexcluded_drafts_remain_visible_including_unselected(self):
        row, assignments, life, anchors, passages = fixture()
        payload = sg.build_payload(row["base"], assignments, life, anchors, passages)
        material = payload["berattelsematerial"]
        self.assertEqual({d["id"] for d in material}, {d["id"] for d in life["details"]} - {"d1"})
        self.assertTrue(any(not d["prioriterad"] for d in material))
        candidates = {c["id"]: c for c in passages["candidates"]}
        for detail in material:
            original = next(d for d in life["details"] if d["id"] == detail["id"])
            self.assertEqual({k: detail[k] for k in original}, original)
            self.assertEqual(detail["prioriterad"], candidates["detail:" + detail["id"]]["selected"])
            self.assertEqual(detail["status"], "redigerbart fiktivt utkast")

    def test_absences_are_constraints_but_health_and_screening_are_not_deleted(self):
        row, assignments, life, anchors, passages = fixture()
        payload = sg.build_payload(row["base"], assignments, life, anchors, passages)
        self.assertEqual([i["id"] for i in payload["statistiska_ramar"]["endast_kontroll"]],
                         ["church_of_sweden_membership"])
        self.assertNotIn("church_of_sweden_membership", [p["id"] for p in payload["prioriterade_uppgifter"]])
        self.assertNotIn("d1", [d["id"] for d in payload["berattelsematerial"]])
        self.assertIn("alcohol_use_and_screen", [i["id"] for i in payload["statistiska_ramar"]["innehall"]])
        self.assertIn("health_good_general_health", [i["id"] for i in payload["statistiska_ramar"]["innehall"]])

    def test_no_input_mutation_or_output_aliasing(self):
        inputs = fixture()
        before = copy.deepcopy(inputs)
        row, assignments, life, anchors, passages = inputs
        payload = sg.build_payload(row["base"], assignments, life, anchors, passages)
        self.assertEqual(inputs, before)
        payload["givna_forhallanden"]["liv"]["household"]["members"][0]["age"] = 99
        payload["berattelsematerial"][0]["anchor_ids"].append("made_up")
        payload["statistiska_ramar"]["innehall"][0]["value"] = "changed"
        self.assertEqual(inputs, before)

    def test_stale_life_and_foreign_plan_fail_without_reroll(self):
        row, assignments, life, anchors, passages = fixture()
        life["details"][1]["text"] += " Ny uppgift."
        with self.assertRaisesRegex(ValueError, "stale"):
            sg.build_payload(row["base"], assignments, life, anchors, passages)
        row, assignments, life, anchors, passages = fixture()
        passages["person_id"] = "foreign-person"
        with self.assertRaisesRegex(ValueError, "lineage"):
            sg.build_payload(row["base"], assignments, life, anchors, passages)

    def test_inconsistent_selected_absence_is_rejected(self):
        row, assignments, life, anchors, _ = fixture()
        candidate = next(c for c in anchors["candidates"] if c["id"] == "church_of_sweden_membership")
        candidate["selected"] = True
        anchors["selected"] = [c for c in anchors["candidates"] if c["selected"]]
        passages = passage_selection(row["id"], life, anchors, variant_seed=7)
        with self.assertRaisesRegex(ValueError, "Constraint-only"):
            sg.build_payload(row["base"], assignments, life, anchors, passages)


class WriterStageTests(unittest.TestCase):
    def test_v3_changes_only_system_prompt_and_cannot_reuse_v1_response(self):
        row, selected, life, anchors, passages = fixture()
        requests = []
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "v1"
            for style, path in ((sg.STYLE, first), (sg.STYLE_V3, Path(tmp) / "v3")):
                client = WriterClient()
                result = rp.write_person_prose(row, selected, life, path, client,
                    narrative_seed=7, writer_style=style, reuse_run=first if style == sg.STYLE_V3 else None,
                    anchors=anchors, passages=passages)
                self.assertEqual(len(client.calls), 1)
                self.assertEqual(result["writer_contract"], sg.contract(style))
                requests.append(client.calls[0])
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                rp.write_person_prose(row, selected, life, first, WriterClient(),
                    narrative_seed=7, writer_style=sg.STYLE_V3, anchors=anchors, passages=passages)
        self.assertEqual(requests[0]["messages"][1:], requests[1]["messages"][1:])
        self.assertNotEqual(requests[0]["messages"][0], requests[1]["messages"][0])
        for key in ("model", "temperature", "max_tokens"):
            self.assertEqual(requests[0][key], requests[1][key])

    def test_callable_uses_one_writer_stage_and_records_contract_and_frozen_plans(self):
        row, selected, life, anchors, passages = fixture()
        original = copy.deepcopy((row, selected, life, anchors, passages))
        client = WriterClient()
        with tempfile.TemporaryDirectory() as tmp:
            with patch("rich_salience.anchor_selection", side_effect=AssertionError("No redraw")), \
                 patch("rich_salience.passage_selection", side_effect=AssertionError("No redraw")):
                result = rp.write_person_prose(row, selected, life, tmp, client, narrative_seed=7,
                                               anchors=anchors, passages=passages)
            folder = Path(tmp) / "stages" / row["id"]
            self.assertEqual(json.loads((folder / "writer_contract.json").read_text()), sg.contract())
            self.assertEqual(json.loads((folder / "narrative_anchors.json").read_text()), anchors)
            self.assertEqual(json.loads((folder / "narrative_passages.json").read_text()), passages)
            self.assertFalse((folder / "life.json").exists())
            self.assertFalse((folder / "believability.json").exists())
            self.assertEqual(result["writer_style"], sg.STYLE)
            self.assertEqual(result["generation_contract"]["writer_contract"], sg.contract())
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(client.calls[0]["max_tokens"], 8192)
        self.assertEqual(client.calls[0]["messages"][0]["content"], sg.SYSTEM)
        self.assertEqual(set(result["texts"]), set(FIELD_MAP.values()))
        self.assertEqual((row, selected, life, anchors, passages), original)

    def test_resume_reuses_exact_writer_stage_and_style_switch_fails(self):
        row, selected, life, anchors, passages = fixture()
        client = WriterClient()
        with tempfile.TemporaryDirectory() as tmp:
            args = (row, selected, life, tmp, client)
            first = rp.write_person_prose(*args, narrative_seed=7, anchors=anchors, passages=passages)
            self.assertEqual(rp.write_person_prose(*args, narrative_seed=7, anchors=anchors, passages=passages), first)
            self.assertEqual(len(client.calls), 1)
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                rp.write_person_prose(*args, narrative_seed=7, writer_style="legacy", anchors=anchors, passages=passages)
            self.assertEqual(len(client.calls), 1)

    def test_development_replay_requires_identical_style_and_budget(self):
        row, selected, life, anchors, passages = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            prior, replay, legacy = (Path(tmp) / key for key in ("prior", "replay", "legacy"))
            for path, style, expected_calls in ((prior, sg.STYLE, 1), (replay, sg.STYLE, 0), (legacy, "legacy", 1)):
                client = WriterClient()
                rp.write_person_prose(row, selected, life, path, client, narrative_seed=7, writer_style=style,
                                      reuse_run=prior if path != prior else None, anchors=anchors, passages=passages)
                self.assertEqual(len(client.calls), expected_calls)
            receipt = json.loads((replay / "stages" / row["id"] / "prose.attempt1.json").read_text())
            self.assertIn("reused_from", receipt)
            self.assertEqual(receipt["receipt"]["request"]["max_tokens"], 8192)

    def test_legacy_default_and_request_shape_are_unchanged(self):
        row, selected, life, anchors, passages = fixture()
        client = WriterClient(life)
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.run_person(row, tmp, client, editor=False, narrative_seed=7)
        self.assertEqual(result["writer_style"], "legacy")
        self.assertEqual([c["messages"][0]["content"] for c in client.calls], [rp.life_system(explicit_timeline=True, reliable_references=True), rp.WRITER_SYSTEM])
        request = client.calls[-1]
        self.assertEqual(request["max_tokens"], 7000)
        payload = json.loads(request["messages"][1]["content"])
        self.assertEqual(list(payload), ["base", "components", "life_record", "writer_interface_version", "narrative_priorities"])
        self.assertEqual(set(rp.generation_contract()), {"life_schema", "life_validation", "context", "narrative_selection", "writer_interface", "life_prompt", "life_references", "editor_policy"})

    def test_opt_in_changes_only_writer_path_not_life(self):
        row, selected, life, _, _ = fixture()
        client = WriterClient(life)
        with tempfile.TemporaryDirectory() as tmp:
            result = rp.run_person(row, tmp, client, editor=False, narrative_seed=7, writer_style=sg.STYLE)
        self.assertEqual([c["messages"][0]["content"] for c in client.calls], [rp.life_system(explicit_timeline=True, reliable_references=True), sg.SYSTEM])
        self.assertEqual(result["life_record"], life)
        self.assertEqual(result["selected_components"], selected)
        self.assertEqual(result["writer_contract"], sg.contract())
        self.assertEqual(result["generation_contract"]["writer_style"], sg.STYLE)

    def test_invalid_style_fails_before_any_model_call(self):
        row, _, life, _, _ = fixture()
        client = WriterClient(life)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Unsupported writer style"):
                rp.run_person(row, tmp, client, writer_style="unregistered")
        self.assertFalse(client.calls)

    def test_cli_records_opt_in_and_default_in_sample_only_manifest(self):
        row, _, _, _, _ = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            for style in rp.WRITER_STYLES:
                out = Path(tmp) / style
                argv = ["rich_generate.py", "--output", str(out), "--size", "1", "--sample-only"]
                if style != "legacy":
                    argv += ["--writer-style", style]
                with patch.object(sys, "argv", argv), patch.object(cli, "sample_rich", return_value=([row], {})), \
                     patch.object(cli, "source_code_hashes", return_value={}), \
                     patch.object(cli, "GroundedClient", side_effect=AssertionError("No inference")):
                    cli.main()
                manifest = json.loads((out / "manifest.json").read_text())
                self.assertEqual(manifest["writer_style"], style)
                self.assertEqual(manifest["writer_contract"], rp.writer_contract(style))
                self.assertEqual(manifest["generation_contract"], rp.generation_contract(style))


if __name__ == "__main__":
    unittest.main()
