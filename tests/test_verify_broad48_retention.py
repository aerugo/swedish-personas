import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'research/rich_personas/methods'))
import verify_broad48_retention as v


class RetentionVerifierTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.run = self.root / 'run'
        self.run.mkdir()
        self.addCleanup(patch.stopall)
        patch.object(v, 'ROOT', self.root).start()
        rows = [{'id': 'p', 'base': {'name': 'P'}}]
        self.write('sampled.json', rows)
        self.write('manifest.json', {'n': 1, 'sample_sha256': v.digest(rows)})
        anchor = {'id': 'rare', 'anchor_ids': ['rare'], 'selected': True, 'value': False,
                  'content': 'Rare saved event', 'origin': 'empirical_assignment',
                  'prevalence': {'probability': .05, 'basis': 'source_eligible_marginal',
                                 'source_ids': ['s'], 'event': 'past_year_event'}, 'salience': {'floor': 0}}
        self.profile = {'id': 'p', 'selected_components': [{'id': 'rare', 'value': False}],
            'life_record': {'details': [{'text': 'En konkret mening.', 'anchor_ids': ['rare']}], 'major_attributes': []},
            'narrative_selection': {'anchors': {'selected': [anchor], 'candidates': [copy.deepcopy(anchor)]}},
            'texts': {k: 'En konkret mening.' for k in v.FIELD_MAP.values()},
            **{k: ['En lista'] for k in v.LIST_MAP.values()}}
        self.write('profiles/p.json', self.profile)
        inv = v.inventory(self.run)
        self.write('selected_trait_inventory.json', inv)
        entry = inv['people'][0]
        self.review = {'id': 'p', 'reviewer_slice': 1, 'profile_sha256': entry['profile_sha256'],
            'inventory_entry_sha256': entry['inventory_entry_sha256'], 'status': 'complete_selected_low_prevalence_trace',
            'coverage': {'fields_read': list(v.FIELD_MAP.values()), 'lists_read': list(v.LIST_MAP.values()),
                         'complete_life_material_read': True, 'all_eligible_selected_low_prevalence_anchors_traced': True},
            'selected_low_prevalence_traces': [{'anchor_id': 'rare', 'anchor_sha256': entry['selected_low_prevalence'][0]['anchor_sha256'],
                'life_status': 'retained', 'biography_status': 'absent', 'comment': 'Manual absence judgment, not text matching.',
                'references': [{'json_pointer': '/life_record/details/0/text', 'quote': 'konkret mening'},
                               {'json_pointer': '/selected_components/0/value', 'value': False}]}]}
        self.save()

    def write(self, name, value):
        path = self.run / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def save(self):
        self.write('editorial_reviews/retention/slice1/p.json', self.review)

    def test_complete_set_and_declared_absence_are_verified_not_inferred(self):
        result = v.verify_retention(self.run)
        self.assertTrue(result['evidence_integrity_passed'])
        self.assertFalse(result['cohort_accepted'])
        self.assertEqual(result['recorded_outcomes']['biography'], {'absent': 1})
        self.assertEqual(result['verification_counts']['references'], 2)

    def test_missing_duplicate_foreign_or_invalid_status_rejected(self):
        original = copy.deepcopy(self.review)
        for change in ('missing', 'duplicate', 'foreign', 'status'):
            self.review = copy.deepcopy(original)
            traces = self.review['selected_low_prevalence_traces']
            if change == 'missing': traces.clear()
            elif change == 'duplicate': traces.append(copy.deepcopy(traces[0]))
            elif change == 'foreign': traces[0]['anchor_id'] = 'other'
            else: traces[0]['biography_status'] = 'probably_present'
            self.save()
            with self.subTest(change=change), self.assertRaises(ValueError):
                v.verify_retention(self.run)

    def test_absence_requires_complete_declared_reading(self):
        for key in ('fields_read', 'complete_life_material_read'):
            changed = copy.deepcopy(self.review)
            changed['coverage'][key] = [] if key == 'fields_read' else False
            self.write('editorial_reviews/retention/slice1/p.json', changed)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'coverage incomplete'):
                v.verify_retention(self.run)

    def test_exact_evidence_scope_and_hash_tamper_rejected(self):
        original = copy.deepcopy(self.review)
        for change in ('quote', 'typed_value', 'anchor_hash', 'profile_hash', 'inventory_hash', 'prevalence'):
            self.review = copy.deepcopy(original)
            trace = self.review['selected_low_prevalence_traces'][0]
            if change == 'quote': trace['references'][0]['quote'] = 'not in source'
            elif change == 'typed_value': trace['references'][1]['value'] = 0
            elif change == 'anchor_hash': trace['anchor_sha256'] = 'changed'
            elif change == 'profile_hash': self.review['profile_sha256'] = 'changed'
            elif change == 'inventory_hash': self.review['inventory_entry_sha256'] = 'changed'
            else: trace['saved_prevalence'] = {'probability': .001}
            self.save()
            with self.subTest(change=change), self.assertRaises(ValueError):
                v.verify_retention(self.run)


if __name__ == '__main__':
    unittest.main()
