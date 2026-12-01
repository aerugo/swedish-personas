"""Research wrapper tests: fake responses, actual StageRunner, no inference."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'research/rich_personas/methods'))
import portrait_composition_run as runner


class PromptTests(unittest.TestCase):
    def test_factorial_changes_are_exact_and_independent(self):
        prompts = runner.prompts()
        self.assertEqual(prompts['control'], runner.system_prompt(runner.STYLE))
        self.assertEqual(prompts['reuse_permission'], prompts['control'].replace(runner.OLD, runner.NEW))
        self.assertEqual(prompts['combined'], prompts['overview_last'].replace(runner.OLD, runner.NEW))
        control_prefix, original_template = prompts['control'].rsplit('\n', 1)
        last_prefix, last_template = prompts['overview_last'].rsplit('\n', 1)
        self.assertEqual(last_prefix, control_prefix + '\n' + runner.ORDER_INSTRUCTION)
        self.assertEqual(json.loads(original_template), json.loads(last_template))
        self.assertEqual(list(json.loads(last_template)['texter']), list(runner.FIELD_MAP)[1:] + ['Porträtt'])


@unittest.skipUnless((runner.BASELINE / 'profiles.jsonl').exists() and runner.PLAN.exists(), 'Archived research fixture/plan unavailable')
class CompositionRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='portrait-composition-offline-')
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
        self.invalid = False
        owner = self
        by_payload = {c['source_user_content']: c for c in self.cases}
        by_prompt = {prompt: arm for arm, prompt in runner.prompts().items()}

        class FakeClient:
            def __init__(self, model, **kwargs):
                self.model, self.url, self.reasoning_effort = model, 'offline://fake', None
                owner.instances.append(self)

            def chat(self, messages, *, temperature, max_tokens):
                arm, case = by_prompt[messages[0]['content']], by_payload[messages[1]['content']]
                owner.calls.append((arm, case['id']))
                p = case['source_profile']
                # Intentionally retain the old order in every arm. Nonadherence
                # must remain visible without becoming a reason to infer again.
                raw = {'texter': {label: p['texts'][field] for label, field in runner.FIELD_MAP.items()},
                       'kunskaper': p['skills_and_expertise_list'], 'intressen': p['hobbies_and_interests_list']}
                text = '{}' if owner.invalid else json.dumps(raw, ensure_ascii=False)
                request = {'model': self.model, 'messages': copy.deepcopy(messages),
                           'temperature': temperature, 'max_tokens': max_tokens, 'stream': False}
                usage = {'prompt_tokens': 23000, 'completion_tokens': 1200, 'total_tokens': 24200}
                response = {'id': 'offline-fake-not-inference', 'choices': [{'finish_reason': 'stop',
                            'message': {'role': 'assistant', 'content': text}}], 'usage': usage}
                return {'model': self.model, 'endpoint': self.url, 'request': request, 'text': text,
                        'response': response, 'raw_response': json.dumps(response), 'usage': usage,
                        'transport_errors': [], 'offline_fake': True,
                        'request_sha256': hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}
        self.fake = FakeClient

    def infer(self, preflight=False):
        with patch.object(runner, 'GroundedClient', self.fake), redirect_stdout(io.StringIO()):
            runner.infer(self.run, None, workers=3, preflight_only=preflight)

    def test_preflight_twelve_responses_nonadherence_resume_and_report_loader(self):
        with self.assertRaisesRegex(ValueError, 'preflight-only'):
            self.infer()
        self.assertEqual(self.calls, [])
        self.infer(True)
        self.assertEqual(self.calls, [('control', runner.IDS[0])])
        self.infer()
        self.assertCountEqual(self.calls, [(arm, ident) for arm in runner.ARMS for ident in runner.IDS])
        self.assertEqual(len(self.calls), 12)
        self.infer()
        self.assertEqual(len(self.calls), 12)
        self.assertEqual(len(self.instances), 2)
        from broad_styleguide_report import load
        for arm in runner.ARMS:
            run = self.run / 'arms' / arm
            data = load(run)
            self.assertEqual(len(data['profiles']), 3)
            for case in self.cases:
                p = runner.read_json(run / 'profiles' / (case['id'] + '.json'))
                self.assertEqual(p['life_record'], case['life_record'])
                self.assertEqual(p['texts'], case['source_profile']['texts'])
                self.assertEqual(p['export_scope'], runner.read_json(run / 'manifest.json')['export_scope'])
                self.assertEqual(p['composition_diagnostic']['order_adhered'], arm not in ('overview_last', 'combined'))
                self.assertFalse((run / 'stages' / case['id'] / 'prose.attempt2.json').exists())
        summary = runner.read_json(self.run / 'summary.json')
        self.assertEqual(summary['completed_cells'], 12)
        self.assertEqual(summary['new_writer_usage']['responses'], 12)

    def test_invalid_response_is_terminal_without_format_retry(self):
        self.invalid = True
        with self.assertRaises(SystemExit):
            self.infer(True)
        self.invalid = False
        with self.assertRaises(SystemExit):
            self.infer(True)
        self.assertEqual(self.calls, [('control', runner.IDS[0])])
        self.assertEqual(len(runner.read_json(self.run / 'arms/control/failures.json')), 1)
        self.assertFalse((self.run / 'arms/control/stages' / runner.IDS[0] / 'prose.attempt2.json').exists())

    def test_orphan_receipt_and_uncertain_dispatch_are_terminal(self):
        self.infer(True)
        folder = self.run / 'arms/control/stages' / runner.IDS[0]
        (folder / 'prose.json').unlink()
        (self.run / 'arms/control/profiles' / (runner.IDS[0] + '.json')).unlink()
        for keep_receipt in (True, False):
            (self.run / 'arms/control/failures.json').unlink()
            if not keep_receipt:
                (folder / 'prose.attempt1.json').unlink()
            with self.assertRaises(SystemExit):
                self.infer(True)
            self.assertEqual(self.calls, [('control', runner.IDS[0])])
            failed = runner.read_json(self.run / 'arms/control/failures.json')[0]
            self.assertEqual(failed['received_response'], keep_receipt)

    def test_accepted_stage_without_profile_recovers_without_new_client(self):
        self.infer(True)
        (self.run / 'arms/control/profiles' / (runner.IDS[0] + '.json')).unlink()
        self.infer(True)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(self.instances), 1)

    def test_tampered_frozen_input_or_completed_text_is_rejected(self):
        for relative, pattern in [('sampled.json', 'sample'), ('arms/combined/prompts.json', 'prompt'),
            ('code_snapshot/src/rich_styleguide.py', 'snapshot'), ('source_snapshot/profiles.jsonl', 'historical')]:
            path = self.run / relative
            original = path.read_bytes()
            path.write_bytes(b'{}' if relative.endswith('.json') else original + b'\nchanged\n')
            with self.assertRaisesRegex(ValueError, pattern):
                runner.frozen_inputs(self.run)
            path.write_bytes(original)
        self.infer(True)
        path = self.run / 'arms/control/profiles' / (runner.IDS[0] + '.json')
        profile = runner.read_json(path)
        profile['texts']['persona'] += ' Changed text.'
        path.write_text(json.dumps(profile))
        with self.assertRaises(ValueError):
            self.infer(True)
        self.assertEqual(len(self.calls), 1)




def load_tests(loader, tests, pattern):
    # This protocol deliberately binds a historical implementation and receipts.
    from experiments.archive.frozen_runtime import historical_suite
    return historical_suite(__name__, tests, __file__, 'gemma_portrait_composition_v1_probe3')


if __name__ == '__main__':
    unittest.main()
