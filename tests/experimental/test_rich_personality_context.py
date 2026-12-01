import copy
import unittest

from rich_personality_aspects import ASPECTS
from experiments.archive.rich_personality_context import context, replace_sketch
from rich_temperament_aspects import LIFE_APPENDIX


class DefinedContextTests(unittest.TestCase):
    def test_each_score_is_preserved_and_separately_defined(self):
        scores = dict(zip(ASPECTS, range(40, 50)))
        result = context(scores)
        self.assertEqual({r['id']: r['poang'] for r in result['aspekter']}, scores)
        self.assertEqual(len(result['aspekter']), 10)
        self.assertEqual(context(scores), result)
        self.assertEqual(set(result), {'version', 'status', 'skala', 'riktning', 'aspekter'})

    def test_exact_replacement_leaves_facts_and_other_system_text_untouched(self):
        source = {'base': {'name': 'test'}, 'components': [{'id': 'x', 'value': 4}],
                  'established_work': {'title': 'test'}, 'temperament_tolkning': 'prior sketch'}
        before = copy.deepcopy(source)
        system = 'Original life/family/source instructions' + '\n\n' + LIFE_APPENDIX
        new_system, new_payload = replace_sketch(system, source, {n: 50 for n in ASPECTS})
        self.assertEqual(source, before)
        del before['temperament_tolkning']
        self.assertEqual({k:v for k,v in new_payload.items() if k != 'personlighet_aspekter'}, before)
        self.assertTrue(new_system.startswith('Original life/family/source instructions\n\n'))
        self.assertNotIn('temperament_tolkning', new_payload)
        with self.assertRaises(ValueError):
            replace_sketch(system + 'changed suffix', source, {n: 50 for n in ASPECTS})

    def test_rejects_partial_or_nonnumeric_profiles(self):
        for scores in ({'extraversion': 50}, {n: True for n in ASPECTS}, {n: 81 for n in ASPECTS}):
            with self.assertRaises(ValueError):
                context(scores)


if __name__ == '__main__':
    unittest.main()
