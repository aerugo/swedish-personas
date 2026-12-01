"""Semantic boundaries of the experimental, offline generation projection."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_context import (VERSION, VERSION_PRECISE, base_measurement_notes,
                          measure_run, project_components, size_counts)


def assignment(ident, value="no", **extra):
    item = {"id": ident, "label_sv": "Testmått", "value": value,
            "value_sv": value, "origin": "empirical_assignment", "unit": "person",
            "reference_period": "current", "reference_year": 2025,
            "source_ids": ["test_source"], "draw": .2,
            "distribution": {"probabilities": {"yes": .3, "no": .7},
                             "source_cells": [{"cell": "B4", "source_url": "https://example.test/"}]},
            "notes": ["Original evidence caveat."]}
    item.update(extra)
    return item


def semantics(projected):
    return " ".join(projected["global_rules"] + list(projected["shared_rules"].values()) +
                    [item.get("sv", "") for item in projected["items"]])


class RichContextTests(unittest.TestCase):
    def test_education_duration_is_not_a_school_leaving_age(self):
        # The control writer changed fewer than nine school years to leaving
        # school before age nine; the base and fictional timeline must stay free
        # to express a different, compatible leaving age.
        base = {"age": 40, "education_level": "förgymnasial utbildning kortare än 9 år"}
        before = copy.deepcopy(base)
        notes = base_measurement_notes(base)
        self.assertEqual(notes[0]["id"], "base:education_level")
        self.assertEqual(notes[0]["value"], base["education_level"])
        self.assertEqual(notes[0]["duration"]["upper_exclusive"], 9)
        self.assertIn("inte personens ålder", notes[0]["meaning_sv"])
        self.assertIn("Förenlig utbildningshistoria", notes[0]["not_measured_sv"])
        notes[0]["duration"]["upper_exclusive"] = 100
        self.assertEqual(base_measurement_notes(base)[0]["duration"]["upper_exclusive"], 9)
        self.assertEqual(base, before)
        postsecondary = base_measurement_notes({"education_level": "eftergymnasial utbildning, 3 år eller mer"})
        self.assertEqual(postsecondary[0]["duration"]["lower_inclusive"], 3)
        self.assertIn("på angiven nivå", postsecondary[0]["duration"]["unit_sv"])
        for value in (None, {}, "future unreviewed education category"):
            self.assertEqual(base_measurement_notes({"education_level": value}), [])
        missing = base_measurement_notes({"education_level": "uppgift om utbildningsnivå saknas"})
        self.assertIn("betyder inte att personen saknar utbildning", missing[0]["meaning_sv"])
        self.assertNotIn("duration", missing[0])

    def test_precise_projection_clarifies_measured_access_and_thresholds(self):
        rows = [assignment("ulf_E224", "yes", reference_period="current circumstances or affordability"),
                assignment("ulf_E216", "yes", reference_period="current circumstances or affordability"),
                assignment("health_good_general_health", "does_not_meet_measure", reference_period="current self-report"),
                assignment("alcohol_use_and_screen", "weekly_below_screen", reference_period="past 12 months"),
                assignment("gambling_participation_and_risk", "pgsi_1_2", reference_period="past 12 months")]
        before = copy.deepcopy(rows)
        legacy = project_components(rows)
        precise = project_components(rows, precise=True)
        self.assertEqual(legacy["version"], VERSION)
        self.assertEqual(precise["version"], VERSION_PRECISE)
        self.assertEqual(legacy["global_rules"], precise["global_rules"])
        self.assertNotIn("car_access", legacy["shared_rules"])
        self.assertIn("tillgång till bil", precise["items"][0]["sv"])
        self.assertIn("En sambos bil", precise["shared_rules"]["car_access"])
        self.assertIn("vegetariskt alternativ varannan dag", precise["items"][1]["sv"])
        self.assertIn("varken bra eller mycket bra", precise["items"][2]["sv"])
        self.assertIn("inte tilldelat", precise["items"][2]["sv"])
        self.assertIn("Bruk är tilldelat", precise["items"][3]["measurement_boundary_sv"])
        self.assertIn("tidigare spelhistoria", precise["items"][4]["measurement_boundary_sv"])
        for raw, projected in zip(rows, precise["items"]):
            for field in ("id", "value", "origin", "unit", "reference_period", "reference_year"):
                self.assertEqual(raw[field], projected[field])
        for rule in ("food", "screen", "gambling", "general_health"):
            self.assertEqual(legacy["shared_rules"][rule], precise["shared_rules"][rule])
        self.assertEqual(rows, before)

    def test_precise_negative_and_unknown_states_do_not_gain_positive_facts(self):
        rows = [assignment("ulf_E224", "no", reference_period="current circumstances or affordability"),
                assignment("ulf_E216", "no", reference_period="current circumstances or affordability"),
                assignment("health_good_general_health", "meets_measure", reference_period="current self-report")]
        items = project_components(rows, precise=True)["items"]
        self.assertIn("Uppger inte att", items[0]["sv"])
        self.assertIn("Uppger inte kostnadshindret", items[1]["sv"])
        self.assertIn("bra eller mycket bra", items[2]["sv"])
        self.assertIn("vilket av dessa svar är inte tilldelat", items[2]["sv"])
        for ident in ("ulf_E224", "ulf_E216", "health_good_general_health", "gambling_participation_and_risk"):
            row = assignment(ident, "future_new_state", reference_period="past 90 days")
            result = project_components([row], precise=True)
            self.assertEqual(result["items"], project_components([row])["items"])
            self.assertEqual(result["shared_rules"], {})
            self.assertNotIn("measurement_boundary_sv", result["items"][0])

    def test_unknown_family_is_conservative_and_never_mutates_source(self):
        notes = ["Only a household proxy, not a person's diagnosis.",
                 "Statistical note with exact 0.04321 probability: do not filter this automatically."]
        original = [assignment("future_measure", {"a": None, "b": [0, "unknown"]},
                    notes=notes, narrative_policy="Unknown is not no.", measurement_note="Prior 90 days.",
                    definition={"unit": "household"}, conditioning={"unsupported_scope": True},
                    future_interval={"uncensored_ages": [18, 25]},
                    distribution={"conditioning": {"future_censored_interval": [26, 65]}})]
        snapshot = copy.deepcopy(original)
        projected = project_components(original, reference_year=2025)
        item = projected["items"][0]
        self.assertEqual(item["projection"], "full_assignment_fallback")
        for key in ("id", "value", "origin", "unit", "reference_period", "notes",
                    "narrative_policy", "measurement_note", "definition", "conditioning",
                    "future_interval", "distribution"):
            self.assertEqual(item[key], original[0][key])
        item["notes"].append("changed only projection")
        item["value"]["b"].append("independent copy")
        self.assertEqual(original, snapshot)

    def test_all_five_frequency_bounds_and_no_narrow_activity_inflation(self):
        required = {
            "at_least_weekly": ("minst varje vecka",),
            "monthly_less_than_weekly": ("minst varje månad", "mer sällan än varje vecka"),
            "quarterly_less_than_monthly": ("minst varje kvartal", "mer sällan än varje månad"),
            "yearly_less_than_quarterly": ("minst en gång", "mer sällan än varje kvartal"),
            "none_in_year": ("ingen gång",),
        }
        for value, phrases in required.items():
            with self.subTest(value=value):
                projected = project_components([assignment("som_nature_reserve", value,
                     label_sv="Besök i naturreservat", reference_period="past 12 months")])
                sentence = projected["items"][0]["sv"]
                for phrase in phrases:
                    self.assertIn(phrase, sentence)
                self.assertIn("under de senaste tolv månaderna", sentence)
                self.assertIn("naturvistelse ökar inte automatiskt besök i naturreservat", semantics(projected))
                self.assertIn("inte ett exakt schema", semantics(projected))
        for change in ({"value": "twice_monthly"}, {"reference_period": "lifetime"}):
            row = assignment("som_nature_reserve", "at_least_weekly", reference_period="past 12 months")
            row.update(change)
            result = project_components([row])["items"][0]
            self.assertEqual(result["projection"], "full_assignment_fallback")
            self.assertEqual(result["notes"], row["notes"])

    def test_tobacco_current_nonuse_does_not_choose_never_or_former(self):
        for ident in ("smoking_current", "snus_current", "vaping_current"):
            for value in ("daily", "occasional", "not_current"):
                with self.subTest(ident=ident, value=value):
                    row = assignment(ident, value, reference_period="current self-report")
                    projected = project_components([row])
                    self.assertEqual(projected["items"][0]["value"], value)
                    self.assertIn("Inte nu betyder inte aldrig prövat", semantics(projected))
                    self.assertIn("eller säkert före detta bruk", semantics(projected))
        projected = project_components([assignment("smoking_current", "never_smoked")])
        self.assertEqual(projected["items"][0]["projection"], "full_assignment_fallback")

    def test_food_and_holiday_preserve_equivalents_and_friend_stays(self):
        projected = project_components([
            assignment("ulf_E216", "yes", reference_period="current circumstances or affordability"),
            assignment("ulf_E223", "yes", reference_period="current circumstances or affordability"),
            assignment("ulf_F556", "no", reference_year=2022, reference_period="past 12 months")])
        text = semantics(projected)
        self.assertIn("vegetariskt alternativ varannan dag", text)
        self.assertIn("Vegetarisk kost i sig uppfyller inte bristmåttet", text)
        self.assertIn("en vecka borta per år", text)
        self.assertIn("även att bo hos vänner eller släktingar", text)
        self.assertIn("minst en veckas semester borta, i Sverige eller utomlands", text)
        self.assertIn("inte inga kortresor", text)
        self.assertIn("historisk (2022)", text)
        self.assertEqual(projected["items"][2]["reference_year"], 2022)
        self.assertIn("betalningsförmåga, inte en observerad resa", text)

    def test_resource_negative_is_not_wealth_and_source_revision_falls_back(self):
        projected = project_components([
            assignment("ulf_E640", "yes", reference_period="current circumstances or affordability"),
            assignment("ulf_E218", "no", reference_period="current circumstances or affordability")])
        text = semantics(projected)
        for required in ("inom en månad", "14 000 kronor", "utan lån eller hjälp", "ersätta slitna kläder med nya"):
            self.assertIn(required, text)
        self.assertIn("nej till detta hinder", projected["items"][1]["sv"])
        self.assertIn("inte ett inkomstbelopp", text)
        for ident in ("ulf_E640", "ulf_F556"):
            row = assignment(ident, reference_year=2030, notes=["Revised source definition retained in full."])
            result = project_components([row])["items"][0]
            self.assertEqual(result["projection"], "full_assignment_fallback")
            self.assertEqual(result["notes"], row["notes"])

    def test_screening_diagnosis_and_periods_stay_separate(self):
        projected = project_components([
            assignment("alcohol_use_and_screen", "weekly_screen_positive", reference_period="past 12 months"),
            assignment("drug_use_and_screen", "no_reported_use", reference_period="past 12 months"),
            assignment("gambling_participation_and_risk", "pgsi_8_plus", reference_period="past 12 months"),
            assignment("health_depression_doctor_history", "does_not_meet_measure", reference_period="past 12 months"),
            assignment("health_good_mental_wellbeing", "meets_measure", reference_period="past two weeks")])
        text = semantics(projected)
        for required in ("inte kliniskt fastställda diagnoser", "minst två självrapporterade DSM-5-kriterier",
                         "inte livslång nykterhet", "utesluter läkemedel använda enligt ordination",
                         "inte beroendediagnoser", "läkares depressionsdiagnos under senaste tolv månaderna",
                         "Ett negativt årsutfall lämnar tidigare historia öppen", "senaste två veckorna"):
            self.assertIn(required, text)
        self.assertEqual(projected["items"][-1]["reference_period"], "past two weeks")

    def test_below_cutoff_states_keep_use_without_asserting_no_impact(self):
        # Regression scope: Anneli's old life material changed a below-cutoff
        # drug screen into an assertion of no effect on daily life. All these
        # use states must retain the same warning as positive screens. This
        # checks the prompt input, not whether a model obeys the warning.
        cases = (
            ("alcohol_use_and_screen", "less_weekly_below_screen"),
            ("alcohol_use_and_screen", "weekly_below_screen"),
            ("drug_use_and_screen", "use_below_screen"),
        )
        for ident, state in cases:
            with self.subTest(ident=ident, state=state):
                source = assignment(ident, state, reference_period="past 12 months")
                before = copy.deepcopy(source)
                projected = project_components([source])
                item = projected["items"][0]
                self.assertNotIn("projection", item)
                self.assertEqual(item["value"], state)
                self.assertEqual(item["reference_period"], "past 12 months")
                self.assertIn("screen", item["rule_ids"])
                self.assertIn("Under gränsen bevisar inte frånvaro av problem eller påverkan",
                              semantics(projected))
                self.assertIn("inte kliniskt fastställda diagnoser", semantics(projected))
                self.assertEqual(source, before)

    def test_household_and_own_children_are_distinct_open_counts(self):
        projected = project_components([
            assignment("household_person_position", {"household_type": "ÖMB25", "position": "BBarn"}, reference_period="31 December 2025"),
            assignment("household_resident_child_count_group", "M3+B", unit="person_in_household", reference_period="31 December 2025"),
            assignment("registered_own_child_count_group", "four_or_more", origin="model_prior_assignment", reference_period="2018; 2025"),
            assignment("childlessness_by_age", "yes", reference_period="registered parenthood status in 2023")])
        text = semantics(projected)
        for required in ("gifta kan bo isär", "hemmaboende vuxna", "inkluderar den fokala personen",
                         "inte egna barn totalt", "3+ är öppet, inte exakt tre", "Fyra eller fler är öppet",
                         "inte boende barn", "Styvbarn/socialt föräldraskap", "inte frivillig barnlöshet",
                         "ersätter aldrig personens exakta ålder"):
            self.assertIn(required, text)
        self.assertEqual(projected["items"][0]["value"], {"household_type": "ÖMB25", "position": "BBarn"})
        self.assertEqual(projected["items"][2]["origin"], "model_prior_assignment")

    def test_migration_is_cumulative_and_unknown_ground_is_not_negative_history(self):
        row = assignment("migration_residence_history", {"years_in_sweden": "640", "latest_residence_ground": "190"},
                         unit="foreign_born_person", reference_period="2025")
        projected = project_components([row])
        text = semantics(projected)
        for required in ("sammanlagd folkbokförd tid över alla vistelser", "inte tid sedan första ankomst",
                         "SENASTE registrerade bosättningsgrund", "inte hela migrationshistorien",
                         "bevisar inte avsaknad av flyktingerfarenhet", "Ingen bosättningsgrund fastställer trauma",
                         "Födelseland är inte medborgarskap, etnicitet, religion, modersmål"):
            self.assertIn(required, text)
        self.assertEqual(projected["items"][0]["value"], row["value"])

    def test_life_history_scope_and_censoring_survive_metadata_removal(self):
        crime = assignment("crime_recorded_lagforing_history", "no", origin="model_prior_assignment",
            reference_period="recorded decisions from age 15 through age 45, source cohort 1974 (1989–2019); later history unknown", reference_year=2023,
            distribution={"conditioning": {"through_age": 45, "persona_history_years": [1989, 2019],
                "age": 51, "birth_year": 1974, "source_birth_year": 1974, "source_decision_years": [1989, 2019],
                "unobserved_later_ages": [46, 51], "prior_reasons": ["Residence at 15 proxy."]}})
        loss = assignment("parental_loss_by_age18", "none", origin="model_prior_assignment",
            reference_period="birth cohorts 1975,1985,1995,2005 observed through 2023",
            event_age_window=[0, 18], conditioning={"scope_transport": True},
            source_reference_periods={"scb_four_cohorts": "1975,1985,1995,2005"})
        projected = project_components([crime, loss])
        self.assertEqual(projected["items"][0]["history_scope"], {
            "through_age": 45, "persona_history_years": [1989, 2019], "unobserved_later_ages": [46, 51]})
        self.assertEqual(projected["items"][1]["event_age_window"], [0, 18])
        for item in projected["items"]:
            self.assertIn("inte direkt uppmätt", item["scope"])
            self.assertNotIn("distribution", item)
        text = semantics(projected)
        self.assertIn("Negativt registerutfall betyder inte aldrig begått brott", text)
        self.assertIn("inte automatiskt fängelse eller en dom i domstol", text)
        self.assertIn("betyder inte att båda föräldrarna lever nu", text)

    def test_identity_practice_and_household_assets_do_not_spill_to_relatives(self):
        projected = project_components([
            assignment("church_of_sweden_membership", "yes", reference_period="year-end 2025"),
            assignment("weekly_prayer", "not_reported_yes", reference_period="past 12 months"),
            assignment("monthly_religious_attendance", "not_reported_yes", reference_period="past 12 months"),
            assignment("household_pet_dog", "yes", unit="household", reference_period="2024"),
            assignment("household_boat_inventory", [{"type": "cabin_sail_or_motorsailer", "condition": "seaworthy", "type_sv": "ruffad segelbåt eller motorseglare"}],
                       origin="model_prior_assignment", unit="boat_objects_in_household", reference_period="2025"),
            assignment("boat_ownership_use_relationship", "household_ownership_without_reported_recent_use", unit="person_in_household", reference_period="2025")])
        text = semantics(projected)
        for required in ("fastställer inte föräldrarnas medlemskap/tro", "betyder inte att personen aldrig ber",
                         "betyder inte aldrig", "inte ensamt personligt ägande", "Beståndet är modellerade objekt",
                         "verkligt antal är öppet", "Ingen användning under året bevisar inte avsaknad av tillgång"):
            self.assertIn(required, text)
        self.assertNotIn("projection", projected["items"][-1])
        self.assertIn("har inte rapporterat vistelse", projected["items"][-1]["sv"])

    def test_provenance_is_kept_and_disabled_or_duplicate_rows_are_rejected(self):
        row = assignment("smoking_current", "occasional", origin="model_plausibility_edit", reference_period="current self-report")
        original = copy.deepcopy(row)
        result = project_components([row])["items"][0]
        self.assertEqual(result["origin"], "model_plausibility_edit")
        self.assertEqual(row, original)
        self.assertNotIn("projection", result)
        for rows in ([row, row], [assignment("unknown", enabled=False)], [{"id": "incomplete"}]):
            with self.assertRaises(ValueError):
                project_components(rows)

    def test_boat_club_membership_belongs_to_an_unspecified_household_member(self):
        for state in ("yes", "no"):
            projected = project_components([assignment("boat_club_household", state,
                unit="boat_owning_household", reference_period="2025")])
            self.assertNotIn("projection", projected["items"][0])
            self.assertNotIn("membership", projected["shared_rules"])
            text = semantics(projected)
            self.assertIn("om någon i det båtägande hushållet är medlem", text)
            self.assertIn("Vilken hushållsmedlem det är är inte känt", text)
            self.assertIn("inte automatiskt den fokala personen medlemskap", text)

    def test_changed_measurement_states_windows_and_units_keep_new_semantics(self):
        cases = [
            assignment("alcohol_use_and_screen", "clinical_diagnosis", reference_period="past 12 months"),
            assignment("drug_use_and_screen", "no_use", reference_period="past 12 months"),
            assignment("health_depression_doctor_history", "no", reference_period="past 12 months"),
            assignment("health_good_mental_wellbeing", "yes", reference_period="past two weeks"),
            assignment("smoking_current", "not_current", reference_period="lifetime"),
            assignment("boat_ownership_use_relationship", "no_household_ownership_and_recent_use",
                       unit="person_in_household", reference_period="past 90 days"),
            assignment("household_resident_child_count_group", "M3+B", unit="family",
                       reference_period="31 December 2025"),
            assignment("household_person_position", {"household_type": "ÖMB25", "position": "BBarn", "new_dependency": "x"},
                       reference_period="31 December 2025"),
            assignment("migration_residence_history", {"years_in_sweden": "640", "latest_residence_ground": "new_ground"},
                       unit="foreign_born_person", reference_period="2025"),
            assignment("parental_loss_by_age18", "none", event_age_window=[0, 19],
                       reference_period="birth cohorts 1975,1985,1995,2005 observed through 2023"),
        ]
        for row in cases:
            row["notes"] = ["This revised measure has new semantics which must survive unchanged."]
            row["new_nested_scope"] = {"censored": [50, 80]}
            before = copy.deepcopy(row)
            with self.subTest(ident=row["id"], value=row["value"]):
                projected = project_components([row])
                item = projected["items"][0]
                self.assertEqual(item["projection"], "full_assignment_fallback")
                self.assertEqual(projected["shared_rules"], {})
                for field, value in before.items():
                    self.assertEqual(item[field], value)
                item["new_nested_scope"]["censored"].append(90)
                self.assertEqual(row, before)


class FixedCohortContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_dir = ROOT / "artifacts/rich/dev05_connected16"
        if not (cls.run_dir / "sampled.json").exists():
            raise unittest.SkipTest("Development snapshot is not distributed with this checkout")
        cls.rows = json.loads((cls.run_dir / "sampled.json").read_text())

    def test_every_actual_selected_assignment_and_scope_is_preserved(self):
        seen = set()
        for row in self.rows:
            candidate_path = self.run_dir / "stages" / row["id"] / "candidates.json"
            if candidate_path.exists():
                candidates = json.loads(candidate_path.read_text())
                selected = candidates[candidates["selected"]]
            else:
                selected = row["components"]["assignments"]
            original = copy.deepcopy(selected)
            projected = project_components(selected, 2025)
            self.assertEqual(len(projected["items"]), len(selected))
            for before, after in zip(selected, projected["items"]):
                seen.add(before["id"])
                for field in ("id", "value", "origin", "unit", "reference_period"):
                    self.assertEqual(after[field], before[field])
                for field in ("reference_year", "source_reference_periods", "event_age_window"):
                    if before.get(field) is not None:
                        self.assertEqual(after[field], before[field])
                if "projection" in after:
                    self.assertEqual(after["notes"], before.get("notes", []))
                else:
                    self.assertTrue(after["sv"])
                    self.assertTrue(after["rule_ids"])
                    self.assertTrue(all(r in projected["shared_rules"] for r in after["rule_ids"]))
                if "projection" not in after:
                    for removed in ("distribution", "draw", "source_ids", "resource_sampling"):
                        self.assertNotIn(removed, after)
            self.assertEqual(selected, original)
        self.assertEqual(len(self.rows), 16)
        self.assertGreaterEqual(len(seen), 130)

    def test_measurement_uses_same_selected_components_and_labels_real_units(self):
        measured = measure_run(self.run_dir)
        self.assertEqual(measured["n"], 16)
        self.assertIn("not tokenizer counts", measured["interpretation"])
        for side in ("before", "after"):
            for unit in ("characters", "whitespace_words"):
                self.assertEqual(measured["totals"][side][unit], sum(r[side][unit] for r in measured["people"]))
        for unit, fraction in measured["reduction_fraction"].items():
            self.assertAlmostEqual(fraction, 1 - measured["totals"]["after"][unit] / measured["totals"]["before"][unit])
        # A failed size target is an experiment result, not a reason to omit facts.
        self.assertGreater(measured["totals"]["after"]["characters"], 0)
        value = {"sv": "Åsa läser böcker"}
        serialized = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(size_counts(value), {"characters": len(serialized), "whitespace_words": len(serialized.split())})

    def test_default_projection_is_identical_to_frozen_pre_precision_code(self):
        # Old receipts are reconstructed during export and report validation.
        # Preserve their exact semantic projection while opting new runs in.
        import importlib.util
        path = ROOT / "artifacts/rich/gemma_life_material_v1_fresh8/code_snapshot/src/rich_context.py"
        if not path.exists():
            self.skipTest("Frozen pre-precision code is not distributed with this checkout")
        spec = importlib.util.spec_from_file_location("frozen_rich_context", path)
        frozen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(frozen)
        for row in self.rows:
            assignments = row["components"]["assignments"]
            expected = frozen.project_components(assignments, 2025)
            self.assertEqual(project_components(assignments, 2025), expected)
            self.assertEqual(project_components(assignments, 2025, precise=False), expected)

    def test_each_observed_family_rejects_unreviewed_state_unit_and_period(self):
        representatives = {}
        for row in self.rows:
            for item in row["components"]["assignments"]:
                representatives.setdefault(item["id"], item)
        self.assertGreaterEqual(len(representatives), 130)
        for ident, original in representatives.items():
            self.assertNotIn("projection", project_components([original])["items"][0], ident)
            for field, value in (("value", "unreviewed_new_state"), ("unit", "unreviewed_new_unit"),
                                 ("reference_period", "unreviewed_new_window")):
                with self.subTest(ident=ident, changed=field):
                    revised = copy.deepcopy(original)
                    revised[field] = value
                    revised["notes"].append("The new definition must not be replaced by an old family rule.")
                    result = project_components([revised])["items"][0]
                    self.assertEqual(result["projection"], "full_assignment_fallback")
                    for key, item in revised.items():
                        self.assertEqual(result[key], item)


if __name__ == "__main__":
    unittest.main()
