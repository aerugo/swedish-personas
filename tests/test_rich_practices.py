"""Source-backed procedures are optional fiction, not new sampled activities."""
import copy
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_practices import (CARD_ANCHORS, DEFAULT_PATH, FROZEN_PATH, FREQUENCIES,
    SCOUT_PERIOD, VERSION, INTERACTIONS_VERSION, choose_practices, freeze_library, library_contract,
    load_frozen_library, load_library, prompt_practices)


def observation(ident, value="at_least_weekly", **extra):
    row = {"id": ident, "value": value, "value_sv": "original Swedish value",
           "origin": "empirical_assignment", "unit": "person", "reference_year": 2025,
           "reference_period": "past 12 months", "draw": .4,
           "distribution": {"probabilities": {"at_least_weekly": .2, "none_in_year": .8}},
           "notes": ["Keep the original frequency and sampling uncertainty."]}
    row.update(extra)
    return row


class RichPracticesTests(unittest.TestCase):
    def setUp(self):
        self.library = load_library()
        self.base = {"age": 41, "name": "Fiktiv person", "registered_sex_code": "2"}

    def plan(self, selected, seed=0, base=None):
        return choose_practices(self.base if base is None else base, selected, "test-person", seed, self.library)

    def test_freezing_preserves_exact_source_bytes_and_reloads_without_current_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract = freeze_library(tmp, self.library)
            self.assertEqual(contract, library_contract(self.library))
            frozen = Path(tmp) / FROZEN_PATH
            self.assertEqual(frozen.read_bytes(), DEFAULT_PATH.read_bytes())
            self.assertEqual(freeze_library(tmp, self.library), contract)
            loaded = load_frozen_library(tmp, contract)
            self.assertEqual(loaded.raw_bytes, self.library.raw_bytes)
            self.assertEqual(library_contract(loaded), contract)
            old = self.plan([observation("som_crafts")])
            replay = choose_practices(self.base, [observation("som_crafts")], "test-person", 0, loaded)
            self.assertEqual(old, replay)

    def test_frozen_hash_contract_and_paths_are_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract = freeze_library(tmp, self.library)
            for changed in (None, {}, {**contract, "library_sha256": "0" * 64},
                            {**contract, "library_path": "../outside.json"},
                            {**contract, "version": "future"}, {**contract, "card_count": 9},
                            {**contract, "extra": True}):
                with self.assertRaises(ValueError):
                    load_frozen_library(tmp, changed)
            frozen = Path(tmp) / FROZEN_PATH
            frozen.write_bytes(frozen.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "hash/contract"):
                load_frozen_library(tmp, contract)
            changed_bytes = frozen.read_bytes()
            with self.assertRaisesRegex(ValueError, "refusing overwrite"):
                freeze_library(tmp, self.library)
            self.assertEqual(frozen.read_bytes(), changed_bytes)

    def test_unreviewed_cards_mappings_population_weights_and_duplicate_json_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "library.json"
            for mutate in (
                lambda d: d.update(population_prevalence=.5),
                lambda d: d.update(person_assignment=True),
                lambda d: d.update(selection_weights={"wood": .8}),
                lambda d: d["cards"][0].update(id="unknown_practice"),
                lambda d: d["cards"][0]["matching"].update(component_ids=["belief_in_god"]),
            ):
                data = copy.deepcopy(self.library.document)
                mutate(data)
                path.write_text(json.dumps(data, ensure_ascii=False))
                with self.assertRaises(ValueError):
                    load_library(path)
            path.write_text('{"schema_version":"x","schema_version":"y"}')
            with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
                load_library(path)
        self.library.document["cards"][0]["practice_paraphrase_sv"] = "changed after loading"
        with self.assertRaisesRegex(ValueError, "modified after loading"):
            library_contract(self.library)

    def test_positive_frequency_states_match_without_increasing_frequency(self):
        for state in sorted(FREQUENCIES):
            source = observation("som_crafts", state, value_sv="one exact supplied frequency")
            plans = [self.plan([source], seed) for seed in range(16)]
            self.assertTrue(all(set(p["eligible_card_ids"]) == {
                "practice_wood_spoon_rough_shape", "practice_textile_patch_running_stitch"} for p in plans))
            shown = [c for p in plans for c in p["selected"]]
            self.assertTrue(shown)
            for card in shown:
                matched = card["matched_observations"][0]
                for field in ("id", "value", "value_sv", "origin", "unit", "reference_period", "reference_year"):
                    self.assertEqual(matched[field], source[field])
                self.assertIn("behåll ankarets frekvens och period", card["fictional_choice_sv"])

    def test_absent_unknown_disabled_wrong_unit_or_window_never_match(self):
        for change in ({"value": "none_in_year"}, {"value": "unknown"}, {"value": None},
                       {"value": True}, {"value": {"future": "value"}}, {"enabled": False},
                       {"reference_period": "lifetime"}, {"unit": "household"}, {"origin": "unsupported"}):
            source = observation("som_crafts", **change)
            plan = self.plan([source])
            self.assertEqual(plan["status"], "no_eligible_card")
            self.assertEqual(plan["eligible_card_ids"], [])
            self.assertEqual(plan["selected"], [])

    def test_membership_is_not_volunteering_and_subtype_cannot_override_explicit_absence(self):
        member = observation("som_environment_membership", "yes", reference_period="current")
        self.assertEqual(self.plan([member])["eligible_card_ids"], [])
        activity = observation("volunteering_housing", "yes")
        self.assertIn("practice_collective_litter_pick", self.plan([member, activity])["eligible_card_ids"])
        none = observation("volunteering", "no")
        self.assertNotIn("practice_collective_litter_pick", self.plan([activity, none])["eligible_card_ids"])
        social = observation("volunteering_social", "yes")
        self.assertIn("practice_second_hand_goods", self.plan([social])["eligible_card_ids"])
        self.assertNotIn("practice_second_hand_goods", self.plan([social, none])["eligible_card_ids"])

    def test_study_circle_does_not_create_reading_when_reading_is_absent(self):
        study = observation("som_study_circle")
        for selected in ([study], [study, observation("som_book_reading", "none_in_year")]):
            self.assertNotIn("practice_book_discussion", self.plan(selected)["eligible_card_ids"])
        reading = observation("som_book_reading", "yearly_less_than_quarterly")
        self.assertIn("practice_book_discussion", self.plan([reading])["eligible_card_ids"])

    def test_scout_card_has_exact_8_to_12_age_gate_and_membership_not_attendance(self):
        scouts = observation("scouts_membership_youth_prior", "yes",
            origin="model_prior_assignment", reference_period=SCOUT_PERIOD, reference_year=None)
        for age in (7, 8, 10, 12, 13, 16, 25, 26):
            plan = self.plan([scouts], base={"age": age})
            self.assertEqual("practice_scout_apple_cooking" in plan["eligible_card_ids"], 8 <= age <= 12)
        self.assertEqual(self.plan([scouts], base={"age": 8, "age_is_lower_bound": True})["eligible_card_ids"], [])
        for value in ("no", "unknown"):
            self.assertEqual(self.plan([{**scouts, "value": value}], base={"age": 11})["eligible_card_ids"], [])
        shown = [c for s in range(16) for c in self.plan([scouts], s, {"age": 11})["selected"]]
        self.assertTrue(shown)
        for card in shown:
            self.assertEqual(card["matched_observations"][0]["reference_period"], SCOUT_PERIOD)
            self.assertIn("Ingen medlemsfrekvens", " ".join(card["constraints_sv"]))
            self.assertIn("rimlig tillsyn", " ".join(card["constraints_sv"]))

    def test_ordinary_activities_use_som_age_16_coverage_without_gender_or_origin_proxy(self):
        selected = [observation("som_book_reading"), observation("som_outdoors")]
        for age in (0, 3, 11, 15):
            self.assertEqual(self.plan(selected, base={"age": age})["eligible_card_ids"], [])
        for age in (16, 17, 18, 84):
            self.assertEqual(set(self.plan(selected, base={"age": age})["eligible_card_ids"]),
                             {"practice_book_discussion", "practice_observe_bird"})
        first = self.plan(selected, base={"age": 17, "name": "A", "registered_sex_code": "1", "country_of_birth": "SE"})
        changed = self.plan(selected, base={"age": 17, "name": "B", "registered_sex_code": "2", "country_of_birth": "XX"})
        self.assertEqual(first["selected"], changed["selected"])

    def test_picture_book_defers_without_an_existing_small_child(self):
        reading = observation("som_reading_to_child")
        own_count = observation("registered_own_child_count_group", "two")
        plan = self.plan([reading, own_count])
        self.assertNotIn("practice_picture_book_exchange", plan["eligible_card_ids"])
        self.assertIn({"id": "practice_picture_book_exchange", "reason": "existing_child_age_0_3_not_established"}, plan["excluded"])
        base = {"age": 41, "household": {"members": [{"id": "r1", "age": 3, "household_child_position": True}]}}
        self.assertIn("practice_picture_book_exchange", self.plan([reading], base=base)["eligible_card_ids"])
        base["household"]["members"][0]["age"] = 11
        self.assertNotIn("practice_picture_book_exchange", self.plan([reading], base=base)["eligible_card_ids"])

    def test_seeded_gate_has_no_card_and_one_or_two_card_outcomes_without_forcing_exposure(self):
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        plans = [self.plan(selected, seed) for seed in range(80)]
        self.assertEqual({len(p["selected"]) for p in plans}, {0, 1, 2})
        for plan in plans:
            self.assertEqual(plan["status"] == "seeded_no_card", plan["exposure"]["draw"] < .25)
            used = set()
            for card in plan["selected"]:
                matched = {a["id"] for a in card["matched_observations"]}
                self.assertFalse(used & matched)
                used.update(matched)
            self.assertFalse({"practice_wood_spoon_rough_shape", "practice_textile_patch_running_stitch"}.issubset(
                {c["id"] for c in plan["selected"]}))
        # Two eligible craft cards can still expose only one, even when2 requested.
        craft = [self.plan([observation("som_crafts")], s) for s in range(40)]
        self.assertTrue(any(p["requested_card_count"] == 2 and p["status"] == "selected" for p in craft))
        self.assertTrue(all(len(p["selected"]) <= 1 for p in craft))

    def test_replay_order_independence_no_rng_consumption_and_input_immutability(self):
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        before = copy.deepcopy(selected)
        state = random.getstate()
        a = self.plan(selected)
        self.assertEqual(a, self.plan(selected))
        self.assertEqual(a, self.plan(list(reversed(selected))))
        self.assertEqual(random.getstate(), state)
        extra = self.plan(selected + [observation("unknown_activity", "no")])
        self.assertEqual(a["selected"], extra["selected"])
        self.assertNotEqual(a["selected_components_sha256"], extra["selected_components_sha256"])
        self.assertEqual(selected, before)
        if a["selected"]:
            a["selected"][0]["matched_observations"][0]["value"] = "changed plan only"
        self.assertEqual(selected, before)

    def test_prompt_is_optional_source_linked_and_excludes_scripted_interactions(self):
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        for seed in range(16):
            plan = self.plan(selected, seed)
            for card in plan["selected"]:
                card["optional_interaction"] = "Do not transmit this injected interaction."
            projected = prompt_practices(plan)
            text = json.dumps(projected, ensure_ascii=False)
            self.assertNotIn("optional_interaction", text)
            self.assertNotIn("Do not transmit", text)
            for card in self.library.document["cards"]:
                self.assertNotIn(card["optional_interaction"]["text_sv"], text)
            self.assertIn("samtliga kort får lämnas oanvända", projected["instruction_sv"])
            self.assertIn("aldrig kortens practice_-id", projected["instruction_sv"])
            for card in projected["cards"]:
                source = next(c for c in self.library.document["cards"] if c["id"] == card["id"])
                self.assertEqual(card["procedure_sv"], source["practice_paraphrase_sv"])
                self.assertEqual(card["source"]["url"], source["source"]["url"])
                self.assertEqual(card["origin"], "fictional_possibility_not_person_assignment")

    def test_malformed_selection_and_seed_fail_explicitly(self):
        for seed in (None, True, "0"):
            with self.assertRaises(ValueError):
                self.plan([], seed)
        for selected in ({}, [None], [{"id": ""}], [observation("som_crafts"), observation("som_crafts")]):
            with self.assertRaises(ValueError):
                self.plan(selected)
        for plan in ({}, {"version": VERSION, "status": "selected", "selected": []},
                     {"version": VERSION, "status": "no_eligible_card", "selected": [{}]}):
            with self.assertRaises(ValueError):
                prompt_practices(plan)

    def test_legacy_contract_plan_and_prompt_match_frozen_019_golden_outputs(self):
        # Digests from the accepted .19 source snapshot; changing the opt-in
        # feature must not silently rewrite its contract, seeded plan or prompt.
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        plan = self.plan(selected)
        for value, expected in (
            (library_contract(self.library), "dcf69747d96f112107e261987833c5b76d253a9b6b42336980d48c3e254ca4e0"),
            (plan, "8c0f073f645ec07b6f01b4bbee3777878bf91c58f8cbd6bdc5e53253fdf93c75"),
            (prompt_practices(plan), "5bde278e90005115e90b2d32cbfc50222cf6aec31ed78321a6391da1a0669415"),
        ):
            encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), expected)
        self.assertEqual(plan, choose_practices(self.base, selected, "test-person", 0,
                                              self.library, interactions=False))

    def test_interactions_preserve_all_draws_eligibility_and_no_card_outcomes(self):
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        counts = set()
        for seed in range(80):
            old = self.plan(selected, seed)
            new = choose_practices(self.base, selected, "test-person", seed, self.library, interactions=True)
            self.assertEqual(new["version"], INTERACTIONS_VERSION)
            self.assertEqual(new["library_contract"]["version"], INTERACTIONS_VERSION)
            counts.add(len(new["selected"]))
            stripped = copy.deepcopy(new)
            stripped["version"] = VERSION
            stripped["library_contract"]["version"] = VERSION
            for card in stripped["selected"]:
                source = next(c for c in self.library.document["cards"] if c["id"] == card["id"])
                self.assertEqual(card.pop("optional_interaction"), source["optional_interaction"])
            self.assertEqual(stripped, old)
            if not new["selected"]:
                self.assertEqual(prompt_practices(new)["cards"], [])
                self.assertEqual(prompt_practices(new)["instruction_sv"], prompt_practices(old)["instruction_sv"])
        self.assertEqual(counts, {0, 1, 2})
        no_activity = choose_practices({"age": 11}, [], "child", 0, self.library, interactions=True)
        self.assertEqual(no_activity["status"], "no_eligible_card")
        self.assertEqual(prompt_practices(no_activity)["cards"], [])

    def test_interaction_prompt_preserves_fiction_label_and_is_optional(self):
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        plan = choose_practices(self.base, selected, "test-person", 0, self.library, interactions=True)
        projected = prompt_practices(plan)
        self.assertTrue(projected["cards"])
        self.assertEqual(projected["version"], INTERACTIONS_VERSION)
        self.assertIn("Använd, anpassa eller ignorera", projected["instruction_sv"])
        self.assertIn("inte en källobservation", projected["instruction_sv"])
        self.assertIn("Ingen ny relation, scen eller uppskattande reaktion behöver skapas", projected["instruction_sv"])
        for card, original in zip(projected["cards"], plan["selected"]):
            self.assertEqual(card["optional_interaction"], original["optional_interaction"])
            self.assertEqual(card["optional_interaction"]["origin"], "fictional_possibility_not_source_observation")
            self.assertEqual(card["matched_observations"], original["matched_observations"])
            self.assertEqual(card["source"], original["source"])
        projected["cards"][0]["optional_interaction"]["text_sv"] = "changed projection only"
        self.assertNotEqual(projected["cards"][0]["optional_interaction"], plan["selected"][0]["optional_interaction"])

    def test_interactions_freeze_and_replay_with_same_exact_library_bytes(self):
        selected = [observation("som_book_reading")]
        with tempfile.TemporaryDirectory() as tmp:
            old = freeze_library(tmp, self.library)
            new = freeze_library(tmp, self.library, interactions=True)
            self.assertEqual({**old, "version": INTERACTIONS_VERSION}, new)
            self.assertEqual((Path(tmp) / FROZEN_PATH).read_bytes(), self.library.raw_bytes)
            for enabled, contract in ((False, old), (True, new)):
                loaded = load_frozen_library(tmp, contract)
                self.assertEqual(library_contract(loaded, interactions=enabled), contract)
                self.assertEqual(choose_practices(self.base, selected, "test-person", 0, loaded, interactions=enabled),
                                 choose_practices(self.base, selected, "test-person", 0, self.library, interactions=enabled))
            with self.assertRaisesRegex(ValueError, "hash/contract"):
                load_frozen_library(tmp, {**new, "library_sha256": "0" * 64})
            for value in (None, 0, 1, "true"):
                with self.assertRaisesRegex(ValueError, "boolean"):
                    freeze_library(tmp, self.library, interactions=value)
                with self.assertRaisesRegex(ValueError, "boolean"):
                    choose_practices(self.base, selected, "test-person", 0, self.library, interactions=value)

    def test_malformed_library_interactions_fail_only_in_opt_in_mode(self):
        bad_values = [None, [], "text", {}, {"origin": "source_observation", "text_sv": "A scene"},
                      {"origin": "fictional_possibility_not_source_observation", "text_sv": "  "},
                      {"origin": "fictional_possibility_not_source_observation", "text_sv": 1}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            for bad in bad_values:
                data = copy.deepcopy(self.library.document)
                data["cards"][0]["optional_interaction"] = bad
                path.write_text(json.dumps(data, ensure_ascii=False))
                loaded = load_library(path)
                legacy = freeze_library(Path(tmp) / "legacy", loaded)
                self.assertEqual(library_contract(loaded)["version"], VERSION)
                with self.assertRaisesRegex(ValueError, "explicitly fictional"):
                    library_contract(loaded, interactions=True)
                with self.assertRaisesRegex(ValueError, "explicitly fictional"):
                    load_frozen_library(Path(tmp) / "legacy", {**legacy, "version": INTERACTIONS_VERSION})
                (Path(tmp) / "legacy" / FROZEN_PATH).unlink()

    def test_malformed_interaction_plan_cannot_upgrade_fiction_to_source_observation(self):
        selected = [observation("som_crafts"), observation("som_outdoors"), observation("som_book_reading")]
        original = choose_practices(self.base, selected, "test-person", 0, self.library, interactions=True)
        self.assertTrue(original["selected"])
        for bad in (None, {"origin": "empirical_assignment", "text_sv": "A purported observation"},
                    {"origin": "fictional_possibility_not_source_observation", "text_sv": ""}):
            plan = copy.deepcopy(original)
            plan["selected"][0]["optional_interaction"] = bad
            with self.assertRaisesRegex(ValueError, "explicitly fictional"):
                prompt_practices(plan)
            plan["version"] = VERSION
            self.assertNotIn("optional_interaction", prompt_practices(plan)["cards"][0])
        plan = copy.deepcopy(original)
        del plan["selected"][0]["optional_interaction"]
        with self.assertRaisesRegex(ValueError, "explicitly fictional"):
            prompt_practices(plan)


if __name__ == "__main__":
    unittest.main()
