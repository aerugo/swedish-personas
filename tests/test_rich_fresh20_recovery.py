"""Captured blocking records, exact restoration, and conservative exclusions."""
import copy
import json
from pathlib import Path
import unittest

from rich_pipeline import parse_json, validate_life, LIFE_SCHEMA_VERSION
from rich_birth_chronology import normalize_life, derive_birth_ages, ORDINAL_POLICY
from rich_origin_repair import repair_origin_labels, HEALTH_REFERENCE_POLICY
from rich_material import validate_material_annotations

RUN = Path(__file__).resolve().parents[1] / 'artifacts/rich/gemma_current30_fresh20_delivery'
HEALTH = '038f39471c06a047ec4d9da85c16e668'
BIRTH = '7088f195dedc6f6e2ed5b0720b91b7ad'


def fixture(ident):
    rows = json.loads((RUN/'sampled.json').read_text())
    row = next(r for r in rows if r['id'] == ident)
    stage = RUN/'stages'/ident
    receipt = json.loads((stage/'life.attempt1.json').read_text())['receipt']
    candidates = json.loads((stage/'candidates.json').read_text())
    payload = json.loads(receipt['request']['messages'][1]['content'])
    return row, candidates[candidates['selected']], parse_json(receipt['text']), payload


class Fresh20RecoveryTests(unittest.TestCase):
    def test_two_real_failures_validate_with_only_one_reference_and_two_ages_changed(self):
        for ident in (HEALTH, BIRTH):
            row, selected, raw, payload = fixture(ident)
            validate = lambda v: validate_life(v, row, selected,
                schema_version=LIFE_SCHEMA_VERSION, context_references=True,
                require_timeline_shape=True, require_source_origins=True,
                established_work=payload.get('established_work')) + validate_material_annotations(v)
            self.assertTrue(validate(raw))
            fixed, changes = normalize_life(raw, row['base'], selected)
            self.assertEqual(validate(fixed), [])
            restored = copy.deepcopy(fixed)
            if ident == HEALTH:
                self.assertEqual(len(changes), 1)
                self.assertEqual(changes[0]['policy'], HEALTH_REFERENCE_POLICY)
                restored['major_attributes'][changes[0]['index']]['component_ids'] = []
            else:
                self.assertEqual([(c['before'], c['after']) for c in changes], [(38,40),(41,43)])
                self.assertTrue(all(c['policy'] == ORDINAL_POLICY for c in changes))
                restored['timeline'][1]['age'], restored['timeline'][2]['age'] = 38,41
            self.assertEqual(restored, raw)
            self.assertEqual(normalize_life(fixed, row['base'], selected), (fixed, []))

    def test_negative_unknown_ambiguous_or_paraphrased_health_is_not_repaired(self):
        row, selected, raw, _ = fixture(HEALTH)
        target = next(i for i,a in enumerate(raw['major_attributes']) if a['component_ids'] == [])
        for mode in ('negative','missing','duplicate','paraphrase','extra_reason','nonempty','unrelated'):
            with self.subTest(mode=mode):
                base=copy.deepcopy(row['base']); life=copy.deepcopy(raw)
                observations=base['grounded_dossier']['assignments']
                observation=next(a for a in observations if a.get('attribute')=='health_self_report')
                if mode=='negative':observation['value']=False
                elif mode=='missing':observations.remove(observation)
                elif mode=='duplicate':observations.append(copy.deepcopy(observation))
                elif mode=='paraphrase':life['major_attributes'][target]['value']='Svår ångest'
                elif mode=='extra_reason':life['major_attributes'][target]['reason']+=' and other factors'
                elif mode=='nonempty':life['major_attributes'][target]['component_ids']=['unknown']
                elif mode=='unrelated':life['major_attributes'][target]['value']='Astma'
                fixed, changes=repair_origin_labels(life, selected, base)
                self.assertEqual(fixed,life)
                self.assertEqual(changes,[])

    def test_frozen_request_projection_reconstructs_the_exact_same_health_repair(self):
        row, selected, raw, payload=fixture(HEALTH)
        self.assertEqual(normalize_life(raw,row['base'],selected),
                         normalize_life(raw,payload['base'],payload['components']))

    def test_ordinal_birth_requires_complete_distinct_ages_and_matching_person_link(self):
        row, _, raw, _=fixture(BIRTH)
        for mode in ('incomplete','tied','unknown','wrong_link','richer_text','adoption'):
            with self.subTest(mode=mode):
                life=copy.deepcopy(raw)
                life['timeline']=[life['timeline'][1]]
                if mode=='incomplete':life['family_accounting']['own_children_complete']=False
                elif mode=='tied':life['household']['members'][3]['age']=22
                elif mode=='unknown':life['household']['members'][3]['age']=None
                elif mode=='wrong_link':life['timeline'][0]['family_event']['person_id']='r3'
                elif mode=='richer_text':life['timeline'][0]['event']='Första barnet föds efter en svår förlossning.'
                elif mode=='adoption':life['timeline'][0]['family_event']['type']='adoption'
                self.assertEqual(derive_birth_ages(life,row['base']),(life,[]))


if __name__ == '__main__':
    unittest.main()
