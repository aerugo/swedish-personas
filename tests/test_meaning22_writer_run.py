"""Offline bounded writer experiment; actual StageRunner and frozen recipe21."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'research/rich_personas/methods'))
import meaning22_writer_run as runner
from rich_writer_interface import FIELD_MAP


class MeaningWriterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='meaning22-offline-')
        cls.root = Path(cls.temp.name)
        cls.prompt = cls.root/'prompt.txt'
        cls.plan = cls.root/'plan.md'
        methods = ROOT/'research/rich_personas/methods'
        shutil.copyfile(methods/'writer_meaning22_sv.txt', cls.prompt)
        shutil.copyfile(methods/'writer_meaning22_sv.provenance.json', cls.prompt.with_suffix('.provenance.json'))
        shutil.copyfile(methods/'MEANING22_EXPERIMENT_2026-11-29.md', cls.plan)
        cls.template = cls.root/'template'
        runner.prepare(cls.template, cls.prompt, cls.plan)
        cls.cases = runner.read(cls.template/'cases.json')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.run = self.root/self._testMethodName
        shutil.copytree(self.template, self.run)
        self.calls, self.invalid, self.disconnect = [], set(), set()
        owner = self
        cases = {c['source_request']['messages'][1]['content']:c for c in self.cases}
        class Client:
            def __init__(self, model, **kwargs):
                self.model, self.url = model, runner.NVIDIA_URL
                self.reasoning_effort = self.enable_thinking = None
            def chat(self, messages, *, temperature, max_tokens):
                case = cases[messages[1]['content']]
                owner.calls.append((case['id'], copy.deepcopy(messages), temperature, max_tokens))
                if case['id'] in owner.disconnect:
                    raise TimeoutError('Offline uncertain dispatch; no response')
                profile = case['source_profile']
                raw = {'texter':{label:profile['texts'][field] for label,field in FIELD_MAP.items()},
                       'kunskaper':profile['skills_and_expertise_list'], 'intressen':profile['hobbies_and_interests_list']}
                text = '{' if case['id'] in owner.invalid else json.dumps(raw,ensure_ascii=False)
                request = {'model':self.model,'messages':messages,'temperature':temperature,'max_tokens':max_tokens,'stream':False}
                usage = {'prompt_tokens':100,'completion_tokens':20,'total_tokens':120}
                response = {'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text}}], 'usage':usage}
                return {'model':self.model,'endpoint':self.url,'request':request,'text':text,
                        'response':response,'raw_response':json.dumps(response),'usage':usage,'transport_errors':[],
                        'request_sha256':hashlib.sha256(json.dumps(request,ensure_ascii=False).encode()).hexdigest()}
        self.client = Client

    def infer(self):
        with patch.object(runner,'GroundedClient',self.client):
            return runner.infer(self.run,workers=2)

    def test_only_system_span_changes_and_all_fixed_profiles_remain_exact(self):
        manifest, cases, prompt = runner.frozen_inputs(self.run)
        self.assertEqual(len(cases),3)
        self.assertEqual([c['source_profile']['relationship_context']['applicable'] for c in cases],[True,False,True])
        for case in cases:
            before, after = case['source_request'], runner.candidate_request(case,prompt)
            self.assertEqual(after['messages'][1],before['messages'][1])
            after['messages'][0]['content'] = before['messages'][0]['content']
            self.assertEqual(after,before)
        result = self.infer()
        self.assertEqual((result['completed_n'],result['failed_n'],len(self.calls)),(3,0,3))
        for case in cases:
            profile = runner.read(self.run/'profiles'/(case['id']+'.json'))
            for key in ('base','initial_components','selected_components','life_record','work_record','established_work',
                        'narrative_selection','entrypoint_plan','relationship_context'):
                self.assertEqual(profile[key],case['source_profile'][key])
            self.assertEqual(profile['texts'],case['source_profile']['texts'])
            self.assertEqual(profile['stage_scope'],'writer_only')
            self.assertNotEqual(profile['writer_contract']['prompt_sha256'],runner.styleguide.PROMPT_SHA256)
            self.assertTrue(profile['generation_contract']['experimental_writer_only'])
            self.assertEqual(list((self.run/'stages'/case['id']).glob('*attempt*.json')),
                             [self.run/'stages'/case['id']/'prose.attempt1.json'])
        self.assertEqual(result['new_writer_usage']['responses'],3)
        self.assertFalse(result['historical_baseline_usage_included'])
        self.assertTrue(all(call[2:] == (.7,8192) for call in self.calls))
        self.infer()
        self.assertEqual(len(self.calls),3)
        # A saved response with a missing derived profile is resumed without a
        # second dispatch; no prior life/classifier/work response is inferred.
        (self.run/'profiles'/(cases[0]['id']+'.json')).unlink()
        self.infer()
        self.assertEqual(len(self.calls),3)

    def test_received_failure_and_unknown_dispatch_remain_terminal_without_retry(self):
        self.invalid.add(self.cases[0]['id'])
        self.disconnect.add(self.cases[1]['id'])
        result = self.infer()
        self.assertEqual((result['completed_n'],result['failed_n'],len(self.calls)),(1,2,3))
        self.assertEqual(result['new_writer_usage']['responses'],2)
        self.infer()
        self.assertEqual(len(self.calls),3)
        self.assertEqual(runner.read(self.run/'stages'/self.cases[0]['id']/'prose.attempt1.json')['receipt']['text'],'{')
        self.assertTrue((self.run/'stages'/self.cases[1]['id']/'prose.dispatch1.json').is_file())
        self.assertFalse((self.run/'stages'/self.cases[1]['id']/'prose.attempt1.json').exists())
        self.assertFalse(list((self.run/'stages').glob('*/*attempt2.json')))

    def test_changed_source_prompt_and_helper_rejected_before_dispatch(self):
        manifest = runner.read(self.run/'manifest.json')
        for relative in ('source_snapshot/profiles.jsonl','experiment_inputs/prompt.txt','experiment_inputs/runner.py',
                         'code_snapshot/src/rich_styleguide.py'):
            path = self.run/relative
            original = path.read_bytes()
            path.write_bytes(original+b'\n')
            try:
                with self.subTest(relative=relative), self.assertRaises(ValueError):
                    self.infer()
            finally:
                path.write_bytes(original)
        self.assertEqual(self.calls,[])
        # The source prompt itself, not only its local frozen copy, is bound.
        original = self.prompt.read_bytes()
        self.prompt.write_bytes(original+b'\n')
        try:
            with self.assertRaises(ValueError):
                self.infer()
        finally:
            self.prompt.write_bytes(original)
        self.assertEqual(self.calls,[])

    def test_preparation_has_no_calls_and_refuses_hidden_prompt_change_or_overwrite(self):
        candidate = self.root/'extra-prompt.txt'
        candidate.write_text(self.prompt.read_text()+'\nExtra instruction.')
        shutil.copyfile(self.prompt.with_suffix('.provenance.json'),candidate.with_suffix('.provenance.json'))
        with self.assertRaisesRegex(ValueError,'Prompt differs'):
            runner.prepare(self.root/'bad-prompt-run',candidate,self.plan)
        with self.assertRaisesRegex(ValueError,'empty experiment'):
            runner.prepare(self.run,self.prompt,self.plan)
        self.assertEqual(self.calls,[])
        self.assertFalse((self.run/'stages').exists())
        self.assertTrue(all(b['dispatch_allowed'] and b['max_tokens']==8192
                            and not b['messages_truncated'] and not b['output_allowance_reduced']
                            for b in runner.read(self.run/'manifest.json')['context_budgets']))




def load_tests(loader, tests, pattern):
    # This protocol deliberately binds a historical implementation and receipts.
    from experiments.archive.frozen_runtime import historical_suite
    return historical_suite(__name__, tests, __file__, 'gemma_relationship21_check')


if __name__ == '__main__':
    unittest.main()
