"""Cohort/time scope and coherent nested recorded-history probabilities."""
import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rich_crime_history import CrimeHistorySampler, FRAUD, PARENT


class Draws:
    def __init__(self, *values):
        self.values = iter(values)

    def random(self):
        return next(self.values)


class CrimeHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = CrimeHistorySampler()

    def base(self, age=27, sex="Man", country="Sverige", year=2025):
        return {"age": age, "sex": sex, "country_of_birth": country,
                "grounded_dossier": {"population_reference_year": year}}

    def test_source_cell_and_nested_probability_preserve_both_marginals(self):
        result = self.sampler.sample(self.base(), Draws(0, 0), resident_at_15=True)
        parent, fraud = result["assignments"]
        self.assertEqual([parent["id"], fraud["id"]], [PARENT, FRAUD])
        self.assertEqual(parent["origin"], "empirical_assignment")
        pd, fd = parent["distribution"], fraud["distribution"]
        self.assertAlmostEqual(pd["probabilities"]["yes"], .179)
        self.assertAlmostEqual(fd["probabilities"]["yes"], .004 / .179)
        self.assertAlmostEqual(pd["probabilities"]["yes"] * fd["probabilities"]["yes"], .004)
        self.assertEqual(pd["source_locator"], "Table 4, sheet Män, cell E43")
        self.assertEqual(fd["source_locator"], "Table 8, sheet Män, cell E43")
        self.assertEqual(fd["conditioning"]["through_age"], 25)
        self.assertEqual(fd["conditioning"]["unobserved_later_ages"], [26, 27])
        self.assertIn("later history unknown", fraud["reference_period"])

    def test_negative_parent_forces_negative_subset_but_not_innocence(self):
        parent, child = self.sampler.sample(self.base(), Draws(.99, 0), resident_at_15=True)["assignments"]
        self.assertEqual((parent["value"], child["value"]), ("no", "no"))
        self.assertEqual(child["distribution"]["probabilities"], {"yes": 0, "no": 1})
        self.assertAlmostEqual(child["distribution"]["target_probabilities"]["yes"], .004)
        self.assertIn("faktisk brottslighet", parent["value_sv"])
        self.assertIn("okända", child["value_sv"])

    def test_current_age_is_never_used_as_unobserved_followup(self):
        parent = self.sampler.sample(self.base(age=26), Draws(.99, .99), resident_at_15=True)["assignments"][0]
        context = parent["distribution"]["conditioning"]
        self.assertEqual((context["source_birth_year"], context["through_age"]), (1999, 20))
        self.assertEqual(context["source_decision_years"], [2014, 2019])
        self.assertEqual(context["unobserved_later_ages"], [21, 26])

    def test_scope_exclusions_do_not_turn_into_negative_histories(self):
        cases = [(self.base(age=14), True, "below age 15"),
                 (self.base(age=70), True, "outside measured"),
                 (self.base(country="Syrien"), False, "residence in Sweden at 15"),
                 (self.base(country="Syrien"), None, "residence in Sweden at 15"),
                 (self.base(sex="nonbinary"), True, "registered-sex source cell")]
        for base, residence, reason in cases:
            result = self.sampler.sample(base, random.Random(5), resident_at_15=residence)
            self.assertEqual(result["assignments"], [])
            self.assertTrue(any(reason in row["reason"] for row in result["unavailable"]))

    def test_birthplace_proxy_is_explicit_and_can_be_disabled(self):
        proxy = self.sampler.sample(self.base(), Draws(.5, .5))["assignments"][0]
        self.assertEqual(proxy["origin"], "model_prior_assignment")
        self.assertIn("model proxy", " ".join(proxy["notes"]))
        strict = CrimeHistorySampler(residence_proxy="none")
        self.assertEqual(strict.sample(self.base(), random.Random(1))["assignments"], [])
        # Explicit negative residency overrides Swedish birthplace.
        self.assertEqual(self.sampler.sample(self.base(), random.Random(1), resident_at_15=False)["assignments"], [])

    def test_transport_is_auditable_and_sensitivity_never_relabels_as_measured(self):
        sampler = CrimeHistorySampler(transport="nearest_cohort", prior_odds_multiplier=2)
        result = sampler.sample(self.base(age=70, country="Syrien"), Draws(0, 0), resident_at_15=False)
        parent, fraud = result["assignments"]
        context = parent["distribution"]["conditioning"]
        self.assertEqual((context["birth_year"], context["source_birth_year"], context["through_age"]), (1955, 1958, 65))
        self.assertEqual(parent["origin"], "model_prior_assignment")
        self.assertEqual(context["source_decision_years"], [1973, 2023])
        self.assertEqual(context["persona_history_years"], [1970, 2020])
        self.assertGreater(parent["distribution"]["probabilities"]["yes"], .475)
        self.assertAlmostEqual(parent["distribution"]["raw_percent"]["yes"], 47.5)
        self.assertLessEqual(fraud["distribution"]["target_probabilities"]["yes"], parent["distribution"]["target_probabilities"]["yes"])
        self.assertEqual(fraud["distribution"]["prior_odds_multiplier"], 2)
        # Changing sensitivity does not alter an exact eligible cohort's measured proposal.
        exact = sampler.sample(self.base(), Draws(0, 0), resident_at_15=True)["assignments"][0]
        self.assertAlmostEqual(exact["distribution"]["probabilities"]["yes"], .179)
        self.assertIsNone(exact["distribution"]["prior_odds_multiplier"])

    def test_missing_percentage_and_inconsistent_subset_are_unavailable(self):
        for value in (None, True, float("nan"), 80):
            evidence = copy.deepcopy(self.sampler.evidence)
            for cell in evidence["tables"]["fraud_lagforing"]["cells"]:
                if (cell["birth_year"], cell["sex"], cell["through_age"]) == (1998, "Män", 25):
                    cell["percent"] = value
            result = CrimeHistorySampler(evidence=evidence).sample(self.base(), random.Random(1), resident_at_15=True)
            self.assertEqual(result["assignments"], [])
            self.assertTrue(any(row["id"] == FRAUD for row in result["unavailable"]))

    def test_rounding_zero_is_preserved_without_claim_of_impossibility(self):
        result = self.sampler.sample(self.base(age=15, year=2013), Draws(0, 0), resident_at_15=True)
        child = result["assignments"][1]
        self.assertEqual(child["distribution"]["raw_percent"]["yes"], 0)
        self.assertEqual(child["value"], "no")
        self.assertIn("rounded", " ".join(child["notes"]))

    def test_named_ethnic_religious_context_does_not_change_rates(self):
        base = self.base(country="Syrien")
        first = self.sampler.sample(base, random.Random(8), resident_at_15=True)
        base.update(name="Ahmed", religion="Muslim", municipality="Stockholm", neighborhood="Rinkeby")
        second = self.sampler.sample(base, random.Random(8), resident_at_15=True)
        self.assertEqual(first, second)

    def test_nonmutation_reproducibility_and_bundle_resume(self):
        base = self.base()
        original = copy.deepcopy(base)
        components = {"assignments": [], "unavailable": [], "assumptions": []}
        first = self.sampler.enrich(components, base, random.Random(17), resident_at_15=True)
        self.assertEqual(first, self.sampler.enrich(components, base, random.Random(17), resident_at_15=True))
        self.assertEqual(base, original)
        self.assertEqual(components["assignments"], [])
        resumed = self.sampler.enrich(first, base, Draws(), resident_at_15=True)
        self.assertEqual(first["assignments"], resumed["assignments"])
        partial = self.sampler.sample(base, Draws(), [first["assignments"][0]], resident_at_15=True)
        self.assertEqual(partial["assignments"], [])

    def test_unknown_reference_year_and_inconsistent_birth_year_are_unavailable(self):
        for base in ({"age": 27, "sex": "Man"}, {**self.base(), "birth_year": 2005}):
            self.assertEqual(self.sampler.sample(base, random.Random(1), resident_at_15=True)["assignments"], [])
        explicit = {"age": 27, "sex": "Man", "birth_year": 1998}
        self.assertEqual(len(self.sampler.sample(explicit, random.Random(1), resident_at_15=True)["assignments"]), 2)


if __name__ == "__main__":
    unittest.main()
