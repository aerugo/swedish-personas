import copy
import unittest

from rich_styleguide import SYSTEM
from rich_writer_interface import FIELD_MAP, normalize_prose
from experiments.archive.rich_writer_stages import FIRST, SECOND, PREVIOUS, combine, next_payload, system_for, validate_part


class StagedFinalWriterTests(unittest.TestCase):
    def setUp(self):
        self.first = {'texter': {label: 'Hon ringer sin syster och frågar efter den borttappade nyckeln.' for label in FIRST},
                      'kunskaper': ['läsa byggritningar'], 'intressen': ['amatörteater']}
        self.second = {'texter': {label: 'Han tar fram brevet igen.\n\nDet ligger kvar på köksbordet.' for label in SECOND}}

    def test_exact_roundtrip_to_all_eleven_public_fields(self):
        before = copy.deepcopy([self.first, self.second])
        public = normalize_prose(combine(self.first, self.second))
        self.assertEqual(set(public['texts']), set(FIELD_MAP.values()))
        for raw in (self.first, self.second):
            for label, value in raw['texter'].items():
                self.assertEqual(public['texts'][FIELD_MAP[label]], value)
        self.assertEqual(public['hobbies_and_interests_list'], ['amatörteater'])
        self.assertEqual(before, [self.first, self.second])

    def test_incomplete_duplicate_or_wrong_stage_cannot_be_merged(self):
        for bad in ({'texter': {}}, {**self.second, 'kunskaper': ['extra']}, self.first):
            self.assertTrue(validate_part(bad, 'portraits'))
            with self.assertRaises(ValueError):
                combine(self.first, bad)
        missing = copy.deepcopy(self.first)
        missing.pop('intressen')
        with self.assertRaises(ValueError):
            next_payload({}, missing)

    def test_second_payload_preserves_all_constraints_and_swedish_principles(self):
        original = {'statistiska_ramar': {'innehall': [{'id': 'example', 'value': 'uncertain'}]},
                    'berattelsematerial': [{'text': 'Ett förenligt förslag'}], 'prioriterade_uppgifter': ['one']}
        before = copy.deepcopy(original)
        payload = next_payload(original, self.first)
        self.assertEqual({k: v for k, v in payload.items() if k != PREVIOUS}, original)
        self.assertEqual(payload[PREVIOUS], self.first)
        payload['statistiska_ramar']['innehall'][0]['value'] = 'changed-copy'
        self.assertEqual(original, before)
        for stage in ('attributes', 'portraits'):
            self.assertTrue(system_for(stage).startswith(SYSTEM.split('\nUTDATA\n')[0]))
        with self.assertRaises(ValueError):
            next_payload(payload, self.first)


if __name__ == '__main__':
    unittest.main()
