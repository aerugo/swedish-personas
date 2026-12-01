"""Family accounting and arithmetic, including compatible uncommon families."""
import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_family import (VERSION, TIMELINE_SHAPE_POLICY, FAMILY_PROMPT,
                         TIMELINE_EXAMPLE_JSON, family_prompt, family_diagnostics,
                         validate_family)


def member(ident, age, own=False, resident=False, co_resident=False, **extra):
    return {"id": ident, "name": ident, "relation": "anhörig", "age": age,
            "co_resident": co_resident, "registered_own_child": own,
            "household_child_position": resident, **extra}


def record(members=(), events=(), own_complete=True, resident_complete=True):
    return {"family_accounting": {"version": VERSION,
                                 "own_children_complete": own_complete,
                                 "resident_children_complete": resident_complete},
            "household": {"members": list(members)}, "timeline": list(events)}


def event(age, ident="child", kind="birth"):
    return {"age": age, "event": "Fiktiv familjehändelse.",
            "family_event": {"type": kind, "person_id": ident}}


def counts(own=None, resident=None, role=None):
    result = []
    if own is not None:
        result.append({"id": "registered_own_child_count_group", "value": own,
                       "unit": "person"})
    if resident is not None:
        result.append({"id": "household_resident_child_count_group", "value": resident,
                       "unit": "person_in_household"})
    if role is not None:
        result.append({"id": "household_person_position",
                       "value": {"position": role}})
    return result


class RichFamilyTests(unittest.TestCase):
    def test_legacy_fredrik_remains_readable_but_new_schema_requires_extension(self):
        # Exact household + relevant timeline excerpt from fresh8 Fredrik:
        # profiles/19a83db5769a9e637dd6ada04fcb4f97.json, life_record.
        old = {"household": {"members": [
            {"name": "Karin", "relation": "hustru", "age": 38, "co_resident": True}]},
            "timeline": [{"age": 32, "event": "Blir far till ett barn."}]}
        snapshot = copy.deepcopy(old)
        self.assertEqual(validate_family(old, {"age": 40}, counts("one", "UB")), [])
        self.assertEqual(family_diagnostics(old, {"age": 40}, [])["status"], "legacy_not_checked")
        self.assertIn("required", " ".join(validate_family(
            old, {"age": 40}, counts("one", "UB"), require_schema=True)))
        self.assertEqual(old, snapshot)

    def test_fredrik_birth_at32_cannot_have_current_adult_child(self):
        # Adding the explicit linkage exposes what the old prompt could not check.
        life = record([member("wife", 38, co_resident=True),
                       member("child", 8, own=True)], [event(32)])
        source = counts("one", "UB")
        self.assertEqual(validate_family(life, {"age": 40}, source), [])
        life["household"]["members"][1]["age"] = 20
        errors = validate_family(life, {"age": 40}, source)
        self.assertIn("birth age conflicts", " ".join(errors))
        diag = family_diagnostics(life, {"age": 40}, source)
        self.assertEqual(diag["checkable_linked_events"], 1)
        self.assertEqual(diag["status"], "invalid")  # checkable is not passed

    def test_birthdays_allow_one_year_not_two(self):
        for child_age in (7, 8, 9):
            with self.subTest(child_age=child_age):
                life = record([member("child", child_age, own=True)], [event(32)])
                self.assertEqual(validate_family(life, {"age": 40}, counts("one")), [])
        for child_age in (6, 10):
            life = record([member("child", child_age, own=True)], [event(32)])
            self.assertTrue(validate_family(life, {"age": 40}, counts("one")))

    def test_adoption_social_parenthood_and_moves_do_not_imply_birth(self):
        for kind in ("adoption", "became_social_parent", "joined_household", "left_household"):
            with self.subTest(kind=kind):
                # A child now20 was12 when the focal person was32.
                # Adoption does not decide whether this source's register counts it.
                life = record([member("child", 20, own=False)], [event(32, kind=kind)])
                self.assertEqual(validate_family(life, {"age": 40}, counts("zero")), [])
                life["timeline"][0]["age"] = 15
                self.assertIn("before the linked person was born", " ".join(
                    validate_family(life, {"age": 40}, counts("zero"))))

    def test_nonresident_and_stepchildren_have_independent_count_flags(self):
        life = record([member("own", 15, own=True),
                       member("step", 21, resident=True, co_resident=True)])
        diag = family_diagnostics(life, {"age": 40}, counts("one", "M1B"))
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["counts"]["own_children"]["enumerated"], 1)
        self.assertEqual(diag["counts"]["resident_children"]["enumerated"], 1)
        life["household"]["members"].pop(0)
        self.assertEqual(validate_family(life, {"age": 40}, counts("zero", "M1B")), [])

    def test_focal_child_is_included_once_even_when_adult(self):
        life = record([member("self", 25, resident=True, co_resident=True),
                       member("parent", 52, co_resident=True)])
        self.assertEqual(validate_family(life, {"age": 25}, counts("zero", "M1B", "BBarn")), [])
        life["household"]["members"].pop(0)
        self.assertIn("Focal child position requires self", " ".join(
            validate_family(life, {"age": 25}, counts("zero", "M1B", "BBarn"))))

    def test_exact_counts_require_complete_enumeration_including_nonresident(self):
        for own, resident, own_complete, resident_complete, expected in (
            ("one", "UB", False, True, "own_children_complete"),
            ("zero", "M1B", True, False, "resident_children_complete"),
        ):
            life = record(own_complete=own_complete, resident_complete=resident_complete)
            self.assertIn(expected, " ".join(validate_family(
                life, {"age": 40}, counts(own, resident))))
        life = record([member("child", 8, own=True)])
        self.assertTrue(validate_family(life, {"age": 40}, counts("two", "UB")))
        self.assertTrue(validate_family(life, {"age": 40}, counts("zero", "UB")))

    def test_open_counts_allow_partial_lists_and_do_not_cap_large_families(self):
        life = record([member("one_known", 8, own=True, resident=True, co_resident=True)],
                      own_complete=False, resident_complete=False)
        diag = family_diagnostics(life, {"age": 40}, counts("four_or_more", "M3+B"))
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["counts"]["own_children"]["minimum"], 4)
        self.assertIsNone(diag["counts"]["own_children"]["maximum"])
        life["family_accounting"]["own_children_complete"] = True
        self.assertIn("below sampled minimum 4", " ".join(
            validate_family(life, {"age": 40}, counts("four_or_more", "M3+B"))))
        life = record([member("child" + str(i), 5 + i, own=True,
                              resident=True, co_resident=True) for i in range(6)])
        self.assertEqual(validate_family(life, {"age": 40}, counts("four_or_more", "M3+B")), [])

    def test_unavailable_count_is_not_zero_and_unknown_classification_is_visible(self):
        life = record([member("child", 8, own=None, resident=True, co_resident=True)],
                      own_complete=False, resident_complete=False)
        self.assertEqual(validate_family(life, {"age": 40}, counts(resident="SAKNAS")), [])
        diag = family_diagnostics(life, {"age": 40}, [])
        self.assertEqual(diag["counts"]["own_children"]["unknown_classification"], 1)
        life["family_accounting"]["own_children_complete"] = True
        message = " ".join(validate_family(life, {"age": 40}, []))
        self.assertIn("requires known", message)
        self.assertIn("null/missing at member ids: child", message)
        self.assertIn("false means known not to belong", message)
        # Diagnostics must not coerce unknown relationships or weaken completeness.
        self.assertIsNone(life["household"]["members"][0]["registered_own_child"])

    def test_deceased_child_counts_but_unknown_age_does_not_validate_chronology(self):
        life = record([member("child", None, own=True, relation="avlidet barn")],
                      [event(25)])
        diag = family_diagnostics(life, {"age": 40}, counts("one", "UB"))
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["counts"]["own_children"]["enumerated"], 1)
        self.assertEqual(diag["checkable_linked_events"], 0)
        self.assertEqual(diag["uncheckable_linked_events"], 1)
        self.assertEqual(diag["uncheckable_events"][0]["reason"], "relative_age_not_established")

    def test_lower_bound_focal_age_does_not_assert_exact_birth_arithmetic(self):
        life = record([member("child", 70, own=True)], [event(20)])
        diag = family_diagnostics(life, {"age": 100, "age_is_lower_bound": True}, counts("one"))
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["checkable_linked_events"], 0)
        self.assertEqual(diag["uncheckable_events"][0]["reason"], "focal_age_is_lower_bound")

    def test_unusual_age_combinations_are_not_rejected_by_fertility_rules(self):
        # Deliberately no parent-age minimum or partner-age-gap gate.
        life = record([member("partner", 70, co_resident=True),
                       member("child", 25, own=True)], [event(10)])
        self.assertEqual(validate_family(life, {"age": 35}, counts("one", "UB")), [])
        # Older social/adopted relative; the event happens after their birth.
        life = record([member("child", 45)], [event(25, kind="adoption")])
        self.assertEqual(validate_family(life, {"age": 40}, counts("zero", "UB")), [])

    def test_no_regex_inference_from_unlinked_prose(self):
        life = record([member("child", 20, own=True)],
                      [{"age": 32, "event": "Hans enda biologiska barn föds."}])
        diag = family_diagnostics(life, {"age": 40}, counts("one"))
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["linked_events"], 0)
        # Linking is required by prompt; this documents the machine-check limit.

    def test_optional_null_and_absent_links_have_identical_diagnostics(self):
        life = record([member("child", 20, own=True)],
                      [{"age": 32, "event": "En familjehändelse utan strukturerad länk."}])
        absent = family_diagnostics(life, {"age": 40}, counts("one"))
        life["timeline"][0]["family_event"] = None
        before = copy.deepcopy(life)
        explicit_null = family_diagnostics(life, {"age": 40}, counts("one"))
        self.assertEqual(explicit_null, absent)
        self.assertEqual(explicit_null["linked_events"], 0)
        self.assertEqual(explicit_null["checkable_linked_events"], 0)
        self.assertEqual(explicit_null["uncheckable_linked_events"], 0)
        self.assertEqual(life, before)

    def test_actual_yvonne_null_entries_preserve_three_birth_links(self):
        # Relevant exact household ages/events from notes_work_v1_fresh8,
        # b5aff478f73fa113f523f4fd1abc0d88/life.attempt1.json. This first
        # output was unnecessarily retried because two optional links were null.
        life = record([
            member("self", 75, co_resident=True), member("r1", 77),
            member("r2", 48, own=True), member("r3", 45, own=True),
            member("r4", 42, own=True)], [
                {"age": 22, "event": "Gifte sig med Lars", "family_event": None},
                {"age": 27, "event": "Karin föds", "family_event": {"type": "birth", "person_id": "r2"}},
                {"age": 30, "event": "Anders föds", "family_event": {"type": "birth", "person_id": "r3"}},
                {"age": 33, "event": "Maria föds", "family_event": {"type": "birth", "person_id": "r4"}},
                {"age": 70, "event": "Flyttade till nuvarande lägenhet i Falun", "family_event": None}])
        before = copy.deepcopy(life)
        source = counts("three", "UB")
        diag = family_diagnostics(life, {"age": 75}, source, require_schema=True)
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["linked_events"], 3)
        self.assertEqual(diag["checkable_linked_events"], 3)
        self.assertEqual(diag["uncheckable_linked_events"], 0)
        self.assertEqual(life, before)
        without_null = copy.deepcopy(life)
        for e in without_null["timeline"]:
            if e.get("family_event") is None:
                e.pop("family_event", None)
        self.assertEqual(family_diagnostics(without_null, {"age": 75}, source), diag)
        life["timeline"][1]["age"] = 20
        self.assertIn("birth age conflicts", " ".join(validate_family(life, {"age": 75}, source)))

    def test_duplicate_ids_dangling_links_and_unknown_event_types_fail(self):
        scenarios = [
            (record([member("child", 8), member("child", 8)]), "duplicates"),
            (record([], [event(32)]), "reference an existing member"),
            (record([member("child", 8)], [event(32, kind="mystery")]), "unsupported"),
        ]
        for life, expected in scenarios:
            with self.subTest(expected=expected):
                self.assertIn(expected, " ".join(validate_family(life, {"age": 40}, [])))

    def test_self_age_and_role_must_match_explicit_base(self):
        life = record([member("self", 39, own=True, resident=True, co_resident=True)])
        errors = " ".join(validate_family(life, {"age": 40}, counts(role="Bgift")))
        for expected in ("self age", "registered_own_child=false", "sampled household person position"):
            self.assertIn(expected, errors)
        life = record([member("self", 40, co_resident=True)], [event(1, ident="self")])
        self.assertIn("self birth", " ".join(validate_family(life, {"age": 40}, [])))

    def test_invalid_shapes_are_errors_not_crashes(self):
        for value in (True, -1, float("nan"), float("inf"), "8"):
            with self.subTest(value=value):
                life = record([member("child", value)], [event(value)])
                self.assertTrue(validate_family(life, {"age": 40}, []))
        for link in (False, 0, "", [], {}, {"type": [], "person_id": []}):
            life = record([member("child", 8)], [{"age": 32, "family_event": link}])
            self.assertTrue(validate_family(life, {"age": 40}, []))
        life = record([member("child", 8, own="yes")])
        self.assertIn("boolean or null", " ".join(validate_family(life, {"age": 40}, [])))
        life["family_accounting"]["version"] = "future"
        self.assertTrue(validate_family(life, {"age": 40}, []))

    def test_inconsistent_repeated_birth_and_nonresident_child_position_fail(self):
        life = record([member("child", 8, own=True)], [event(31), event(33)])
        self.assertIn("conflicting birth-event ages", " ".join(
            validate_family(life, {"age": 40}, counts("one"))))
        life = record([member("child", 8, resident=True, co_resident=False)])
        self.assertIn("must be co_resident", " ".join(validate_family(life, {"age": 40}, [])))

    def test_source_state_and_unit_must_not_be_guessed(self):
        life = record()
        for source in (counts("many"), counts(resident={"number": 0}),
                       [{"id": "registered_own_child_count_group", "value": "zero", "unit": "household"}]):
            with self.subTest(source=source):
                self.assertIn("unsupported count", " ".join(validate_family(life, {"age": 40}, source)))

    def test_validation_and_diagnostics_do_not_mutate_inputs(self):
        life = record([member("child", 8, own=True)], [event(32)])
        base, source = {"age": 40}, counts("one", "UB")
        before = copy.deepcopy((life, base, source))
        validate_family(life, base, source, require_schema=True)
        result = family_diagnostics(life, base, source)
        result["counts"]["own_children"]["enumerated"] = 999
        self.assertEqual((life, base, source), before)


class TimelineShapeTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]
    RUN = ROOT / "artifacts/rich/gemma_v1_broad48_checkpoint"

    def test_shape_policy_requires_a_list_even_without_family_schema(self):
        for timeline in (None, {}, "", False, 0):
            for family_schema in (False, True):
                with self.subTest(timeline=timeline, family_schema=family_schema):
                    life = record() if family_schema else {}
                    life["timeline"] = timeline
                    diag = family_diagnostics(life, {"age": 40}, [],
                                              require_timeline_shape=True)
                    self.assertEqual(diag["errors"], ["timeline must be a list"])
                    self.assertEqual(diag["status"], "invalid")
        for life in ({}, {k: v for k, v in record().items() if k != "timeline"}):
            self.assertEqual(validate_family(life, {"age": 40}, [],
                                             require_timeline_shape=True),
                             ["timeline must be a list"])

    def test_each_timeline_item_must_be_an_object(self):
        for item in (None, [], "Ett minne.", 0, False):
            with self.subTest(item=item):
                life = record(events=[item])
                self.assertEqual(validate_family(life, {"age": 40}, [],
                                                 require_timeline_shape=True),
                                 ["timeline[0] must be an object"])
                self.assertEqual(validate_family(life, {"age": 40}, []), [])

    def test_event_requires_text_but_does_not_infer_its_meaning(self):
        for value in (None, [], 5, False, "", " \t\n"):
            with self.subTest(value=value):
                life = record(events=[{"age": 1, "event": value}])
                self.assertEqual(validate_family(life, {"age": 40}, [],
                                                 require_timeline_shape=True),
                                 ["timeline[0].event must be a nonempty prose string"])
        life = record(events=[{"age": 1}])
        self.assertTrue(validate_family(life, {"age": 40}, [],
                                       require_timeline_shape=True))
        # Shape does not classify claims, infer a birth link, or reject uncommon
        # family chronology hidden in prose. That remains an editorial check.
        life = record([member("child", 20, own=True)],
                      [{"age": 32, "event": " Hans enda barn föds. "}])
        diag = family_diagnostics(life, {"age": 40}, counts("one"),
                                  require_timeline_shape=True)
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["linked_events"], 0)

    def test_empty_timeline_and_optional_null_links_remain_valid(self):
        for life in (record(), {"timeline": []}):
            self.assertEqual(validate_family(life, {"age": 40}, [],
                                             require_timeline_shape=True), [])
        life = record(events=[{"age": 20, "event": "Flyttar till en annan stad."}])
        absent = family_diagnostics(life, {"age": 40}, [],
                                    require_timeline_shape=True)
        life["timeline"][0]["family_event"] = None
        self.assertEqual(family_diagnostics(life, {"age": 40}, [],
                                           require_timeline_shape=True), absent)
        self.assertEqual(absent["timeline_shape_policy"], TIMELINE_SHAPE_POLICY)
        self.assertNotIn("timeline_shape_policy", family_diagnostics(life, {"age": 40}, []))

    def test_broad48_christer_and_camilla_nested_links_are_rejected_not_repaired(self):
        fixture = json.loads((self.ROOT / "research/rich_personas/methods/fixtures/"
                              "nested_family_event_broad48.json").read_text())
        christer = fixture["cases"][0]
        camilla = json.loads((self.RUN / "profiles/d0bb885ffed450c0ff1b9b655d2fa994.json").read_text())
        cases = [(christer["life"], christer["base"], christer["assignments"], [1]),
                 (camilla["life_record"], camilla["base"], camilla["selected_components"], [0, 1])]
        for life, base, assignments, indices in cases:
            with self.subTest(age=base["age"]):
                before = copy.deepcopy((life, base, assignments))
                legacy = family_diagnostics(life, base, assignments)
                self.assertEqual(legacy["errors"], [])
                self.assertEqual(legacy["linked_events"], 0)
                diag = family_diagnostics(life, base, assignments,
                                          require_timeline_shape=True)
                self.assertEqual(diag["status"], "invalid")
                self.assertEqual(diag["linked_events"], 0)
                self.assertEqual(diag["errors"], [
                    f"timeline[{i}].event must be a nonempty prose string; structured family "
                    f"links belong in timeline[{i}].family_event, alongside event" for i in indices])
                self.assertEqual((life, base, assignments), before)
                # An authored, correctly shaped counterfactual reveals the age
                # conflicts. This does not repair the saved generated record.
                counterfactual = copy.deepcopy(life)
                for i in indices:
                    item = counterfactual["timeline"][i]
                    item["family_event"] = item["event"]
                    item["event"] = item["description"]
                errors = validate_family(counterfactual, base, assignments,
                                         require_timeline_shape=True)
                self.assertEqual(sum("birth age conflicts" in e for e in errors), len(indices))

    def test_shape_policy_keeps_age_count_and_link_checks(self):
        for life, base, assignments, expected in (
            (record([member("child", 8, own=True)], [event(32)]),
             {"age": 40}, counts("one", "UB"), []),
            (record([member("child", None, own=True)], [event(25)]),
             {"age": 40}, counts("one"), []),
            (record([member("child", 70, own=True)], [event(20)]),
             {"age": 100, "age_is_lower_bound": True}, counts("one"), []),
            (record([member("child", 8, own=True)], [event(30)]),
             {"age": 40}, counts("two"), ["birth age conflicts", "exact sampled count"]),
            (record([], [event(32)]), {"age": 40}, [], ["existing member"]),
        ):
            with self.subTest(base=base, expected=expected):
                old = family_diagnostics(life, base, assignments)
                new = family_diagnostics(life, base, assignments,
                                         require_timeline_shape=True)
                new.pop("timeline_shape_policy")
                self.assertEqual(new, old)
                if expected:
                    for fragment in expected:
                        self.assertIn(fragment, " ".join(new["errors"]))
                else:
                    self.assertEqual(new["errors"], [])

    def test_shape_failure_does_not_suppress_separate_family_validation(self):
        life = record([member("child", 20, own=True)], [event(32)])
        life["timeline"][0]["event"] = {}
        errors = validate_family(life, {"age": 40}, counts("two"),
                                 require_timeline_shape=True)
        for fragment in ("nonempty prose string", "birth age conflicts", "exact sampled count"):
            self.assertIn(fragment, " ".join(errors))
        errors = validate_family({"timeline": [None]}, {"age": 40}, [],
                                 require_schema=True, require_timeline_shape=True)
        self.assertEqual(errors, ["timeline[0] must be an object",
                                  "family_accounting is required for this life schema"])

    def test_default_diagnostics_match_frozen_broad48_module_byte_for_byte(self):
        frozen = self.RUN / "code_snapshot/src/rich_family.py"
        spec = importlib.util.spec_from_file_location("frozen_broad48_family", frozen)
        archived = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(archived)
        profiles = sorted((self.RUN / "profiles").glob("*.json"))
        self.assertEqual(len(profiles), 37)
        records = [(p["life_record"], p["base"], p["selected_components"])
                   for p in (json.loads(path.read_text()) for path in profiles)]
        # Include early exits and malformed shapes absent from completed files.
        records.extend((life, {"age": 40}, []) for life in (
            {}, {"timeline": [None]}, {"family_accounting": None},
            {**record(), "timeline": None}, record(events=[{"event": {}}])))
        for index, (life, base, assignments) in enumerate(records):
            for require_schema in (False, True):
                with self.subTest(index=index, require_schema=require_schema):
                    old = archived.family_diagnostics(life, base, assignments,
                                                      require_schema=require_schema)
                    new = family_diagnostics(life, base, assignments,
                                             require_schema=require_schema)
                    self.assertEqual(json.dumps(new, ensure_ascii=False).encode(),
                                     json.dumps(old, ensure_ascii=False).encode())
                    self.assertEqual(validate_family(life, base, assignments,
                                                     require_schema=require_schema,
                                                     require_timeline_shape=False), old["errors"])


class FamilyPromptTests(unittest.TestCase):
    def test_archived_family_prompt_is_byte_exact_by_default(self):
        frozen = (Path(__file__).resolve().parents[1] /
                  "artifacts/rich/gemma_v1_targeted17_check/code_snapshot/src/rich_family.py")
        spec = importlib.util.spec_from_file_location("frozen_targeted17_family", frozen)
        archived = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(archived)
        self.assertEqual(FAMILY_PROMPT.encode(), archived.FAMILY_PROMPT.encode())
        self.assertEqual(family_prompt().encode(), archived.FAMILY_PROMPT.encode())
        self.assertEqual(family_prompt(explicit_timeline=False), FAMILY_PROMPT)
        self.assertTrue(family_prompt(explicit_timeline=True).startswith(FAMILY_PROMPT))

    def test_linked_example_is_valid_json_and_passes_shape_and_family_arithmetic(self):
        # The actual prompt example must be executable by the strict validator,
        # including its current-age relationship, not merely resemble JSON.
        prompt = family_prompt(explicit_timeline=True)
        self.assertEqual(prompt.count(TIMELINE_EXAMPLE_JSON), 1)
        example = json.loads(TIMELINE_EXAMPLE_JSON)
        life = record([member("r1", 10, own=True)], example["timeline"])
        before = copy.deepcopy(life)
        diag = family_diagnostics(life, {"age": 40}, counts("one", "UB"),
                                  require_schema=True, require_timeline_shape=True)
        self.assertEqual(diag["errors"], [])
        self.assertEqual(diag["checkable_linked_events"], 1)
        self.assertEqual(life, before)
        # Ordinary events need no link, and null has the same valid meaning.
        life["timeline"][1]["family_event"] = None
        self.assertEqual(family_diagnostics(life, {"age": 40}, counts("one", "UB"),
                                           require_schema=True, require_timeline_shape=True), diag)

    def test_example_distinguishes_observed_nested_shape_from_valid_sibling_link(self):
        life = record([member("r1", 10, own=True)],
                      json.loads(TIMELINE_EXAMPLE_JSON)["timeline"])
        item = life["timeline"][0]
        item["event"] = {"description": item["event"],
                         "family_event": item.pop("family_event")}
        snapshot = copy.deepcopy(life)
        errors = validate_family(life, {"age": 40}, counts("one", "UB"),
                                 require_schema=True, require_timeline_shape=True)
        self.assertEqual(errors, ["timeline[0].event must be a nonempty prose string; "
                                  "structured family links belong in "
                                  "timeline[0].family_event, alongside event"])
        self.assertEqual(life, snapshot)


if __name__ == "__main__":
    unittest.main()
