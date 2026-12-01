import copy
import json
from pathlib import Path
import random
import tempfile
import unittest

from experiments.archive import rich_personality_items as m
class ItemAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = m.load_bundle()
        cls.profile = json.loads((m.ROOT / 'artifacts/rich/gemma_current30_fresh20_verified/profiles.jsonl').read_text().splitlines()[2])

    def test_replay_immutability_and_separate_rng(self):
        original = copy.deepcopy(self.profile)
        state = random.getstate()
        a = m.sample(self.profile, 7, bundle=self.bundle)
        b = m.sample(self.profile, 7, bundle=self.bundle)
        self.assertEqual(a, b); self.assertEqual(self.profile, original); self.assertEqual(random.getstate(), state)
        self.assertEqual(len(a['items']), 20); self.assertTrue(3 <= len(a['selected_columns']) <= 6)
        self.assertEqual(len(a['original_aspect_scores']), 10)
        c = m.sample(self.profile, 7, bridge=.8, bundle=self.bundle)
        self.assertEqual(a['selected_columns'], c['selected_columns']); self.assertEqual(a['block'], c['block'])
        self.assertEqual(a['original_aspect_scores'], c['original_aspect_scores'])
        self.assertNotEqual(a['model_predictors'], c['model_predictors'])
        self.assertEqual([x['latent_residual'] for x in a['items']], [x['latent_residual'] for x in c['items']])

    def test_response_keys_and_payload_scope(self):
        a = m.sample(self.profile, 8, bundle=self.bundle)
        for item in a['items']:
            expected = 6 - item['keyed_response'] if item['reverse'] else item['keyed_response']
            self.assertEqual(expected, item['raw_agreement_response'])
            self.assertAlmostEqual(sum(item['conditional_keyed_probabilities']), 1)
        source = {'unchanged': {'a': [1, 2, 3]}}
        candidate = m.writer_payload(source, a)
        self.assertEqual({k:v for k,v in candidate.items() if k != m.KEY}, source)
        self.assertEqual(len(candidate[m.KEY]['tendenser']), len(a['selected_columns']))
        self.assertNotIn(m.KEY, source)

    def test_scope_and_invalid_scores(self):
        for age in (4, 17, 91):
            p = copy.deepcopy(self.profile); p['base']['age'] = age
            self.assertEqual(m.sample(p, 1, bundle=self.bundle)['status'], 'ineligible')
        p = copy.deepcopy(self.profile)
        next(x['value'] for x in p['selected_components'] if x['id'] == 'personality_bfas_aspects')['compassion'] = 999
        with self.assertRaises(ValueError): m.sample(p, 1, bundle=self.bundle)

    def test_changed_model_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ['model_bundle.json', *self.bundle['receipt']['files_sha256']]:
                (folder / name).write_bytes((m.MODEL_DIR / name).read_bytes())
            (folder / 'block0.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Changed item model'):
                m.load_bundle(folder)


if __name__ == '__main__': unittest.main()
