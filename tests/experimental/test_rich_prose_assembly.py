import copy
import unittest

from experiments.archive.rich_prose_assembly import units, allocation_errors, assemble
from rich_writer_interface import FIELD_MAP


class ProseAssemblyTests(unittest.TestCase):
    def setUp(self):
        self.raw = {"stycken": [f"Personen gör något med sin vän på plats nummer {i}. Det blir en kort stund tillsammans innan de går vidare."
                                  for i in range(11)],
                    "kunskaper": ["laga cykel"], "intressen": ["läsa böcker"]}
        self.allocation = {"falt": {field: [f"p{i}s1", f"p{i}s2"] for i, field in enumerate(FIELD_MAP, 1)}}

    def test_original_slices_and_fields_survive_exactly(self):
        before = copy.deepcopy(self.raw)
        for item in units(self.raw):
            self.assertEqual(item['text'], self.raw['stycken'][item['paragraph']-1][item['start']:item['end']])
        output = assemble(self.raw, self.allocation)
        self.assertEqual(list(output['profile_fields']['texts'].values()), self.raw['stycken'])
        self.assertEqual(output['profile_fields']['skills_and_expertise_list'], self.raw['kunskaper'])
        self.assertEqual(output['receipt']['units'], 22)
        self.assertEqual(self.raw, before)

    def test_missing_duplicates_unknown_reordering_and_sparse_fields_fail(self):
        labels = list(FIELD_MAP)
        for kind in ('missing', 'duplicate', 'unknown', 'reordered', 'sparse'):
            a = copy.deepcopy(self.allocation)
            if kind == 'missing': a['falt'][labels[0]].pop()
            if kind == 'duplicate': a['falt'][labels[1]].append('p1s1')
            if kind == 'unknown': a['falt'][labels[0]][0] = 'invented'
            if kind == 'reordered': a['falt'][labels[0]].reverse()
            if kind == 'sparse':
                a['falt'][labels[1]] = a['falt'][labels[0]] + a['falt'][labels[1]]
                a['falt'][labels[0]] = []
            with self.subTest(kind=kind):
                self.assertTrue(allocation_errors(self.raw, a))
                with self.assertRaises(ValueError): assemble(self.raw, a)

    def test_abbreviations_quotes_and_paragraph_whitespace(self):
        raw = {'stycken': ['  Hon läser bl.a. noveller. ”Kom hit!” säger hon.  ', 'A. Lind bor i huset. Han går ut.'],
               'kunskaper':['x'],'intressen':['y']}
        pieces = units(raw)
        self.assertEqual(pieces[0]['text'], 'Hon läser bl.a. noveller.')
        self.assertEqual(pieces[1]['text'], '”Kom hit!” säger hon.')
        self.assertEqual(pieces[2]['text'], 'A. Lind bor i huset.')
        for i, paragraph in enumerate(raw['stycken'], 1):
            self.assertEqual(''.join(x['text'] for x in pieces if x['paragraph']==i).replace(' ', ''), paragraph.strip().replace(' ', ''))


if __name__ == '__main__': unittest.main()
