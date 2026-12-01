"""Offline integration checks for the frozen writer-only research wrapper.

Uses the archived eight-person development fixture when available. The fake
client returns historical valid JSON; it neither infers nor tests prose quality.
"""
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
import adjacent_statistics_run as runner
from rich_writer_interface import FIELD_MAP


@unittest.skipUnless((runner.BASELINE / 'profiles.jsonl').exists(), 'Archived research fixture unavailable')
class AdjacentRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='adjacent-writer-offline-')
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
        self.calls = []
        self.instances = []
        self.invalid = False
        owner = self
        cases = {runner.digest(c['payload']): c for c in self.cases}

        class FakeClient:
            def __init__(self, model, **kwargs):
                self.model, self.url, self.reasoning_effort = model, 'offline://fake-client', None
                owner.instances.append(self)

            def chat(self, messages, *, temperature, max_tokens):
                case = cases[runner.digest(json.loads(messages[1]['content']))]
                owner.calls.append(case['id'])
                profile = case['source_profile']
                raw = {'texter': {label: profile['texts'][field] for label, field in FIELD_MAP.items()},
                       'kunskaper': profile['skills_and_expertise_list'],
                       'intressen': profile['hobbies_and_interests_list']}
                text = '{}' if owner.invalid else json.dumps(raw, ensure_ascii=False)
                request = {'model': self.model, 'messages': copy.deepcopy(messages),
                           'temperature': temperature, 'max_tokens': max_tokens, 'stream': False}
                usage = {'prompt_tokens': 23000, 'completion_tokens': 1200, 'total_tokens': 24200}
                response = {'id': 'offline-fixture-not-inference', 'choices': [
                    {'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}], 'usage': usage}
                return {'model': self.model, 'endpoint': self.url, 'request': request, 'text': text,
                        'response': response, 'raw_response': json.dumps(response), 'usage': usage,
                        'request_sha256': hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest(),
                        'transport_errors': [], 'offline_fake': True}

        self.fake = FakeClient

    def infer(self, preflight=False):
        with patch.object(runner, 'GroundedClient', self.fake), redirect_stdout(io.StringIO()):
            runner.infer(self.run, None, workers=2, preflight_only=preflight)

    def test_actual_writer_preflight_remaining_resume_and_report(self):
        with self.assertRaisesRegex(ValueError, 'preflight-only'):
            self.infer()
        self.assertEqual(self.calls, [])
        self.infer(preflight=True)
        self.assertEqual(self.calls, [runner.PREFLIGHT_ID])
        self.assertTrue(runner.context_budget(self.run)['preflight_passed'])
        self.infer()
        self.assertCountEqual(self.calls, [c['id'] for c in self.cases])
        self.assertEqual(len(self.calls), 8)
        self.infer()
        self.assertEqual(len(self.calls), 8)
        self.assertEqual(len(self.instances), 2)
        profiles = [json.loads(line) for line in (self.run / 'profiles.jsonl').read_text().splitlines()]
        self.assertEqual([p['id'] for p in profiles], [c['id'] for c in self.cases])
        for case, profile in zip(self.cases, profiles):
            self.assertEqual(profile['export_scope'], runner.read_json(self.run / 'manifest.json')['export_scope'])
            self.assertEqual(profile['texts'], case['source_profile']['texts'])
            self.assertEqual(profile['life_record'], case['life_record'])
            stage, receipt = runner.accepted_stage(self.run, case['id'], 'prose')
            self.assertEqual(receipt['request']['max_tokens'], 8192)
            self.assertEqual(receipt['request']['temperature'], 0.7)
            self.assertEqual(receipt['request']['messages'][1]['content'], json.dumps(case['payload'], ensure_ascii=False))
            self.assertEqual(stage['validation_attempts'], [{'attempt': 1, 'errors': []}])
        from broad_styleguide_report import load
        from adjacent_statistics_report import render
        data = load(self.run)
        self.assertEqual(len(data['profiles']), 8)
        self.assertNotIn('input_audit.json: saknar kontrollsumma', str(data))
        self.assertTrue(render(self.run).exists())

    def test_invalid_response_is_terminal_and_never_retried(self):
        self.invalid = True
        with self.assertRaises(SystemExit):
            self.infer(preflight=True)
        self.assertEqual(self.calls, [runner.PREFLIGHT_ID])
        self.assertFalse((self.run / 'stages' / runner.PREFLIGHT_ID / 'prose.json').exists())
        self.assertFalse((self.run / 'stages' / runner.PREFLIGHT_ID / 'prose.attempt2.json').exists())
        self.invalid = False
        with self.assertRaises(SystemExit):
            self.infer(preflight=True)
        self.assertEqual(self.calls, [runner.PREFLIGHT_ID])
        self.assertEqual(len(runner.read_json(self.run / 'failures.json')), 1)

    def test_orphaned_received_attempt_never_triggers_another_response(self):
        self.infer(preflight=True)
        (self.run / 'profiles' / (runner.PREFLIGHT_ID + '.json')).unlink()
        (self.run / 'stages' / runner.PREFLIGHT_ID / 'prose.json').unlink()
        # Simulate a crash after the response receipt but before processing.
        (self.run / 'failures.json').unlink()
        with self.assertRaises(SystemExit):
            self.infer(preflight=True)
        self.assertEqual(self.calls, [runner.PREFLIGHT_ID])
        failure = runner.read_json(self.run / 'failures.json')[0]
        self.assertIn('terminal', failure['error'])
        self.assertEqual(len(failure['received_attempts']), 1)
        self.assertEqual((self.run / 'profiles.jsonl').read_text(), '')

    def test_frozen_sample_registry_code_and_source_tampering_fail_closed(self):
        targets = [('sampled.json', 'Frozen sample'), ('registry.json', 'Frozen registry'),
                   ('source_snapshot/profiles.jsonl', 'Source snapshot'),
                   ('code_snapshot/src/rich_statistical_brief.py', 'Code snapshot')]
        for relative, error in targets:
            path = self.run / relative
            raw = path.read_bytes()
            path.write_bytes(b'[]' if relative.endswith('.json') else raw + b'\nchanged\n')
            with self.assertRaisesRegex(ValueError, error):
                runner.frozen_inputs(self.run)
            path.write_bytes(raw)
        self.assertEqual(self.calls, [])




def load_tests(loader, tests, pattern):
    # This protocol deliberately binds a historical implementation and receipts.
    from experiments.archive.frozen_runtime import historical_suite
    return historical_suite(__name__, tests, __file__, 'gemma_adjacent_statistics_v1_same8')


if __name__ == '__main__':
    unittest.main()
