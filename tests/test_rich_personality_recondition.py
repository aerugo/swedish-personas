import copy
import json
import random
import unittest

from rich_crime_history import PARENT, FRAUD
from rich_personality_history_integration import prepare, bundle, history_bundle
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_joint_state import marginal_specification
from rich_personality_recondition import HistoryEditTransaction, INVALIDATED, PERSONALITY
from rich_pipeline import sample_rich, HISTORY_PERSONALITY_RECIPE, component_constraints


def proposal(edits=(), classification='incoherent'):
    return {'classification': classification, 'reason': 'Explicit test intervention, not a plausibility finding.',
            'edits': [{'id': ident, 'value': value, 'basis': 'model_judgment',
                       'reason': 'Constructed transaction test, not empirical evidence.'}
                      for ident, value in edits]}


def flip(row):
    values = {a['id']: a['value'] for a in row['components']['assignments'] if a['id'] in (PARENT,FRAUD)}
    edits = [(PARENT, 'no' if values[PARENT] == 'yes' else 'yes')]
    if values[FRAUD] == 'yes':
        edits.append((FRAUD, 'no'))
    return proposal(edits)


class HistoryEditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, registry = sample_rich(128, 2026112998, recipe=HISTORY_PERSONALITY_RECIPE, persist_joint_state=True)
        module = registry['personality_joint_module']
        joint = JointPersonalitySampler(module['target_weights'], strength=1,
            target_scope=module['target']['target_scope'])
        cls.sampler = prepare(joint, copy.deepcopy(registry))
        cls.api = HistoryEditTransaction(cls.sampler)
        cls.linked = [r for r in cls.rows if r['components']['personality_history_receipt']['status'] == 'conditioned_research']
        cls.row = cls.linked[0]

    def test_no_action_preserves_every_assignment_and_does_not_consume_rng(self):
        before = digest(self.rows)
        rng = random.getstate()
        for row in self.linked:
            for score in (1, 2, 3, 4, 5):
                p = proposal(classification='unusual_credible')
                result = self.api.apply(row, {'score':score}, p)
                self.assertEqual(result['selected_components'], row['components']['assignments'])
                self.assertEqual(result['status'], 'unchanged')
                self.assertEqual(result['invalidated_stages'], [])
                self.assertIsNone(result['conditioning_calculation'])
        self.assertEqual(random.getstate(), rng)
        self.assertEqual(digest(self.rows), before)

    def test_parent_changes_rebuild_domains_aspects_and_preserve_source_and_unrelated_rows(self):
        before = digest(self.rows)
        changed = 0
        for row in self.linked:
            p = flip(row)
            result = self.api.apply(row, {'score':1}, p)
            self.assertEqual(result, self.api.apply(row, {'score':1}, p))
            self.assertEqual(result['invalidated_stages'], list(INVALIDATED))
            self.assertFalse(result['production_active'])
            old = {a['id']:a for a in row['components']['assignments']}
            new = {a['id']:a for a in result['selected_components']}
            edited_ids = {e['id'] for e in p['edits']}
            for ident in old:
                if ident not in PERSONALITY | edited_ids:
                    self.assertEqual(new[ident],old[ident])
            self.assertEqual(new[PARENT]['origin'],'model_plausibility_edit')
            self.assertEqual(new[PARENT]['source_assigned_value'],old[PARENT]['value'])
            self.assertEqual(new[PARENT]['distribution'],old[PARENT]['distribution'])
            self.assertEqual(component_constraints(result['selected_components']), [])
            calc = result['conditioning_calculation']
            self.assertEqual(marginal_specification(calc['history_input']), marginal_specification(history_bundle(row['components']['assignments'])))
            direct = bundle(row['base'],row['seed'],self.sampler,result['selected_components'])
            self.assertEqual(result['personality_bundle'], direct)
            self.assertEqual(len(calc['joint_state']['public_domain_scores']),5)
            self.assertEqual(len(calc['joint_state']['aspect_receipt']['scores']),10)
            changed += any(result['changes']['latent_domains'])
        self.assertGreater(changed,0)
        self.assertEqual(digest(self.rows),before)

    def test_subset_only_edit_does_not_invent_a_separate_personality_effect(self):
        eligible = [r for r in self.linked if next(a['value'] for a in r['components']['assignments'] if a['id']==PARENT)=='yes']
        self.assertTrue(eligible)
        for row in eligible:
            old = next(a['value'] for a in row['components']['assignments'] if a['id']==FRAUD)
            r = self.api.apply(row,{'score':1},proposal([(FRAUD,'no' if old=='yes' else 'yes')]))
            self.assertTrue(all(v==0 for v in r['changes']['domains'].values()))
            self.assertTrue(all(v==0 for v in r['changes']['aspects'].values()))
            self.assertTrue(all(v==0 for v in r['changes']['latent_domains']))
            self.assertEqual(r['invalidated_stages'],list(INVALIDATED))

    def test_noop_edit_does_not_acquire_false_edit_origin_or_invalidate_material(self):
        value = next(a['value'] for a in self.row['components']['assignments'] if a['id']==PARENT)
        r = self.api.apply(self.row,{'score':1},proposal([(PARENT,value)]))
        self.assertEqual(r['status'],'unchanged')
        self.assertEqual(r['effective_edits'],[])
        self.assertEqual(r['selected_components'],self.row['components']['assignments'])

    def test_score_and_edit_basis_gates_are_strict(self):
        p = flip(self.row)
        for score in (2,3,4,5,True,0,6,'1'):
            with self.subTest(score=score),self.assertRaises(ValueError):
                self.api.apply(self.row,{'score':score},p)
        for classification in ('ordinary','unusual_credible'):
            with self.assertRaisesRegex(ValueError,'cannot authorize'):
                self.api.apply(self.row,{'score':1},{**p,'classification':classification})
        for basis in ('empirical_dependency','unknown'):
            altered = copy.deepcopy(p);altered['edits'][0]['basis']=basis
            with self.assertRaisesRegex(ValueError,'model-judgment'):
                self.api.apply(self.row,{'score':1},altered)

    def test_incompatible_subsets_and_out_of_scope_edits_are_atomic_failures(self):
        before = digest(self.row)
        candidates = [proposal([(PARENT,'no'),(FRAUD,'yes')]),
                      proposal([('personality_big_five','yes')]),
                      proposal([(PARENT,'yes'),(PARENT,'no')]),
                      proposal([(PARENT,'unknown')])]
        for p in candidates:
            with self.assertRaises(ValueError):self.api.apply(self.row,{'score':1},p)
        self.assertEqual(digest(self.row),before)
        fallback = next(r for r in self.rows if r['personality_joint_state']['status']=='outside_scope')
        with self.assertRaises(ValueError):self.api.apply(fallback,{'score':1},proposal())

    def test_rehashed_tampering_and_stale_original_state_fail_reconstruction(self):
        p=flip(self.row); decision={'score':1}; result=self.api.apply(self.row,decision,p)
        self.assertEqual(result,self.api.restore(json.loads(json.dumps(result)),self.row,decision,p))
        mutations = [lambda x:x.update(invalidated_stages=[]),
            lambda x:x['conditioning_calculation']['joint_state']['latent_domains'].__setitem__(0,99),
            lambda x:x['selected_components'][0].update(origin='invented'),
            lambda x:x['outcome_provenance'][0].update(after_origin='empirical_assignment'),
            lambda x:x['changes']['domains'].update(extraversion=999)]
        for mutate in mutations:
            changed=copy.deepcopy(result);mutate(changed)
            changed['transaction_sha256']=digest({k:v for k,v in changed.items() if k!='transaction_sha256'})
            with self.assertRaisesRegex(ValueError,'reconstructed'):
                self.api.restore(changed,self.row,decision,p)
        changed=copy.deepcopy(self.row)
        changed['personality_joint_state']['state']['latent_domains'][0]+=1
        with self.assertRaisesRegex(ValueError,'Persisted original'):
            self.api.apply(changed,decision,p)
        with self.assertRaises(ValueError):self.api.restore(result,self.row,{'score':2},p)


if __name__=='__main__':unittest.main()
