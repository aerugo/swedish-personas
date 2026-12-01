import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from rich_believability import classify, revision_allowed, validate_score


class BelievabilityTests(unittest.TestCase):
    def test_only_lowest_class_can_trigger_revision(self):
        self.assertTrue(revision_allowed({'score': 1}))
        for score in (2, 3, 4, 5):
            self.assertFalse(revision_allowed({'score': score}))

    def test_invalid_output_cannot_be_treated_as_passing_or_revision_authority(self):
        for result in ({'score': True}, {'score': '1'}, {'score': 0}, {'score': 6}, {}, {'score': 1, 'reason': 'rewrite'}):
            self.assertTrue(validate_score(result))
            with self.assertRaises(ValueError):
                revision_allowed(result)

    def test_short_output_and_cached_result_do_not_generate_revision(self):
        class Client:
            model = 'test-only'
            calls = 0
            def chat(self, messages, **kwargs):
                self.calls += 1
                self.options = kwargs
                return {'text': '{"score":3}'}
        client = Client()
        with tempfile.TemporaryDirectory() as tmp:
            result = classify('x', {'person': 'An unusual fictional life'}, tmp, client)
            again = classify('x', {'person': 'An unusual fictional life'}, tmp, client)
        self.assertEqual(result, again)
        self.assertFalse(result['revision_allowed'])
        self.assertEqual(client.calls, 1)
        self.assertEqual(client.options['max_tokens'], 32)

    def test_invalid_classifier_output_costs_one_call_and_grants_no_authority(self):
        class Client:
            model = 'test-invalid'
            calls = 0
            def chat(self, messages, **kwargs):
                self.calls += 1
                return {'text': 'This should be changed.'}
        client = Client()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                classify('x', {'person': 'A person'}, tmp, client)
        self.assertEqual(client.calls, 1)


if __name__ == '__main__':
    unittest.main()
