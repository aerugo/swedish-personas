"""Offline study-wrapper checks with archived inputs and a fake transport."""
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'research/rich_personas/methods'))
import material_position_run as runner
from experiments.archive.rich_material_position import reorder_payload, request_variant


@unittest.skipUnless(runner.RECENT.exists() and runner.BROAD.exists(), 'Archived fixture unavailable')
class MaterialPositionRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='material-position-offline-')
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
        lookup, owner = {}, self
        for case in self.cases:
            accepted = runner.read_json(self.template / 'source_snapshot' / case['id'] / 'prose.json')
            for arm in runner.ARMS:
                request = request_variant(case['source_request'], arm)
                lookup[runner.digest(request['messages'])] = (arm, case['id'], accepted['result'])

        class FakeClient:
            def __init__(self, model, **kwargs):
                self.model = model
                owner.instances.append(self)

            def chat(self, messages, *, temperature, max_tokens):
                arm, ident, raw = lookup[runner.digest(messages)]
                owner.calls.append((arm, ident))
                request = {'model': self.model, 'messages': copy.deepcopy(messages),
                           'temperature': temperature, 'max_tokens': max_tokens, 'stream': False}
                text = '{}' if owner.bad == (arm, ident) else json.dumps(raw, ensure_ascii=False)
                usage = {'prompt_tokens': 12000, 'completion_tokens': 1000, 'total_tokens': 13000}
                response = {'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}],
                            'usage': usage, 'id': 'offline-' + str(len(owner.calls))}
                return {'model': self.model, 'request': request, 'text': text, 'usage': usage,
                        'response': response, 'raw_response': json.dumps(response), 'transport_errors': [],
                        'request_sha256': runner.digest(request), 'offline_fake': True}
        self.fake = FakeClient

    def infer(self):
        with patch.object(runner, 'GroundedClient', self.fake), redirect_stdout(io.StringIO()):
            runner.infer(self.run, workers=2)

    def test_exact_requests_and_typed_nested_identity(self):
        for case in self.cases:
            original = case['source_request']
            untouched = copy.deepcopy(original)
            control, candidate = (request_variant(original, a) for a in runner.ARMS)
            self.assertEqual(runner.digest(original), runner.digest(control))
            self.assertEqual(original, untouched)
            old = json.loads(original['messages'][1]['content'])
            new = json.loads(candidate['messages'][1]['content'])
            self.assertEqual(list(new), list(old)[1:] + ['berattelsematerial'])
            for key in old:
                self.assertEqual(json.dumps(old[key], ensure_ascii=False), json.dumps(new[key], ensure_ascii=False))
            self.assertEqual({k: v for k, v in original.items() if k != 'messages'},
                             {k: v for k, v in candidate.items() if k != 'messages'})
            self.assertEqual(original['messages'][0], candidate['messages'][0])
        mixed = {'berattelsematerial': [{'z': False, 'a': 0, 'n': None, 'empty': '', 'list': [True, 1, 0.0]}],
                 'unknown': {'y': False, 'x': {'b': 0, 'a': None}}, 'absent': []}
        projected = reorder_payload(mixed)
        self.assertEqual(list(projected), ['unknown', 'absent', 'berattelsematerial'])
        for key in mixed:
            self.assertEqual(json.dumps(mixed[key]), json.dumps(projected[key]))
        projected['berattelsematerial'][0]['z'] = True
        self.assertIs(mixed['berattelsematerial'][0]['z'], False)

    def test_twelve_responses_fidelity_and_zero_call_resume(self):
        self.infer()
        self.assertEqual(len(self.calls), 12)
        self.assertCountEqual(self.calls, [(a, c['id']) for c in self.cases for a in runner.ARMS])
        self.infer()
        self.assertEqual(len(self.calls), 12)
        self.assertEqual(len(self.instances), 1)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual((summary['completed_cells'], summary['pending_cells'], summary['failed_cells']), (12, 0, 0))
        self.assertEqual(summary['new_writer_usage']['responses'], 12)
        self.assertEqual(summary['new_writer_usage']['total_tokens'], 156000)
        preserved = {p: p.read_bytes() for p in self.run.glob('arms/*/profiles.jsonl')}
        with self.assertRaisesRegex(ValueError, 'Preparation cannot overwrite'):
            runner.prepare(self.run)
        self.assertTrue(all(p.read_bytes() == data for p, data in preserved.items()))
        self.assertEqual(summary, runner.read_json(self.run / 'summary.json'))
        for case in self.cases:
            for arm in runner.ARMS:
                profile = runner.read_json(self.run / 'arms' / arm / 'profiles' / (case['id'] + '.json'))
                for key in ('texts', 'skills_and_expertise_list', 'hobbies_and_interests_list',
                            'base', 'selected_components', 'life_record'):
                    self.assertEqual(profile[key], case['source_profile'][key])
                self.assertEqual(profile['export_scope'], runner.SCOPE)

    def test_invalid_received_response_terminal(self):
        self.bad = ('material_last', self.cases[0]['id'])
        with self.assertRaises(SystemExit):
            self.infer()
        self.bad = None
        with self.assertRaises(SystemExit):
            self.infer()
        self.assertEqual(len(self.calls), 12)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual(summary['failed_cells'], 1)
        self.assertEqual(summary['new_writer_usage']['responses'], 12)
        self.assertEqual(summary['unknown_dispatches'], 0)
        failure = runner.read_json(self.run / 'arms/material_last/failures.json')[0]
        self.assertTrue(failure['received_response'])

    def test_orphan_receipt_and_uncertain_dispatch_never_requery(self):
        self.infer()
        for arm, received in zip(runner.ARMS, (True, False)):
            folder = self.run / 'arms' / arm / 'stages' / self.cases[0]['id']
            (folder / 'prose.json').unlink()
            (self.run / 'arms' / arm / 'profiles' / (self.cases[0]['id'] + '.json')).unlink()
            if not received:
                (folder / 'prose.attempt1.json').unlink()
        with self.assertRaises(SystemExit):
            self.infer()
        self.assertEqual(len(self.calls), 12)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual(summary['failed_cells'], 2)
        self.assertEqual(summary['unknown_dispatches'], 1)
        self.assertEqual(summary['new_writer_usage']['responses'], 11)

    def test_bound_input_and_received_output_tamper_rejected(self):
        request = self.run / 'requests/control' / (self.cases[0]['id'] + '.json')
        old = request.read_bytes()
        modified = runner.read_json(request)
        modified['temperature'] = 0.8
        runner.write_json(request, modified)
        with self.assertRaisesRegex(ValueError, 'Frozen input changed'):
            self.infer()
        self.assertEqual(self.calls, [])
        request.write_bytes(old)
        self.infer()
        folder = self.run / 'arms/control/stages' / self.cases[0]['id']
        stage = runner.read_json(folder / 'prose.json')
        stage['result']['texter']['Porträtt'] += ' Changed.'
        runner.write_json(folder / 'prose.json', stage)
        with self.assertRaisesRegex(ValueError, 'Accepted result differs'):
            self.infer()
        self.assertEqual(len(self.calls), 12)

    def test_offline_context_gate_and_profile_only_recovery(self):
        with patch.object(runner, 'estimate_budget', return_value={'dispatch_allowed': False}):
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
        self.assertEqual(len(self.calls), 12)


if __name__ == '__main__':
    unittest.main()
