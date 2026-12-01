"""Bounded two-stage wrapper regression checks; real StageRunner, fake client."""
import copy
import hashlib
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
import continuous_life_run as runner
from rich_writer_interface import FIELD_MAP


@unittest.skipUnless(runner.BASELINE.exists(), 'Archived research fixture unavailable')
class ContinuousRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='continuous-life-offline-')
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
        self.fail_stage = None
        self.finish_reason = 'stop'
        self.actual_prompt_tokens = 21000
        owner, lookup = self, {}
        for case in self.cases:
            for arm in runner.ARMS:
                old = case['source_profile']
                result = {'major_attribute_additions': []}
                if arm == 'notes':
                    result['details'] = copy.deepcopy(old['life_record']['details'])
                else:
                    result['life_account_sv'] = '\n\n'.join(d['text'] for d in old['life_record']['details'])
                errors = runner.validate_life(result, case, arm)
                self.assertEqual(errors, [], (case['id'], arm, errors))
                life = runner.assemble(result, case, arm)
                life_payload, _ = runner.stage_input(case, arm, 'life')
                writer_payload, _ = runner.stage_input(case, arm, 'prose', life)
                raw_writer = {'texter': {label: old['texts'][field] for label, field in FIELD_MAP.items()},
                              'kunskaper': old['skills_and_expertise_list'], 'intressen': old['hobbies_and_interests_list']}
                for stage, payload, raw in (('life', life_payload, result), ('prose', writer_payload, raw_writer)):
                    messages = runner.messages_for(runner.prompts()[arm][stage], payload)
                    lookup[runner.digest(messages)] = (arm, case['id'], stage, raw)

        class FakeClient:
            def __init__(self, model, **kwargs):
                self.model, self.url, self.reasoning_effort = model, 'offline://fake', None
                owner.instances.append(self)

            def chat(self, messages, *, temperature, max_tokens):
                arm, ident, stage, raw = lookup[runner.digest(messages)]
                owner.calls.append((arm, ident, stage))
                text = '{}' if owner.fail_stage == stage else json.dumps(raw, ensure_ascii=False)
                request = {'model': self.model, 'messages': copy.deepcopy(messages),
                           'temperature': temperature, 'max_tokens': max_tokens, 'stream': False}
                usage = {'prompt_tokens': owner.actual_prompt_tokens, 'completion_tokens': 1400,
                         'total_tokens': owner.actual_prompt_tokens + 1400}
                response = {'id': 'offline-fake-' + str(len(owner.calls)), 'choices': [{'finish_reason': owner.finish_reason,
                            'message': {'role': 'assistant', 'content': text}}], 'usage': usage}
                return {'model': self.model, 'endpoint': self.url, 'request': request, 'text': text,
                        'response': response, 'raw_response': json.dumps(response), 'usage': usage,
                        'transport_errors': [], 'offline_fake': True,
                        'request_sha256': hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}
        self.fake = FakeClient

    def infer(self, preflight=False):
        with patch.object(runner, 'GroundedClient', self.fake), redirect_stdout(io.StringIO()):
            runner.infer(self.run, None, workers=2, preflight_only=preflight)

    def test_two_stage_preflight_full_cohort_exact_core_and_zero_call_resume(self):
        with self.assertRaisesRegex(ValueError, 'preflight-only'):
            self.infer()
        self.assertEqual(self.calls, [])
        inputs = runner.read_json(self.run / 'life_inputs.json')
        self.assertEqual(inputs['notes'], inputs['account'])
        self.infer(True)
        self.assertEqual(self.calls, [(a, runner.IDS[0], s) for a in runner.ARMS for s in ('life', 'prose')])
        self.infer()
        self.assertCountEqual(self.calls, [(a, i, s) for i in runner.IDS for a in runner.ARMS for s in ('life', 'prose')])
        self.assertEqual(len(self.calls), 16)
        self.infer()
        self.assertEqual(len(self.calls), 16)
        self.assertEqual(len(self.instances), 2)
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual(summary['completed_cells'], 8)
        self.assertEqual(summary['new_usage']['responses'], 16)
        for case in self.cases:
            for arm in runner.ARMS:
                p = runner.read_json(self.run / 'arms' / arm / 'profiles' / (case['id'] + '.json'))
                self.assertEqual(p['texts'], case['source_profile']['texts'])
                self.assertEqual(p['skills_and_expertise_list'], case['source_profile']['skills_and_expertise_list'])
                self.assertEqual(p['hobbies_and_interests_list'], case['source_profile']['hobbies_and_interests_list'])
                self.assertEqual({k: p['life_record'][k] for k in case['core']}, case['core'])
                self.assertEqual(p['base'], case['row']['base'])
                self.assertEqual(p['selected_components'], case['source_profile']['selected_components'])
                self.assertEqual(p['work_record'], case['source_profile']['work_record'])
                self.assertNotIn('life_audit', p)
                self.assertIn('life_account_sv' if arm == 'account' else 'details', p['life_record'])
                self.assertFalse(list((self.run / 'arms' / arm).glob('stages/*/*.attempt2.json')))

    def test_accepted_life_without_dispatched_writer_resumes_writer_only(self):
        self.infer(True)
        folder = self.run / 'arms/account/stages' / runner.IDS[0]
        for p in folder.glob('prose.*.json'):
            p.unlink()
        (folder / 'prose.json').unlink()
        (self.run / 'arms/account/profiles' / (runner.IDS[0] + '.json')).unlink()
        self.infer(True)
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(self.calls[-1], ('account', runner.IDS[0], 'prose'))
        self.assertEqual(sum(stage == 'life' for _, _, stage in self.calls), 2)

    def test_invalid_life_is_terminal_and_skips_writer_and_remaining_preflight(self):
        self.fail_stage = 'life'
        with self.assertRaises(SystemExit):
            self.infer(True)
        self.assertEqual(self.calls, [('notes', runner.IDS[0], 'life')])
        self.fail_stage = None
        with self.assertRaisesRegex(ValueError, 'Protocol stopped'):
            self.infer(True)
        self.assertEqual(len(self.calls), 1)
        self.assertTrue((self.run / 'arms/notes/stages' / runner.IDS[0] / 'life.attempt1.json').exists())
        self.assertFalse((self.run / 'arms/notes/stages' / runner.IDS[0] / 'prose.dispatch.json').exists())

    def test_orphan_and_uncertain_dispatch_never_requery(self):
        self.infer(True)
        folder = self.run / 'arms/account/stages' / runner.IDS[0]
        (folder / 'prose.json').unlink()
        (self.run / 'arms/account/profiles' / (runner.IDS[0] + '.json')).unlink()
        for received in (True, False):
            runner.write_json(self.run / 'arms/account/failures.json', [])
            if not received:
                (folder / 'prose.attempt1.json').unlink()
            with self.assertRaises(SystemExit):
                self.infer(True)
            self.assertEqual(len(self.calls), 4)
            failure = runner.read_json(self.run / 'arms/account/failures.json')[0]
            self.assertEqual(failure['received_response'], received)

    def test_offline_overflow_and_provider_truncation_stop_protocol(self):
        with patch.object(runner, 'estimate_budget', return_value={'passes': False, 'provider_exact': False}):
            with self.assertRaises(SystemExit):
                self.infer(True)
        self.assertEqual(self.calls, [])
        self.assertTrue((self.run / 'protocol_stop.json').exists())
        self.assertFalse(list(self.run.glob('arms/*/stages/*/*.dispatch.json')))
        self.assertEqual(runner.read_json(self.run / 'summary.json')['unknown_dispatches'], 0)
        shutil.rmtree(self.run)
        shutil.copytree(self.template, self.run)
        self.finish_reason = 'length'
        with self.assertRaises(SystemExit):
            self.infer(True)
        self.assertEqual(len(self.calls), 1)
        self.assertTrue((self.run / 'protocol_stop.json').exists())
        self.assertEqual(runner.read_json(self.run / 'summary.json')['new_usage']['responses'], 1)

    def test_accepted_writer_profile_recovery_and_tamper_rejection(self):
        self.infer(True)
        profile = self.run / 'arms/notes/profiles' / (runner.IDS[0] + '.json')
        original = profile.read_bytes()
        profile.unlink()
        self.infer(True)
        self.assertEqual(profile.read_bytes(), original)
        self.assertEqual(len(self.calls), 4)
        data = runner.read_json(profile)
        data['texts']['persona'] += ' changed'
        runner.write_json(profile, data)
        with self.assertRaises(ValueError):
            self.infer(True)
        self.assertEqual(len(self.calls), 4)
        profile.write_bytes(original)
        for relative in ('life_inputs.json', 'source_snapshot/profiles.jsonl', 'code_snapshot/src/rich_styleguide.py'):
            path = self.run / relative
            old = path.read_bytes()
            path.write_bytes(b'{}' if relative == 'life_inputs.json' else old + b' ')
            with self.assertRaises(ValueError):
                self.infer(True)
            path.write_bytes(old)

    def test_writer_context_gate_keeps_accepted_life_without_submitting_writer(self):
        estimate = runner.estimate_budget
        def gate(messages):
            if messages[0]['content'] == runner.system_prompt(runner.STYLE):
                return {'passes': False, 'provider_exact': False}
            return estimate(messages)
        with patch.object(runner, 'estimate_budget', side_effect=gate):
            with self.assertRaises(SystemExit):
                self.infer(True)
        self.assertEqual(self.calls, [('notes', runner.IDS[0], 'life')])
        folder = self.run / 'arms/notes/stages' / runner.IDS[0]
        self.assertTrue((folder / 'life_record.json').exists())
        self.assertFalse((folder / 'prose.dispatch.json').exists())
        failure = runner.read_json(self.run / 'arms/notes/failures.json')[0]
        self.assertEqual(failure['stage'], 'prose')
        self.assertFalse(failure['dispatched'])
        self.assertEqual(runner.read_json(self.run / 'summary.json')['unknown_dispatches'], 0)


if __name__ == '__main__':
    unittest.main()
