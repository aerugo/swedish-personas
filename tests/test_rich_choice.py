import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from rich_choice import compare_candidates, decide, validate_choice


def pair():
    result = {'verdict': 'B', 'advantages': [{'candidate': 'B', 'path': '/texts/persona',
              'quote': 'Sjutton.', 'reason': 'Stämmer med tidslinjen.'}],
              'regressions': [], 'uncertainties': [], 'reason': 'Tidslinjen stämmer.'}
    first = {'label_map': {'A': 'original', 'B': 'proposed'}, 'result': result}
    second = copy.deepcopy(first)
    second['label_map'] = {'A': 'proposed', 'B': 'original'}
    second['result']['verdict'] = 'A'
    second['result']['advantages'][0]['candidate'] = 'A'
    return [first, second]


class ChoiceTests(unittest.TestCase):
    def test_accepts_supported_order_stable_advantage(self):
        self.assertEqual(decide(pair())['selected'], 'proposed')

    def test_equivalence_uncertainty_or_position_preference_retains_original(self):
        for verdict in ('equivalent', 'uncertain', 'B'):
            comparisons = pair()
            comparisons[1]['result']['verdict'] = verdict
            self.assertEqual(decide(comparisons)['selected'], 'original')

    def test_reported_loss_or_unresolved_question_blocks_revision(self):
        comparisons = pair()
        comparisons[1]['result']['regressions'] = [{'candidate': 'A', 'severity': 'material'}]
        self.assertEqual(decide(comparisons)['selected'], 'original')
        comparisons = pair()
        comparisons[0]['result']['uncertainties'] = ['Oklar familjerelation.']
        self.assertEqual(decide(comparisons)['selected'], 'original')

    def test_invalid_original_is_never_accepted_by_default(self):
        result = decide([], original_errors=['Inconsistent chronology'])
        self.assertEqual(result['selected'], 'original')
        self.assertEqual(result['hard_check_status'], 'unresolved')
        self.assertEqual(result['semantic_acceptance'], 'not_established_by_selection')
        self.assertEqual(decide(pair(), proposed_errors=['Bad schema'])['selected'], 'original')

    def test_same_order_twice_is_not_confirmation(self):
        comparisons = pair()
        comparisons[1]['label_map'] = comparisons[0]['label_map']
        with self.assertRaises(ValueError):
            decide(comparisons)

    def test_quotes_must_exist_in_correct_candidate(self):
        candidates = {'A': {'texts': {'persona': 'Sexton.'}}, 'B': {'texts': {'persona': 'Sjutton.'}}}
        self.assertEqual(validate_choice(pair()[0]['result'], candidates), [])
        candidates['B']['texts']['persona'] = 'Något annat.'
        self.assertTrue(validate_choice(pair()[0]['result'], candidates))

    def test_identical_candidates_skip_inference_and_preserve_input(self):
        class Client:
            model = 'test-no-inference'
        original = {'texts': {'persona': 'En fullt användbar text.'}}
        before = copy.deepcopy(original)
        with tempfile.TemporaryDirectory() as tmp, patch('rich_choice.StageRunner') as runner:
            receipt = compare_candidates('x', original, copy.deepcopy(original), {}, tmp, Client())
        runner.assert_not_called()
        self.assertEqual(receipt['decision']['selected'], 'original')
        self.assertEqual(original, before)


if __name__ == '__main__':
    unittest.main()
