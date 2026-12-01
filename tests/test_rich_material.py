"""Concrete-note opening selection; no inferred demographic or sentiment rules."""
import copy
import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_material import (ENTRYPOINT_VERSION, MATERIAL_VERSION, choose_entrypoint,
                           material_contract, material_prompt, prompt_entrypoint,
                           validate_material_annotations)


def note(ident, text, marked=True, origin="fictional_elaboration", **extra):
    return {"id": ident, "text": text, "origin": origin, "anchor_ids": [],
            "entrypoint_candidate": marked, **extra}


class RichMaterialTests(unittest.TestCase):
    def test_actual_connected_note_shapes_are_preserved_in_choice(self):
        # Useful material types observed in preferred Stig/Julia input records.
        life = {"details": [
            note("d21", "Han går på teater en gång om året, oftast en pjäs på Dramaten i Stockholm som hans dotter köper biljetter till."),
            note("d25", "Sitter bredvid Leo vid köksbordet och pekar med fingret på bokstäverna i hans läsbok."),
            note("d26", "Ger Leo en high-five när han lyckas läsa en svår mening korrekt.",
                 anchor_ids=["d25"])]}
        before = copy.deepcopy(life)
        plan = choose_entrypoint(life, "person", 4)
        original = next(d for d in life["details"] if d["id"] == plan["selected"]["detail_id"])
        self.assertEqual(plan["selected"]["text"], original["text"])
        self.assertEqual(plan["selected"]["anchor_ids"], original["anchor_ids"])
        self.assertEqual(life, before)
        plan["selected"]["anchor_ids"].append("changed_copy_only")
        self.assertEqual(life, before)

    def test_same_seed_replays_and_detail_order_is_irrelevant(self):
        life = {"details": [note("a", "Hon öppnar verkstaden."),
                             note("b", "Brodern kommer förbi."), note("c", "De äter middag.")]}
        expected = choose_entrypoint(life, "person", 3)
        self.assertEqual(expected, choose_entrypoint(life, "person", 3))
        reordered = {"details": list(reversed(life["details"]))}
        actual = choose_entrypoint(reordered, "person", 3)
        self.assertEqual(actual["selected"], expected["selected"])
        self.assertEqual(actual["candidate_priorities_sha256"], expected["candidate_priorities_sha256"])
        self.assertNotEqual(actual["life_sha256"], expected["life_sha256"])

    def test_seed_and_person_provide_variation_among_actual_notes(self):
        life = {"details": [note(str(i), "Egen konkret anteckning " + str(i)) for i in range(5)]}
        seeds = {choose_entrypoint(life, "person", i)["selected"]["detail_id"] for i in range(40)}
        people = {choose_entrypoint(life, str(i), 0)["selected"]["detail_id"] for i in range(40)}
        self.assertEqual(seeds, set(map(str, range(5))))
        self.assertEqual(people, set(map(str, range(5))))

    def test_demographic_content_does_not_choose_opening(self):
        details = [note("a", "En sak händer."), note("b", "En annan sak händer.")]
        old = {"age": 84, "origin": "Sverige", "details": details}
        young = {"age": 11, "origin": "Irak", "details": details}
        self.assertEqual(choose_entrypoint(old, "same", 0)["selected"],
                         choose_entrypoint(young, "same", 0)["selected"])
        self.assertNotEqual(choose_entrypoint(old, "same", 0)["life_sha256"],
                            choose_entrypoint(young, "same", 0)["life_sha256"])

    def test_source_absence_and_unmarked_material_are_not_openings(self):
        life = {"details": [
            note("absence", "Har inte spelat om pengar under året.", origin="derived"),
            note("ordinary", "Han lagar fisk i ugn.", marked=False),
            note("chosen", "Dottern köper teaterbiljetterna.")]}
        plan = choose_entrypoint(life, "person")
        self.assertEqual(plan["candidate_ids"], ["chosen"])
        self.assertEqual(plan["selected"]["detail_id"], "chosen")
        self.assertEqual({d["id"]: d["reason"] for d in plan["excluded"]},
                         {"absence": "not_fictional_material", "ordinary": "not_marked_as_candidate"})

    def test_bereavement_and_literal_negation_are_not_sentiment_filtered(self):
        life = {"details": [note("grief", "Efter makans död har han inte bytt deras köksbord. Dottern kommer på söndagar.")]}
        self.assertEqual(choose_entrypoint(life, "person")["selected"]["detail_id"], "grief")

    def test_mislabeled_absence_is_not_claimed_semantically_validated(self):
        # Honest limitation: the generator can incorrectly mark pure absence.
        life = {"details": [note("bad_label", "Han röker inte och snusar inte.")]}
        plan = choose_entrypoint(life, "person")
        self.assertEqual(plan["selected"]["detail_id"], "bad_label")
        self.assertNotIn("semantic_pass", plan)

    def test_legacy_unmarked_life_has_explicit_no_choice(self):
        life = {"details": [{"id": "old", "text": "Gamla livsanteckningar.",
                             "origin": "fictional_elaboration"}]}
        plan = choose_entrypoint(life, "person")
        self.assertIsNone(plan["selected"])
        self.assertEqual(plan["status"], "no_eligible_candidate")
        self.assertIn("Välj en naturlig början", prompt_entrypoint(plan)["instruktion"])
        self.assertEqual(validate_material_annotations(life), [])

    def test_adding_ineligible_notes_does_not_reroll_choice(self):
        life = {"details": [note("a", "Hon viker tvätten."), note("b", "Systern ringer.")]}
        expected = choose_entrypoint(life, "person", 20)
        life["details"].append(note("unmarked", "Hon väntar på bussen.", marked=False))
        actual = choose_entrypoint(life, "person", 20)
        self.assertEqual(actual["selected"], expected["selected"])
        self.assertEqual(actual["candidate_priorities_sha256"], expected["candidate_priorities_sha256"])
        self.assertNotEqual(actual["life_sha256"], expected["life_sha256"])

    def test_changed_note_content_is_hash_bound_without_silent_rewrite(self):
        life = {"details": [note("a", "Dottern köper biljetterna.")]}
        first = choose_entrypoint(life, "person")
        life["details"][0]["text"] = "Sonen köper biljetterna."
        second = choose_entrypoint(life, "person")
        self.assertNotEqual(first["life_sha256"], second["life_sha256"])
        self.assertEqual(second["selected"]["text"], life["details"][0]["text"])

    def test_empty_or_single_note_life_is_allowed_without_count_gate(self):
        self.assertEqual(choose_entrypoint({"details": []}, "person")["status"], "no_eligible_candidate")
        self.assertEqual(choose_entrypoint({"details": [note("a", "Barnet söker sin mammas blick.")]},
                                          "person")["status"], "selected")
        self.assertEqual(validate_material_annotations({"details": [note(str(i), "En uppgift.") for i in range(80)]}), [])

    def test_malformed_annotations_identifiers_and_seed_fail(self):
        for value in ("true", 1, None, []):
            with self.subTest(value=value):
                life = {"details": [note("a", "En uppgift.", marked=value)]}
                self.assertTrue(validate_material_annotations(life))
                with self.assertRaises(ValueError):
                    choose_entrypoint(life, "person")
        for life in ({"details": [note("a", "A"), note("a", "B")]},
                     {"details": [note("", "A")]}, {"details": None}):
            with self.assertRaises(ValueError):
                choose_entrypoint(life, "person")
        for seed in (True, "2", 2.5):
            with self.assertRaises(ValueError):
                choose_entrypoint({"details": []}, "person", seed)

    def test_writer_projection_is_small_and_explicit_about_history(self):
        plan = choose_entrypoint({"details": [note("a", "Systern brukar komma förbi.")]}, "person")
        projected = prompt_entrypoint(plan)
        self.assertEqual(projected["fält"], "Bakgrund och sammanhang")
        self.assertEqual(projected["stoff"], plan["selected"]["text"])
        self.assertIn("Börja Bakgrund och sammanhang", projected["instruktion"])
        self.assertIn("ersätter inte viktiga erfarenheter", projected["instruktion"])
        self.assertNotIn("candidate_priorities_sha256", projected)
        plan["version"] = "future"
        with self.assertRaises(ValueError):
            prompt_entrypoint(plan)

    def test_material_contract_binds_prompt_and_method_versions(self):
        contract = material_contract()
        self.assertEqual(contract["version"], MATERIAL_VERSION)
        self.assertEqual(contract["entrypoint_version"], ENTRYPOINT_VERSION)
        self.assertEqual(contract["prompt_sha256"],
                         hashlib.sha256(material_prompt().encode("utf-8")).hexdigest())
        self.assertIn("inte en kvot", material_prompt())
        self.assertIn("inte positiv känsla", material_prompt())
        self.assertIn("ett spädbarn", material_prompt().lower())
        self.assertIn("entrypoint_candidate", material_prompt())


if __name__ == "__main__":
    unittest.main()
