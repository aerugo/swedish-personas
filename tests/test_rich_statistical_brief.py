"""Independent semantic checks for the adjacent statistical-frame experiment.

These tests assess lossless representation and rejection of ambiguous encodings.
They do not establish literary quality or the safety of a new source estimate.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_statistical_brief import MODE, VERSION, build_brief, expand_statistics

COMMON = ("origin", "unit", "reference_period", "reference_year", "source_reference_periods")
ACTUAL_RUN = ROOT / "artifacts/rich/gemma_notes_work_v1_replay8"
ACTUAL_IDS = (
    "6ae817a8c3c32d8710723db306e19254", "b5aff478f73fa113f523f4fd1abc0d88",
    "efb5ebbcacb7983850909e61fd81a7e4", "33658f56824a4c6838be9d8328b11537",
    "a5e15371091a6fa53da2b57ed7183d46", "19a83db5769a9e637dd6ada04fcb4f97",
    "a3aa90d1d12ede6e4624d8fee800dc47", "ed32b463cbbd3a0914b255ddb9de0151",
)


def encoded(value):
    # Unlike Python ==, this distinguishes true from 1 and 1 from 1.0.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def observation(ident, rules=("scope",), **extra):
    result = {
        "id": ident, "value": "no", "origin": "empirical_assignment",
        "unit": "person", "reference_period": "past 12 months", "reference_year": 2025,
        "sv": "Ingen sådan aktivitet under de senaste tolv månaderna.", "rule_ids": list(rules),
    }
    result.update(extra)
    return result


def payload(content=None, silent=None, rules=None):
    return {
        "writer_interface_version": "fixture-interface",
        "givna_forhallanden": {"base": {"name": "Testperson", "age": 40},
                               "liv": {"household": {"members": []}, "timeline": []}},
        "berattelsematerial": [{"id": "d01", "text": "Hon läser med sin son.",
                                "anchor_ids": [], "origin": "fictional_elaboration"}],
        "prioriterade_uppgifter": [{"id": "p01", "detail_ids": ["d01"]}],
        "redaktionell_ingang": {"detalj_id": "d01", "stoff": "Hon läser med sin son."},
        "future_outer_metadata": {"values": [False, 0, None]},
        "statistiska_ramar": {
            "version": "rich-generation-context-0.3", "persona_reference_year": 2025,
            "global_rules": ["Okänt betyder inte nej.", "Raderna gäller en fiktiv person."],
            "future_frame_metadata": {"reviewed": False, "interval": [None, 2]},
            "shared_rules": rules if rules is not None else {
                "scope": "Perioden är inte hela livshistorien.",
                "z_measure": "Aktivitet är inte expertis.",
                "a_boundary": "Ingen klinisk diagnos följer av detta svar.",
                "unused": "Bevarad men oanvänd regel.",
            },
            "innehall": content if content is not None else [observation("first")],
            "endast_kontroll": silent if silent is not None else [],
        },
    }


class RichStatisticalBriefTests(unittest.TestCase):
    def assert_json_equal(self, first, second):
        self.assertEqual(encoded(first), encoded(second))

    def test_public_contract_and_only_statistical_frame_changes(self):
        self.assertEqual(MODE, "adjacent")
        self.assertEqual(VERSION, "adjacent-statistical-frames-0.1")
        original = payload()
        before = copy.deepcopy(original)
        projected = build_brief(original)
        self.assert_json_equal(original, before)
        self.assertEqual(set(projected), set(original))
        for key in original:
            if key != "statistiska_ramar":
                self.assert_json_equal(projected[key], original[key])
        frame = projected["statistiska_ramar"]
        self.assertEqual(frame["presentation_version"], VERSION)
        self.assertNotIn("shared_rules", frame)
        for key in ("version", "global_rules", "persona_reference_year", "future_frame_metadata"):
            self.assert_json_equal(frame[key], original["statistiska_ramar"][key])
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_groups_are_contiguous_and_never_cross_silent_partition(self):
        rows = [observation("a"), observation("b"),
                observation("c", origin="model_prior_assignment"), observation("d")]
        original = payload(rows, [observation("silent")])
        projected = build_brief(original)
        content = projected["statistiska_ramar"]["innehall"]
        silent = projected["statistiska_ramar"]["endast_kontroll"]
        self.assertEqual([[r["id"] for r in g["observationer"]] for g in content],
                         [["a", "b"], ["c"], ["d"]])
        self.assertEqual([[r["id"] for r in g["observationer"]] for g in silent], [["silent"]])
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_common_metadata_is_exact_and_absent_differs_from_null(self):
        absent = observation("absent")
        absent.pop("reference_year")
        rows = [absent, observation("null", reference_year=None),
                observation("integer", reference_year=2025),
                observation("string", reference_year="2025"),
                observation("float", reference_year=2025.0),
                observation("false", reference_year=False),
                observation("zero", reference_year=0),
                observation("periods_missing"),
                observation("periods_null", source_reference_periods=None),
                observation("periods_list", source_reference_periods=["2024", "2025"])]
        original = payload(rows)
        projected = build_brief(original)
        groups = projected["statistiska_ramar"]["innehall"]
        self.assertEqual(len(groups), len(rows))
        self.assertNotIn("reference_year", groups[0]["gemensam_matram"])
        self.assertIsNone(groups[1]["gemensam_matram"]["reference_year"])
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_rule_order_survives_sorted_json_serialization(self):
        rows = [observation("z_first", ("z_measure", "a_boundary")),
                observation("a_first", ("a_boundary", "z_measure"))]
        original = payload(rows)
        projected = build_brief(original)
        groups = projected["statistiska_ramar"]["innehall"]
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0]["tolkningsregler"], [
            ["z_measure", "Aktivitet är inte expertis."],
            ["a_boundary", "Ingen klinisk diagnos följer av detta svar."],
        ])
        serialized = json.loads(json.dumps(projected, ensure_ascii=False, sort_keys=True))
        self.assert_json_equal(expand_statistics(serialized), original["statistiska_ramar"])

    def test_extra_row_boundaries_and_censored_history_are_not_dropped(self):
        row = observation("history", value={"observed": False, "unobserved": [18, 40]},
                          scope="Transporterat med modellantagande.",
                          history_scope={"through_age": 18, "unobserved_later_ages": [19, 40]},
                          event_age_window=[0, 18],
                          measurement_boundary_sv="Tidigare historia är okänd.",
                          future_uncertainty={"interval": [0.1, 0.3], "known": None})
        original = payload([row])
        projected = build_brief(original)
        local = projected["statistiska_ramar"]["innehall"][0]["observationer"][0]
        for key, value in row.items():
            if key not in COMMON + ("rule_ids",):
                self.assert_json_equal(local[key], value)
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_full_assignment_fallback_stays_whole_and_separates_runs(self):
        fallback = {
            "id": "future_measure", "value": {"a": None, "b": [False, 0, "unknown"]},
            "origin": "model_prior_assignment", "unit": "household", "reference_period": "past 90 days",
            "projection": "full_assignment_fallback", "notes": ["Only a household proxy."],
            "distribution": {"conditioning": {"future_scope": [26, 65]}},
            "future_interval": {"unknown": True},
        }
        original = payload([observation("a"), fallback, observation("b")])
        projected = build_brief(original)
        groups = projected["statistiska_ramar"]["innehall"]
        self.assertEqual(len(groups), 3)
        self.assertEqual(set(groups[1]), {"oforandrad_observation"})
        self.assert_json_equal(groups[1]["oforandrad_observation"], fallback)
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_unused_rules_and_empty_partitions_survive(self):
        original = payload([], [])
        projected = build_brief(original)
        self.assertEqual(projected["statistiska_ramar"]["innehall"], [])
        self.assertEqual(projected["statistiska_ramar"]["endast_kontroll"], [])
        self.assert_json_equal(projected["statistiska_ramar"]["unused_rules"],
                               original["statistiska_ramar"]["shared_rules"])
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_zero_rule_observation_roundtrips(self):
        original = payload([observation("without_rules", ())])
        projected = build_brief(original)
        self.assert_json_equal(expand_statistics(projected), original["statistiska_ramar"])

    def test_build_and_expand_do_not_alias_their_inputs(self):
        original = payload([observation("a", future={"list": [1]})])
        projected = build_brief(original)
        projected["berattelsematerial"][0]["text"] = "Changed only the copy."
        projected["statistiska_ramar"]["innehall"][0]["observationer"][0]["future"]["list"].append(2)
        self.assertEqual(original["berattelsematerial"][0]["text"], "Hon läser med sin son.")
        self.assertEqual(original["statistiska_ramar"]["innehall"][0]["future"]["list"], [1])
        before = copy.deepcopy(projected)
        expanded = expand_statistics(projected)
        expanded["innehall"][0]["future"]["list"].append(3)
        self.assert_json_equal(projected, before)

    def test_build_rejects_missing_rules_duplicate_ids_and_reserved_metadata(self):
        cases = []
        unknown = payload([observation("a", ("missing",))]);cases.append(unknown)
        duplicate = payload([observation("same")], [observation("same")]);cases.append(duplicate)
        repeated = payload([observation("a", ("scope", "scope"))]);cases.append(repeated)
        for key in ("presentation_version", "unused_rules"):
            conflict = payload();conflict["statistiska_ramar"][key] = "already present";cases.append(conflict)
        for value in (None, True, [], {"unexpected": "shape"}):
            bad = payload();bad["statistiska_ramar"]["shared_rules"]["scope"] = value;cases.append(bad)
        for original in cases:
            with self.subTest(original=original):
                with self.assertRaises(ValueError):build_brief(original)

    def test_expand_rejects_missing_unknown_version_and_non_list_partition(self):
        for version in (None, "future-version", 1):
            bad = build_brief(payload())
            if version is None:bad["statistiska_ramar"].pop("presentation_version")
            else:bad["statistiska_ramar"]["presentation_version"] = version
            with self.subTest(version=version):
                with self.assertRaises(ValueError):expand_statistics(bad)
        bad = build_brief(payload());bad["statistiska_ramar"]["innehall"] = {}
        with self.assertRaises(ValueError):expand_statistics(bad)

    def test_expand_rejects_common_field_and_rule_id_collisions(self):
        for key, value in (("origin", "empirical_assignment"), ("reference_year", 2025),
                           ("rule_ids", ["scope"])):
            bad = build_brief(payload())
            bad["statistiska_ramar"]["innehall"][0]["observationer"][0][key] = value
            with self.subTest(key=key):
                with self.assertRaises(ValueError):expand_statistics(bad)

    def test_expand_rejects_mixed_incomplete_or_empty_blocks(self):
        bads = []
        mixed = build_brief(payload())
        mixed["statistiska_ramar"]["innehall"][0]["oforandrad_observation"] = observation("injected")
        bads.append(mixed)
        for key in ("gemensam_matram", "tolkningsregler", "observationer"):
            missing = build_brief(payload());missing["statistiska_ramar"]["innehall"][0].pop(key);bads.append(missing)
        empty = build_brief(payload());empty["statistiska_ramar"]["innehall"][0]["observationer"] = [];bads.append(empty)
        absent_scope = build_brief(payload());absent_scope["statistiska_ramar"]["innehall"][0]["gemensam_matram"].pop("unit");bads.append(absent_scope)
        for bad in bads:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):expand_statistics(bad)

    def test_expand_rejects_rule_definition_conflicts_and_bad_pairs(self):
        original = payload([observation("a"), observation("b", origin="model_prior_assignment")])
        conflict = build_brief(original)
        conflict["statistiska_ramar"]["innehall"][1]["tolkningsregler"][0][1] = "Contradictory definition."
        with self.assertRaises(ValueError):expand_statistics(conflict)
        conflict = build_brief(original)
        conflict["statistiska_ramar"]["unused_rules"]["scope"] = "Contradictory unused definition."
        with self.assertRaises(ValueError):expand_statistics(conflict)
        for rules in ({"scope": "Wrong encoding"}, [["scope"]], [["scope", False]],
                      [["scope", "one"], ["scope", "one"]], [[None, "text"]]):
            bad = build_brief(payload());bad["statistiska_ramar"]["innehall"][0]["tolkningsregler"] = rules
            with self.subTest(rules=rules):
                with self.assertRaises(ValueError):expand_statistics(bad)

    def test_expand_rejects_duplicate_observation_ids_across_partitions(self):
        bad = build_brief(payload([observation("same")], [observation("different")]))
        bad["statistiska_ramar"]["endast_kontroll"][0]["observationer"][0]["id"] = "same"
        with self.assertRaises(ValueError):expand_statistics(bad)

    def test_expand_rejects_malformed_fallbacks_and_unused_rule_overlap(self):
        for fallback in (None, False, [], {}, observation("not_a_fallback")):
            bad = build_brief(payload())
            bad["statistiska_ramar"]["innehall"] = [{"oforandrad_observation": fallback}]
            with self.subTest(fallback=fallback):
                with self.assertRaises(ValueError):expand_statistics(bad)
        bad = build_brief(payload())
        bad["statistiska_ramar"]["unused_rules"]["scope"] = "Perioden är inte hela livshistorien."
        with self.assertRaises(ValueError):expand_statistics(bad)

    def test_non_json_numbers_are_rejected_without_coercion(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_brief(payload([observation("invalid", value=value)]))

    @unittest.skipUnless(ACTUAL_RUN.is_dir(), "Archived same-eight inputs are not available")
    def test_all_eight_original_payloads_roundtrip_and_preserve_every_other_role(self):
        fallback_count = 0
        for pid in ACTUAL_IDS:
            path = ACTUAL_RUN / "stages" / pid / "prose.attempt1.json"
            record = json.loads(path.read_text())
            original = json.loads(record["receipt"]["request"]["messages"][1]["content"])
            before = copy.deepcopy(original)
            with self.subTest(person=pid):
                projected = build_brief(original)
                self.assert_json_equal(original, before)
                self.assertEqual(set(projected), set(original))
                for key in original:
                    if key != "statistiska_ramar":
                        self.assert_json_equal(projected[key], original[key])
                # Root's request digests and some serializers sort object keys.
                serialized = json.loads(json.dumps(projected, ensure_ascii=False, sort_keys=True))
                expanded = expand_statistics(serialized)
                self.assert_json_equal(expanded, original["statistiska_ramar"])
                for part in ("innehall", "endast_kontroll"):
                    for row in original["statistiska_ramar"][part]:
                        if row.get("projection") == "full_assignment_fallback":
                            fallback_count += 1
                            wrappers = [g["oforandrad_observation"] for g in
                                        projected["statistiska_ramar"][part]
                                        if "oforandrad_observation" in g]
                            self.assertTrue(any(encoded(row) == encoded(item) for item in wrappers))
        self.assertEqual(fallback_count, 21)  # Liam's unreviewed child-leisure measures.


if __name__ == "__main__":
    unittest.main()
