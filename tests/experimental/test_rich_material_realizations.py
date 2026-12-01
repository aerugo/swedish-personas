import copy
import json
import unittest
from pathlib import Path

from experiments.archive.rich_material_realizations import build, restore, eligible

ROOT = Path(__file__).resolve().parents[2]


def fixture(name='Fredrik Björn'):
    folder = 'gemma_reconditioning_live2' if name == 'Fredrik Björn' else 'gemma_integrated30_fresh12_budget_recovered'
    run = ROOT / 'artifacts/rich' / folder
    p = next(p for p in map(json.loads, (run / 'profiles.jsonl').read_text().splitlines()) if p['base']['name'] == name)
    request = json.loads((run / 'stages' / p['id'] / 'prose.attempt1.json').read_text())['receipt']['request']
    payload = json.loads(request['messages'][1]['content'])
    library = json.loads((ROOT / 'research/rich_personas/methods/everyday_realizations_v1.json').read_text())
    return p, payload, library


class TestRealizations(unittest.TestCase):
    def test_real_inputs_preserve_facts_selections_and_original_note_text(self):
        for name in ('Fredrik Björn', 'Maria Wallin', 'Lucas Eriksson'):
            p, payload, library = fixture(name)
            before = copy.deepcopy([p, payload, library])
            candidate, ledger = build(payload, p, library)
            self.assertEqual([p, payload, library], before)
            self.assertEqual(restore(candidate, ledger, p, library), payload)
            self.assertEqual({k:v for k,v in candidate.items() if k != 'berattelsematerial'},
                             {k:v for k,v in payload.items() if k != 'berattelsematerial'})
            for original, changed in zip(payload['berattelsematerial'], candidate['berattelsematerial']):
                self.assertTrue(changed['text'].startswith(original['text']))
                self.assertEqual({k:v for k,v in original.items() if k != 'text'},
                                 {k:v for k,v in changed.items() if k != 'text'})

    def test_children_and_contact_are_required_not_inferred(self):
        p, _, _ = fixture()
        note = next(d for d in p['life_record']['details'] if d['id'] == 'd11')
        self.assertIn('nonresident_child_contact', eligible(note, p))
        q = copy.deepcopy(p)
        for child in q['life_record']['household']['members']:
            if child['registered_own_child']: child['age'] = 18
        self.assertNotIn('nonresident_child_contact', eligible(note, q))
        without_contact = {**note, 'text': 'Har två små barn som bor hos deras andra förälder.'}
        self.assertNotIn('nonresident_child_contact', eligible(without_contact, p))
        self.assertEqual(eligible({**note, 'origin':'empirical_assignment'}, p), [])

    def test_zero_and_varied_addition_counts_are_possible(self):
        p, payload, library = fixture()
        counts = {len(build(payload, p, library, seed=s)[1]['edits']) for s in range(100)}
        self.assertEqual(counts, {0, 1, 2, 3})
        first = build(payload, p, library, seed=37)
        self.assertEqual(first, build(payload, p, library, seed=37))

    def test_changed_material_or_provenance_rejected(self):
        p, payload, library = fixture()
        candidate, ledger = build(payload, p, library)
        mutated = copy.deepcopy(candidate)
        mutated['berattelsematerial'][0]['text'] += ' En ny diagnos.'
        with self.assertRaises(ValueError): restore(mutated, ledger, p, library)
        modified = copy.deepcopy(ledger);modified['edits'][0]['origin'] = 'empirical_assignment'
        with self.assertRaises(ValueError): restore(candidate, modified, p, library)
        changed_source = copy.deepcopy(payload);changed_source['berattelsematerial'][0]['text'] += ' ändrad'
        with self.assertRaises(ValueError): build(changed_source, p, library)


if __name__ == '__main__':
    unittest.main()
