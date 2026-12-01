"""Valid uncertain/noncategorising self-description must not be erased as missing."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from rich_salience import anchor_selection, passage_selection, prompt_selection, VERSION

FIXTURE = Path(__file__).parent / 'fixtures/rich_salience/claes_identity_response_v03.json'


def candidate(plan, ident):
    return next(c for c in plan['candidates'] if c['id'] == ident)


def response(ident='sexual_orientation_self_description', state='uncertain'):
    if ident == 'sexual_orientation_self_description':
        vector = dict(heterosexual=89, homosexual=2.3, bisexual=2.1, pansexual=.4,
                      asexual=.4, declines_categorisation=4, uncertain=1.8)
    else:
        vector = dict(woman=3.6, man=95.2, nonbinary=.3, declines_categorisation=.6, uncertain=.4)
    return {'id': ident, 'label_sv': ident, 'value': state, 'origin': 'empirical_assignment',
            'source_ids': ['fhm_srhr2024'], 'unit': 'person',
            'reference_period': 'current self-report', 'reference_year': '2024–2025',
            'distribution': {'raw_percent': vector, 'conditioning': {'registered_sex': 'Man'}}}


class IdentitySelectionTests(unittest.TestCase):
    def test_valid_response_states_get_source_probability_and_stochastic_emphasis(self):
        for ident in ('sexual_orientation_self_description', 'gender_identity_self_description'):
            for state in ('uncertain', 'declines_categorisation'):
                a = response(ident, state); before = copy.deepcopy(a)
                decisions = []; probabilities = []
                for n in range(1000):
                    c = candidate(anchor_selection({'id': f'identity-check-{n}'}, [a]), ident)
                    self.assertIsNone(c['narrative_exclusion_reason'])
                    self.assertEqual(c['prevalence']['basis'], 'source_sex_conditional')
                    self.assertAlmostEqual(c['prevalence']['probability'], a['distribution']['raw_percent'][state]/100)
                    self.assertLess(c['inclusion_probability'], 1)
                    self.assertEqual(c['selected'], c['draw'] < c['inclusion_probability'])
                    decisions.append(c['selected']); probabilities.append(c['inclusion_probability'])
                expected = sum(probabilities)
                variance = sum(p*(1-p) for p in probabilities)
                self.assertLess(abs(sum(decisions)-expected), 4*math.sqrt(variance))
                self.assertTrue(any(decisions)); self.assertFalse(all(decisions))
                self.assertEqual(a, before)

    def test_exception_is_scoped_to_reviewed_measures_and_true_missing_stays_silent(self):
        for key, value in (('source_ids', ['other']), ('unit', 'household'),
                           ('reference_period', 'unknown'), ('reference_year', '2030'),
                           ('id', 'other_measure')):
            a = response(); a[key] = value
            c = candidate(anchor_selection({'id': 'x'}, [a]), a['id'])
            self.assertEqual(c['inclusion_probability'], 0)
            self.assertIsNone(c['prevalence']['probability'])
        for state in (None, '', 'unknown', 'missing', 'not_stated'):
            a = response(state=state)
            self.assertEqual(anchor_selection({'id': 'x'}, [a])['selected'], [])
        a = response(); a['distribution']['raw_percent'] = {}
        c = candidate(anchor_selection({'id': 'x'}, [a]), a['id'])
        self.assertIsNone(c['prevalence']['probability'])
        self.assertGreater(c['inclusion_probability'], 0)  # Valid meaning, unknown rarity.
        self.assertLess(c['inclusion_probability'], .45)

    def test_saved_claes_receipt_changes_only_corrected_candidate_not_other_draws(self):
        f = json.loads(FIXTURE.read_text()); before = copy.deepcopy(f)
        old = f['archived_anchors']; old_projection = prompt_selection(old)
        a = anchor_selection(f['row'], f['assignments'])
        ident = 'sexual_orientation_self_description'
        self.assertEqual(candidate(old, ident)['inclusion_probability'], 0)
        changed = candidate(a, ident)
        self.assertEqual(changed['draw'], candidate(old, ident)['draw'])
        self.assertTrue(changed['selected'])
        self.assertAlmostEqual(changed['prevalence']['probability'], .018)
        for c in a['candidates']:
            if c['id'] != ident:
                self.assertEqual(c, candidate(old, c['id']))
        self.assertNotIn(ident, [c['id'] for c in old_projection])
        self.assertEqual(prompt_selection(old), old_projection)
        self.assertEqual(f, before)
        with self.assertRaisesRegex(ValueError, 'version mismatch'):
            passage_selection(f['row']['id'], {'details': []}, old)

    def test_selected_meaning_reaches_writer_without_a_forced_story_or_passage(self):
        f = json.loads(FIXTURE.read_text())
        a = anchor_selection(f['row'], f['assignments'])
        life = {'details': []}
        plan = passage_selection(f['row']['id'], life, a)
        ident = 'sexual_orientation_self_description'
        self.assertEqual(plan['version'], VERSION)
        self.assertIn(ident, plan['unbridged_selected_anchor_ids'])
        c = next(c for c in prompt_selection(plan) if c['id'] == ident)
        self.assertIn('Osäkerheten är personens självbeskrivning', c['content'])
        self.assertEqual(c['detail_ids'], [])
        self.assertEqual(life, {'details': []})
        self.assertFalse(plan['anchors_rerolled'])

    def test_actual_writer_payload_preserves_new_meaning_and_old_silent_partition(self):
        from rich_styleguide import build_payload
        from rich_pipeline import digest
        from test_rich_styleguide import fixture
        row, assignments, life, _, _ = fixture()
        ident = 'sexual_orientation_self_description'
        assignments.append(response())
        # Actual Claes ID supplies his fixed draw; no resampling to win priority.
        row['id'] = json.loads(FIXTURE.read_text())['row']['id']
        anchors = anchor_selection(row, assignments)
        passages = passage_selection(row['id'], life, anchors)
        payload = build_payload(row['base'], assignments, life, anchors, passages)
        self.assertIn(ident, [i['id'] for i in payload['statistiska_ramar']['innehall']])
        self.assertNotIn(ident, [i['id'] for i in payload['statistiska_ramar']['endast_kontroll']])
        self.assertIn(ident, [i['id'] for i in payload['prioriterade_uppgifter']])

        # Minimal old plans reproduce the historical no-emphasis decision.
        # This is an authored compatibility case, not a regenerated old receipt.
        old_anchors = {'version': 'rich-narrative-salience-0.3', 'kind': 'anchors',
                       'person_id': row['id'], 'variant_seed': 0, 'candidates': [], 'selected': []}
        old_passages = {'version': 'rich-narrative-salience-0.3', 'kind': 'passages',
                        'person_id': row['id'], 'variant_seed': 0, 'candidates': [], 'selected': [],
                        'anchor_plan_sha256': digest(old_anchors), 'anchors_rerolled': False}
        old_life = {**life, 'details': []}; before = copy.deepcopy((old_anchors,old_passages,old_life))
        old_payload = build_payload(row['base'], assignments, old_life, old_anchors, old_passages)
        self.assertIn(ident, [i['id'] for i in old_payload['statistiska_ramar']['endast_kontroll']])
        self.assertNotIn(ident, [i['id'] for i in old_payload['statistiska_ramar']['innehall']])
        self.assertEqual((old_anchors,old_passages,old_life),before)


if __name__ == '__main__':
    unittest.main()
