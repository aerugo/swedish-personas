"""Real sampler integration and ordinary-fiction provenance regressions."""
import copy
import hashlib
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
import rich_pipeline as rp
from rich_life_history import LifeHistorySampler, NEW_IDS
from rich_crime_history import CrimeHistorySampler, PARENT, FRAUD

HISTORY_IDS = {*NEW_IDS, PARENT, FRAUD}


def assignment_map(row):
    return {a["id"]: a for a in row["components"]["assignments"]}


def life_fixture():
    row = {"base": {"age": 35, "education_level": "gymnasial",
                    "grounded_dossier": {"population_reference_year": 2025, "assignments": []}}}
    life = {"preferred_name": "Testperson", "pronouns": "hon", "current_activity": "arbete",
            "household": {"members": []}, "timeline": [], "major_attributes": [],
            "details": [{"id": "d"+str(i), "text": "En konkret uppgift om vardagen.",
                         "fields": [rp.FIELDS[i % len(rp.FIELDS)]],
                         "origin": "fictional_elaboration", "anchor_ids": []} for i in range(18)]}
    return row, life


class HistoryIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = 2026112805
        cls.rows, cls.registry = rp.sample_rich(4, cls.seed)

    def test_real_population_has_new_modules_traceable_sources_and_receipts(self):
        self.assertEqual(rp.RECIPE, "rich-swedish-development-0.24")
        life = self.registry["life_history_module"]
        crime = self.registry["crime_history_module"]
        self.assertEqual(set(life["components"]), set(NEW_IDS))
        self.assertEqual(crime["transport"], "none")
        self.assertEqual(crime["residence_proxy"], "born_in_sweden")
        self.assertTrue(life["allow_scope_transport"])
        self.assertEqual(life["rounded_zero_percent"], .25)
        for source in set(life["source_ids"]) | set(crime["source_ids"]):
            self.assertTrue(self.registry["sources"][source]["url"].startswith("https://"))
        for relative in ("research/rich_personas/identity/activation_evidence.json",
                         "research/rich_personas/identity/raw/activation/LE0102T37_query.json",
                         "research/rich_personas/health_crime/crime_history_evidence.json"):
            self.assertEqual(self.registry["input_hashes"][relative], hashlib.sha256((rp.ROOT/relative).read_bytes()).hexdigest())
        for row in self.rows:
            self.assertEqual(row["recipe"],rp.RECIPE)
            self.assertEqual(row["registry_sha256"],rp.digest(self.registry))
            self.assertEqual(rp.component_constraints(row["components"]["assignments"]),[])
            a=assignment_map(row)
            self.assertIn("registered_own_child_count_group",a)
            for assignment in a.values():
                self.assertLessEqual(set(assignment["source_ids"]),set(self.registry["sources"]))
            receipt=row["components"]["life_history_receipt"]
            self.assertEqual(receipt["rng_scope"],f"rich-life-history:{self.seed}:{row['id']}")
            self.assertEqual(receipt["derived_or_explicit_birth_year"],2025-row["base"]["age"])
            self.assertEqual(row["components"]["crime_history_receipt"]["rng_scope"],f"rich-crime-history:{self.seed}:{row['id']}")

    def test_history_streams_are_reproducible_when_cohort_size_grows(self):
        extended,registry=rp.sample_rich(6,self.seed)
        self.assertEqual(self.rows,extended[:4])
        self.assertEqual(self.registry,registry)

    def test_new_adapters_leave_all_previous_draws_and_base_records_unchanged(self):
        blank={"assignments":[],"unavailable":[],"assumptions":[]}
        with patch.object(LifeHistorySampler,"sample",return_value=blank), patch.object(CrimeHistorySampler,"sample",return_value=blank):
            without_histories,_=rp.sample_rich(4,self.seed)
        for before,after in zip(without_histories,self.rows):
            self.assertEqual(before["base"],after["base"])
            old=before["components"]["assignments"]
            retained=[a for a in after["components"]["assignments"] if a["id"] not in HISTORY_IDS]
            self.assertEqual(old,retained)
            for key in ("resource_receipt","household_assets_receipt"):
                self.assertEqual(before["components"][key],after["components"][key])

    def test_life_rng_consumption_cannot_change_crime_history(self):
        original=LifeHistorySampler.sample
        def extra_draws(sampler,base,rng,assignments=()):
            for _ in range(40):rng.random()
            return original(sampler,base,rng,assignments)
        with patch.object(LifeHistorySampler,"sample",extra_draws):
            changed,_=rp.sample_rich(4,self.seed)
        for before,after in zip(self.rows,changed):
            a,b=assignment_map(before),assignment_map(after)
            for ident in (PARENT,FRAUD):
                self.assertEqual(a.get(ident),b.get(ident))

    def test_unavailable_crime_scope_and_unresolved_financial_gaps_are_retained(self):
        migrant=next(row for row in self.rows if row["base"]["background"]=="utrikes född")
        a=assignment_map(migrant)
        self.assertNotIn(PARENT,a)
        self.assertNotIn(FRAUD,a)
        missing={x["id"]:x for x in migrant["components"]["unavailable"]}
        self.assertIn("residence",missing[PARENT]["reason"])
        self.assertIn(FRAUD, missing)
        self.assertIn("residence", missing[FRAUD]["reason"])
        self.assertTrue(a["registered_own_child_count_group"]["conditioning"]["scope_transport"])

    def test_editor_checks_parity_and_nested_crime_with_observation_window(self):
        prior=[{"id":"childlessness_by_age","value":"yes"},
               {"id":"registered_own_child_count_group","value":"two"}]
        self.assertTrue(any("childlessness" in e for e in rp.component_constraints(prior)))
        row=next(r for r in self.rows if PARENT in assignment_map(r))
        bundle=[copy.deepcopy(assignment_map(row)[k]) for k in (PARENT,FRAUD)]
        bundle[0]["value"]="no";bundle[1]["value"]="yes"
        self.assertTrue(any("requires" in e for e in rp.component_constraints(bundle)))
        bundle[0]["value"]="yes"
        bundle[1]["distribution"]["conditioning"]["through_age"]+=5
        self.assertTrue(any("different through_age" in e for e in rp.component_constraints(bundle)))
        self.assertTrue(any("complete parent/fraud bundle" in e for e in rp.component_constraints(bundle[:1])))

    def test_edited_history_keeps_swedish_labels_and_original_probability(self):
        a=assignment_map(self.rows[0])["personal_religious_affiliation"]
        new="unaffiliated" if a["value"]!="unaffiliated" else "christian"
        proposal={"classification":"very_unlikely","reason":"test contextual judgment","edits":[
            {"id":a["id"],"value":new,"reason":"explicit model judgment","basis":"model_judgment"}]}
        edited=rp.edited_assignments([a],proposal)[0]
        self.assertEqual(edited["value_sv"],a["value_labels"][new])
        self.assertEqual(edited["source_assigned_value"],a["value"])
        self.assertEqual(edited["distribution"],a["distribution"])

    def test_derived_detail_needs_real_anchor_but_ordinary_fiction_does_not(self):
        row,life=life_fixture()
        self.assertEqual(rp.validate_life(life,row,[]),[])
        life["details"][0]["origin"]="derived"
        errors=rp.validate_life(life,row,[])
        self.assertTrue(any("d0" in e and "fictional_elaboration" in e for e in errors))
        for anchor in ("base:education_level","d1"):
            life["details"][0]["anchor_ids"]=[anchor]
            self.assertEqual(rp.validate_life(life,row,[]),[])
        life["details"][0]["anchor_ids"]=["d0"]
        self.assertTrue(any("requires at least one valid" in e for e in rp.validate_life(life,row,[])))
        life["details"][0]["anchor_ids"]=["invented_source"]
        self.assertTrue(any("requires at least one valid" in e for e in rp.validate_life(life,row,[])))
        life["details"][0]["origin"]="fictional_elaboration"
        life["details"][0]["anchor_ids"]=[]
        self.assertEqual(rp.validate_life(life,row,[]),[])

    def test_invalid_anchor_shape_returns_useful_error_without_crashing(self):
        row,life=life_fixture()
        for invalid in (None,"base:age",[{}]):
            life["details"][0].update(origin="derived",anchor_ids=invalid)
            errors=rp.validate_life(life,row,[])
            self.assertTrue(any("array" in e for e in errors))
            self.assertTrue(any("fictional_elaboration" in e for e in errors))

    def test_missing_detail_tags_do_not_force_invention_or_relax_final_fields(self):
        row, life = life_fixture()
        for detail in life["details"]:
            detail["fields"] = ["persona"]
        self.assertEqual(rp.validate_life(life, row, []), [])
        diagnostic = rp.life_field_diagnostics(life)
        self.assertEqual(set(diagnostic["fields_without_detail_tags"]), set(rp.FIELDS) - {"persona"})
        self.assertFalse(diagnostic["used_for_retries"])
        life["details"][0]["fields"] = ["invented_field"]
        self.assertIn("invalid detail fields", rp.validate_life(life, row, []))
        prose = {"texts": {"persona": "En tillräckligt lång mening men de andra tio fälten saknas."},
                 "skills_and_expertise_list": ["odla"], "hobbies_and_interests_list": ["odling"]}
        self.assertTrue(rp.validate_prose(prose))

    def test_connected_life_contract_does_not_invent_detail_quota(self):
        row, life = life_fixture()
        life['family_accounting'] = {'version': 'rich-family-0.1', 'own_children_complete': True,
                                     'resident_children_complete': True}
        life['details'] = [{'id': 'one', 'text': 'Hon hjälper sin bror att hitta rätt buss efter arbetet.',
                            'anchor_ids': [], 'origin': 'fictional_elaboration', 'significance': 'supporting'}]
        self.assertEqual(rp.validate_life(life, row, [], schema_version=rp.LIFE_SCHEMA_VERSION), [])
        self.assertTrue(rp.validate_life(life, row, []))  # Historical contract remains explicit.
        life['timeline'] = [{'age': 40, 'event': 'En händelse som ännu inte har inträffat.'}]
        self.assertTrue(any('timeline age outside life' in e for e in
                            rp.validate_life(life, row, [], schema_version=rp.LIFE_SCHEMA_VERSION)))
        life['timeline'] = []
        life['details'][0]['anchor_ids'] = ['invented_source']
        self.assertTrue(any('unknown anchors' in e for e in
                            rp.validate_life(life, row, [], schema_version=rp.LIFE_SCHEMA_VERSION)))


if __name__=="__main__":
    unittest.main()
