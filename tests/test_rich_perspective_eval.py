import copy
import json
import unittest
from pathlib import Path

from rich_perspective_eval import payload,validate


class PerspectiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        cls.profile=json.loads((root/'artifacts/rich/gemma_current30_fresh20_verified/profiles.jsonl').read_text().splitlines()[2])

    def test_nested_conditions_keep_source_and_scores_without_leaking_biography(self):
        p=copy.deepcopy(self.profile); before=copy.deepcopy(p); source={'fact':'unchanged'}
        minimal=payload(p,source,'demographics');stats=payload(p,source,'statistics');bio=payload(p,source,'biography')
        self.assertNotIn('statistiska_uppgifter',minimal)
        self.assertNotIn('biografi',stats)
        self.assertEqual({k:v for k,v in bio.items() if k!='biografi'},stats)
        self.assertEqual(bio['biografi']['texts'],p['texts'])
        for output in (minimal,stats,bio):self.assertEqual(output['kalla'],source)
        by_id={a['id']:a for a in stats['statistiska_uppgifter']['items']}
        original=next(a for a in p['selected_components'] if a['id']=='personality_bfas_aspects')
        self.assertEqual(by_id['personality_bfas_aspects']['value'],original['value'])
        bio['biografi']['texts']['persona']='changed';bio['kalla']['fact']='changed'
        self.assertEqual(p,before);self.assertEqual(source,{'fact':'unchanged'})

    def test_response_validation_checks_shape_not_viewpoint(self):
        self.assertTrue(validate({'svar':'kort'}))
        self.assertTrue(validate({'svar':'ord '*50,'score':5}))
        self.assertFalse(validate({'svar':'ord '*50}))
        with self.assertRaises(ValueError):payload(self.profile,{},'invented')


if __name__=='__main__':unittest.main()
