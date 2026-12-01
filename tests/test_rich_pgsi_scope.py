"""PGSI presentation cannot turn a screening band into diagnosis absence."""
import copy
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rich_context import VERSION, VERSION_PRECISE, project_components
from rich_health_crime import (HealthCrimeSampler, PGSI_DIAGNOSIS_SCOPE,
                               PGSI_SEMANTICS_VERSION, PGSI_VALUE_LABELS)
from rich_salience import anchor_selection, passage_selection, prompt_selection
from rich_styleguide import build_payload


IDENT = "gambling_participation_and_risk"
LEGACY_LABELS = {
    **PGSI_VALUE_LABELS,
    "pgsi_1_2": "har spelat om pengar och svaren ger PGSI 1–2, viss risk; ingen beroendediagnos",
    "pgsi_3_7": "har spelat om pengar och svaren ger PGSI 3–7, förhöjd risk; ingen klinisk diagnos",
    "pgsi_8_plus": "har spelat om pengar och svaren ger PGSI 8 eller mer, problemnivå enligt screeningen; ingen klinisk diagnos",
}


class ConstantDraw:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class PGSIScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = HealthCrimeSampler()
        cls.base = {"uuid": "pgsi-scope-regression", "name": "Testperson", "age": 40,
                    "sex": "Man", "grounded_dossier": {"population_reference_year": 2025,
                                                          "assignments": []}}
        cls.spec = next(c for c in cls.sampler.components if c["id"] == IDENT)

    def assignment(self, state):
        distribution = self.sampler.distribution(self.spec, 40, "Män")
        cumulative = 0
        for value, probability in distribution["probabilities"].items():
            if value == state:
                draw = cumulative + probability / 2
                break
            cumulative += probability
        result = self.sampler.sample(self.base, ConstantDraw(draw))
        row = next(a for a in result["assignments"] if a["id"] == IDENT)
        self.assertEqual(row["value"], state)
        return row

    def legacy(self, row):
        previous = copy.deepcopy(row)
        previous.pop("measurement_semantics_version")
        previous["value_sv"] = LEGACY_LABELS[previous["value"]]
        previous["value_labels"] = copy.deepcopy(LEGACY_LABELS)
        previous["notes"].remove(PGSI_DIAGNOSIS_SCOPE)
        return previous

    def test_all_five_states_keep_real_source_rates_and_scoped_diagnosis_unknown(self):
        expected = {"no_gambling": 42.36, "gambling_score_zero": 49.08,
                    "pgsi_1_2": 5.28, "pgsi_3_7": 2.55, "pgsi_8_plus": .73}
        for state in expected:
            with self.subTest(state=state):
                row = self.assignment(state)
                self.assertEqual(row["distribution"]["raw_percent"], expected)
                self.assertEqual(row["reference_period"], "past 12 months")
                self.assertEqual(row["reference_year"], 2025)
                self.assertEqual(row["source_ids"], ["can_vok_2025"])
                self.assertEqual(row["measurement_semantics_version"], PGSI_SEMANTICS_VERSION)
                self.assertEqual(row["value_sv"], PGSI_VALUE_LABELS[state])
                self.assertIn(PGSI_DIAGNOSIS_SCOPE, row["notes"])
                for precise in (False, True):
                    projection = project_components([row], 2025, precise=precise)
                    item = projection["items"][0]
                    self.assertEqual(item["value"], state)
                    self.assertEqual(item["measurement_semantics_version"], PGSI_SEMANTICS_VERSION)
                    self.assertEqual(projection["shared_rules"]["pgsi_diagnosis_scope"], PGSI_DIAGNOSIS_SCOPE)
                    self.assertNotIn("ingen beroendediagnos", item["sv"])
                    self.assertNotIn("ingen klinisk diagnos", item["sv"])
                    self.assertIn("Klinisk diagnosstatus är inte tilldelad", PGSI_DIAGNOSIS_SCOPE)
        self.assertEqual([c["eligible_population"] for c in self.sampler.components if c["id"] == IDENT],
                         [{"minimum_age": 18, "maximum_age": 84}])

    def test_labels_do_not_reroll_emphasis_or_change_eligibility(self):
        for state in PGSI_VALUE_LABELS:
            row = self.assignment(state)
            old = self.legacy(row)
            for seed in (0, 7, 2026112901):
                new_plan = anchor_selection(self.base, [row], seed)
                old_plan = anchor_selection(self.base, [old], seed)
                for new, previous in zip(new_plan["candidates"], old_plan["candidates"]):
                    # Content and its source hash legitimately change; draws,
                    # probabilities, rarity, eligibility and selection do not.
                    self.assertEqual({k: v for k, v in new.items() if k not in ("content", "assignment_hashes")},
                                     {k: v for k, v in previous.items() if k not in ("content", "assignment_hashes")})
                if state == "no_gambling":
                    self.assertEqual(new_plan["selected"], [])
        negative = self.sampler.sample({**self.base, "age": 17}, random.Random(1))
        self.assertNotIn(IDENT, {a["id"] for a in negative["assignments"]})

    def test_unmarked_archived_projection_and_priority_remain_unchanged(self):
        old = self.legacy(self.assignment("pgsi_1_2"))
        before = copy.deepcopy(old)
        archived_plan = anchor_selection(self.base, [old], 7)
        saved_plan = copy.deepcopy(archived_plan)
        saved_priority = prompt_selection(archived_plan)
        for precise, version in ((False, VERSION), (True, VERSION_PRECISE)):
            projection = project_components([old], 2025, precise=precise)
            self.assertEqual(projection["version"], version)
            self.assertNotIn("pgsi_diagnosis_scope", projection["shared_rules"])
            self.assertNotIn("measurement_semantics_version", projection["items"][0])
            self.assertEqual(projection["items"][0]["sv"],
                             old["label_sv"] + ": " + LEGACY_LABELS["pgsi_1_2"] +
                             " (under de senaste tolv månaderna).")
        self.assertEqual(old, before)
        self.assertEqual(archived_plan, saved_plan)
        self.assertEqual(prompt_selection(archived_plan), saved_priority)

    def test_unknown_contract_scope_or_state_keeps_full_fallback(self):
        for change in ({"measurement_semantics_version": "future-version"},
                       {"measurement_semantics_version": None},
                       {"measurement_semantics_version": []},
                       {"reference_period": "lifetime"}, {"unit": "household"},
                       {"value": "clinical_diagnosis"}):
            row = {**self.assignment("pgsi_1_2"), **change}
            before = copy.deepcopy(row)
            for precise in (False, True):
                projection = project_components([row], precise=precise)
                item = projection["items"][0]
                self.assertEqual(item["projection"], "full_assignment_fallback")
                self.assertEqual({k: item[k] for k in row}, row)
                self.assertEqual(projection["shared_rules"], {})
            self.assertEqual(row, before)

    def test_writer_keeps_editable_material_and_new_measurement_in_both_roles(self):
        row = self.assignment("pgsi_1_2")
        before = copy.deepcopy(row)
        # Actual problematic Martin material: retain it as editable fiction.
        # Correcting input semantics is not a prose repair or a harm mandate.
        life = {"preferred_name": "Testperson", "timeline": [], "details": [{
            "id": "d12", "text": "Han har periodvis spelat på några onlinecasinon, men håller det på en nivå där det är en sporadisk utgift snarare än ett problem.",
            "anchor_ids": [IDENT], "origin": "fictional_elaboration", "significance": "supporting"}]}
        original_life = copy.deepcopy(life)
        # Choose a seed in a bounded fixture search, never alter the probabilities.
        seed = next(s for s in range(100) if anchor_selection(self.base, [row], s)["selected"])
        anchors = anchor_selection(self.base, [row], seed)
        passages = passage_selection(self.base["uuid"], life, anchors, seed)
        archived_decisions = copy.deepcopy((anchors, passages))
        payload = build_payload(self.base, [row], life, anchors, passages, precise=True)
        priority = payload["prioriterade_uppgifter"][0]["content"]
        self.assertIn(PGSI_VALUE_LABELS["pgsi_1_2"], priority)
        self.assertNotIn("ingen beroendediagnos", priority)
        self.assertIn("pgsi_diagnosis_scope", payload["statistiska_ramar"]["shared_rules"])
        self.assertEqual(payload["berattelsematerial"][0]["text"], life["details"][0]["text"])
        self.assertEqual(payload["givna_forhallanden"]["liv"], {k: v for k, v in life.items() if k != "details"})
        self.assertEqual(life, original_life)
        self.assertEqual(row, before)
        self.assertEqual((anchors, passages), archived_decisions)


if __name__ == "__main__":
    unittest.main()
