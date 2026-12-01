"""Offline review preparation preserves incomplete cohorts and exact biographies."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('broad48_bundle', ROOT / 'research/rich_personas/methods/broad48_review_bundle.py')
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)


class ReviewBundleTests(unittest.TestCase):
    def fixture(self, run):
        row = lambda pid: {'id': pid, 'base': {'name': pid}, 'components': {'assignments': [
            {'id': 'trait', 'value': 'yes', 'origin': 'empirical_assignment'}]}}
        profile = {'id': 'one', 'base': {'name': 'One'}, 'texts': {f: 'Exakt text ' + f for f in bundle.FIELDS},
            'skills_and_expertise_list': ['Lagar cyklar'], 'hobbies_and_interests_list': [],
            'life_record': {'details': []}, 'selected_components': [
                {'id': 'trait', 'value': 'yes', 'origin': 'empirical_assignment'}],
            'narrative_selection': {'anchors': {'selected': []}}}
        for name, value in [('manifest.json', {'n': 3}), ('sampled.json', [row('one'), row('two'), row('three')]),
                            ('registry.json', {'sources': {}}), ('failures.json', [{'id': 'two', 'error': 'saved failure'}])]:
            (run / name).write_text(json.dumps(value))
        (run / 'profiles').mkdir()
        (run / 'profiles/one.json').write_text(json.dumps(profile))
        return profile

    def test_early_per_person_has_whole_run_denominators_and_exact_all_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            profile = self.fixture(run)
            result = bundle.build_bundle(run, person_id='one')
            self.assertEqual(result['denominators']['complete_people'], 1)
            self.assertEqual(result['denominators']['failure_rows'], 1)
            self.assertEqual(result['denominators']['pending_people'], 1)
            self.assertEqual(result['denominators']['sampled_people'], 3)
            self.assertFalse(result['denominators']['all_expected_complete_without_failures'])
            self.assertEqual(len(result['people']), 1)
            packet = json.loads((Path(result['output']) / result['people'][0]['packet']).read_text())
            self.assertEqual(packet['biography']['texts'], profile['texts'])
            for key in bundle.LISTS:
                self.assertEqual(packet['biography']['lists'][key], profile[key])
            self.assertEqual(result['component_scope']['counts']['trait']['sampled_assigned_people'], 3)
            self.assertEqual(result['component_scope']['counts']['trait']['post_editor_assigned_people'], 1)
            self.assertNotIn('narrative_selected_people', result['component_scope']['counts']['trait'])
            self.assertIsNone(result['component_scope']['eligible_people'])
            self.assertFalse((run / 'profiles.jsonl').exists())

    def test_failures_and_pending_each_receive_distinct_ungraded_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            self.fixture(run)
            result = bundle.build_bundle(run)
            self.assertEqual([p['status'] for p in result['people']], ['complete', 'failed', 'pending'])
            self.assertEqual([p['reviewer_slice'] for p in result['people']], [1, 2, 3])
            failed = json.loads((Path(result['output']) / result['people'][1]['packet']).read_text())
            self.assertEqual(failed['assessment_status'], 'not_reviewed')
            self.assertEqual(len(failed['completeness']['fields_missing_or_invalid']), 11)
            self.assertEqual(failed['failures'][0]['error'], 'saved failure')

    def test_conflicting_profile_and_index_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            profile = self.fixture(run)
            other = copy.deepcopy(profile)
            other['texts']['persona'] = 'Different biography'
            (run / 'profiles.jsonl').write_text(json.dumps(other) + '\n')
            with self.assertRaisesRegex(ValueError, 'index/file conflict'):
                bundle.build_bundle(run)
            self.assertFalse((run / 'review_bundle').exists())

    def test_existing_snapshot_is_not_overwritten_and_missing_list_is_not_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            profile = self.fixture(run)
            first = bundle.build_bundle(run)
            self.assertEqual(bundle.build_bundle(run), first)
            del profile['hobbies_and_interests_list']
            (run / 'profiles/one.json').write_text(json.dumps(profile))
            with self.assertRaisesRegex(ValueError, 'snapshot changed'):
                bundle.build_bundle(run)
            second = bundle.build_bundle(run, run / 'later')
            self.assertEqual(second['denominators']['complete_people'], 0)
            self.assertEqual(second['denominators']['incomplete_profiles'], 1)


if __name__ == '__main__':
    unittest.main()
