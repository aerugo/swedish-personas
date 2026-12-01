"""Offline exact-request, accounting and recovery tests for the 2x2 wrapper."""
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'research/rich_personas/methods'))
import decoding_run as runner


@unittest.skipUnless(runner.CURRENT.exists() and runner.PREFERRED.exists(), 'Archived fixture unavailable')
class DecodingRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='decoding-offline-')
        cls.template = Path(cls.temp.name) / 'template'
        with redirect_stdout(io.StringIO()):
            runner.prepare(cls.template)
        cls.cases = runner.read_json(cls.template / 'cases.json')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.run = Path(self.temp.name) / self._testMethodName
        shutil.copytree(self.template, self.run)
        self.calls, self.instances = [], []
        self.bad = None
        owner, lookup = self, {}
        for case in self.cases:
            raw = runner.read_json(self.template / 'source_snapshot' / case['id'] / 'prose.json')['result']
            for arm in runner.ARMS:
                lookup[runner.digest(runner.request_variant(case['source_request'], arm))] = (arm, case['id'], raw)

        class FakeClient:
            def __init__(self, model, *, enable_thinking, **kwargs):
                assert type(enable_thinking) is bool
                self.model, self.enable_thinking = model, enable_thinking
                owner.instances.append(self)

            def chat(self, messages, *, temperature, max_tokens):
                request = {'model': self.model, 'messages': copy.deepcopy(messages),
                           'temperature': temperature, 'max_tokens': max_tokens, 'stream': False,
                           'chat_template_kwargs': {'enable_thinking': self.enable_thinking}}
                arm, ident, raw = lookup[runner.digest(request)]
                owner.calls.append((arm, ident))
                text = '{}' if owner.bad == (arm, ident) else json.dumps(raw, ensure_ascii=False)
                reasoning = 400 if self.enable_thinking else 0
                usage = {'prompt_tokens': 12000, 'completion_tokens': 1000 + reasoning,
                         'total_tokens': 13000 + reasoning,
                         'completion_tokens_details': {'reasoning_tokens': reasoning}}
                response = {'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}],
                            'usage': usage, 'id': 'offline-' + str(len(owner.calls))}
                return {'model': self.model, 'request': request, 'text': text, 'usage': usage,
                        'response': response, 'raw_response': json.dumps(response), 'transport_errors': [],
                        'request_sha256': runner.digest(request), 'offline_fake': True}
        self.fake = FakeClient

    def infer(self):
        with patch.object(runner, 'GroundedClient', self.fake), redirect_stdout(io.StringIO()):
            runner.infer(self.run, workers=2)

    def test_factorial_requests_change_only_two_declared_options(self):
        for case in self.cases:
            source = case['source_request']
            original = copy.deepcopy(source)
            for arm in runner.ARMS:
                request = runner.request_variant(source, arm)
                self.assertEqual(request['temperature'], runner.TEMPERATURES[arm])
                self.assertIs(request['chat_template_kwargs']['enable_thinking'], runner.THINKING[arm])
                actual = copy.deepcopy(request)
                actual.pop('chat_template_kwargs')
                actual['temperature'] = 0.7
                self.assertEqual(runner.digest(actual), runner.digest(source))
                self.assertEqual(request['messages'][1]['content'].encode(), source['messages'][1]['content'].encode())
                self.assertTrue(runner.estimate_request_budget(request)['dispatch_allowed'])
            self.assertEqual(source, original)
        manifest = runner.read_json(self.run / 'manifest.json')
        self.assertEqual(manifest['submission_order'], runner.submission_order(self.cases))
        self.assertTrue(all(c['observed_offset'] == 1 for c in manifest['mode_template_checks']))

    def test_sixteen_responses_exact_usage_fidelity_zero_call_resume_and_prepare_guard(self):
        self.infer()
        self.assertEqual(len(self.calls), 16)
        self.assertCountEqual(self.calls, [(a, c['id']) for c in self.cases for a in runner.ARMS])
        self.infer()
        self.assertEqual(len(self.calls), 16)
        self.assertEqual(len(self.instances), 2)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual((summary['completed_cells'], summary['failed_cells'], summary['pending_cells']), (16, 0, 0))
        self.assertEqual(summary['new_writer_usage']['responses'], 16)
        self.assertEqual(summary['new_writer_usage']['total_tokens'], 211200)
        self.assertEqual(summary['new_writer_usage']['reported_reasoning_tokens'], 3200)
        for case in self.cases:
            for arm in runner.ARMS:
                profile = runner.read_json(self.run / 'arms' / arm / 'profiles' / (case['id'] + '.json'))
                for key in ('texts', 'skills_and_expertise_list', 'hobbies_and_interests_list', 'base', 'selected_components', 'life_record'):
                    self.assertEqual(profile[key], case['source_profile'][key])
                self.assertEqual(profile['writer_contract']['temperature'], runner.TEMPERATURES[arm])
                self.assertIs(profile['writer_contract']['enable_thinking'], runner.THINKING[arm])
                self.assertEqual(profile['source_writer_contract'], case['source_profile'].get('writer_contract'))
        with self.assertRaisesRegex(ValueError, 'Preparation cannot overwrite'):
            runner.prepare(self.run)
        self.assertEqual(summary, runner.read_json(self.run / 'summary.json'))

    def test_invalid_completed_response_remains_terminal_and_counted(self):
        self.bad = ('thinking', self.cases[0]['id'])
        with self.assertRaises(SystemExit):
            self.infer()
        self.bad = None
        with self.assertRaises(SystemExit):
            self.infer()
        self.assertEqual(len(self.calls), 16)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual(summary['failed_cells'], 1)
        self.assertEqual(summary['new_writer_usage']['responses'], 16)
        self.assertEqual(summary['unknown_dispatches'], 0)

    def test_orphan_and_uncertain_dispatch_never_requery(self):
        self.infer()
        for arm, received in [('control', True), ('thinking', False)]:
            folder = self.run / 'arms' / arm / 'stages' / self.cases[0]['id']
            (folder / 'prose.json').unlink()
            (self.run / 'arms' / arm / 'profiles' / (self.cases[0]['id'] + '.json')).unlink()
            if not received:
                (folder / 'prose.attempt1.json').unlink()
        with self.assertRaises(SystemExit):
            self.infer()
        self.assertEqual(len(self.calls), 16)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual(summary['failed_cells'], 2)
        self.assertEqual(summary['unknown_dispatches'], 1)
        self.assertEqual(summary['new_writer_usage']['responses'], 15)

    def test_request_and_accepted_result_tamper_rejected(self):
        path = self.run / 'requests/thinking' / (self.cases[0]['id'] + '.json')
        original = path.read_bytes()
        value = runner.read_json(path)
        value['chat_template_kwargs']['enable_thinking'] = False
        runner.write_json(path, value)
        with self.assertRaisesRegex(ValueError, 'Frozen input changed'):
            self.infer()
        self.assertEqual(self.calls, [])
        path.write_bytes(original)
        self.infer()
        stage = self.run / 'arms/control/stages' / self.cases[0]['id'] / 'prose.json'
        value = runner.read_json(stage)
        value['result']['texter']['Porträtt'] += ' Changed.'
        runner.write_json(stage, value)
        with self.assertRaisesRegex(ValueError, 'Accepted result differs'):
            self.infer()
        self.assertEqual(len(self.calls), 16)

    def test_context_gate_before_dispatch_and_profile_only_recovery(self):
        with patch.object(runner, 'estimate_request_budget', return_value={'dispatch_allowed': False}):
            with self.assertRaises(SystemExit):
                self.infer()
        self.assertEqual(self.calls, [])
        self.assertFalse(list(self.run.glob('arms/*/stages/*/dispatch.json')))
        self.assertEqual(runner.read_json(self.run / 'summary.json')['unknown_dispatches'], 0)
        shutil.rmtree(self.run)
        shutil.copytree(self.template, self.run)
        self.infer()
        profile = self.run / 'arms/control/profiles' / (self.cases[0]['id'] + '.json')
        original = profile.read_bytes()
        profile.unlink()
        self.infer()
        self.assertEqual(profile.read_bytes(), original)
        self.assertEqual(len(self.calls), 16)


if __name__ == '__main__':
    unittest.main()
