"""Offline integrity/failure classification for the standalone execution audit."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import rich_pipeline as rp
from rich_writer_interface import FIELD_NAMES, normalize_prose
spec = importlib.util.spec_from_file_location('broad_execution_audit', ROOT / 'research/rich_personas/methods/audit_broad48_execution.py')
audit_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


class FakeClient:
    model = 'offline-test'
    url = 'http://localhost'
    def chat(self, messages, **options):
        request = {'model': self.model, 'messages': messages, **options, 'stream': False}
        result = {'texter': {name: 'Här finns en fullständig svensk testmening med minst åtta ord.' for name in FIELD_NAMES},
                  'kunskaper': ['Laga cyklar'], 'intressen': ['Läsa böcker']}
        text = json.dumps(result, ensure_ascii=False)
        response = {'choices': [{'message': {'content': text}, 'finish_reason': 'stop'}],
                    'usage': {'prompt_tokens': 40, 'completion_tokens': 60, 'total_tokens': 100}}
        return {'request': request, 'request_sha256': hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest(),
                'model': self.model, 'endpoint': self.url, 'text': text, 'response': response,
                'raw_response': json.dumps(response), 'usage': response['usage'], 'transport_errors': []}


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        self.row = {'id': 'fixture', 'base': {'name': 'Testperson'}, 'components': {'assignments': []}}
        self.code = rp.source_code_hashes()
        self.manifest = {'recipe': rp.RECIPE, 'model': 'offline-test', 'n': 1, 'fresh_inference': True,
                         'source_code_hashes': self.code, 'sample_sha256': rp.digest([self.row]),
                         'registry_sha256': rp.digest({}), 'request_policy': {'context_gate': {'fixture': True}}}
        for name, value in (('manifest.json', self.manifest), ('sampled.json', [self.row]), ('registry.json', {})):
            rp.write_json(self.run / name, value)
        for name in self.code:
            p = self.run / 'code_snapshot' / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((ROOT / name).read_bytes())
        self.addCleanup(patch.stopall)
        patch.object(audit_module, 'validate_request_inputs').start()
        patch.object(audit_module, 'validate_source_inputs').start()
        self.budget = {'dispatch_allowed': True, 'fixture': True, 'estimated_prompt_tokens': 40, 'context_limit': 32768}
        patch('rich_request_budget.audit_request_budget', return_value=self.budget).start()

    def generate(self):
        result = rp.StageRunner(self.run, FakeClient()).run('fixture', 'prose', 'Swedish guide', {'given': 'same'}, lambda value: [], max_tokens=8192)
        profile = {'id': 'fixture', 'base': self.row['base'], 'initial_components': [], **normalize_prose(result)}
        rp.write_json(self.run / 'profiles/fixture.json', profile)
        return profile

    def finish(self, profile):
        (self.run / 'profiles.jsonl').write_text(json.dumps(profile, ensure_ascii=False) + '\n')
        rp.write_json(self.run / 'failures.json', [])
        rp.write_json(self.run / 'summary.json', {'expected_n': 1, 'generated_n': 1, 'failures': []})

    def test_final_requires_finished_ledgers(self):
        with self.assertRaisesRegex(ValueError, 'finished invocation ledgers'):
            audit_module.audit(self.run)
        result = audit_module.audit(self.run, in_progress=True)
        self.assertTrue(result['integrity_checks_passed'])
        self.assertFalse(result['all_profiles_complete'])

    def test_exact_normalization_usage_and_tamper(self):
        profile = self.generate()
        self.finish(profile)
        result = audit_module.audit(self.run)
        self.assertTrue(result['integrity_checks_passed'], result['integrity_issues'])
        self.assertTrue(result['all_profiles_complete'])
        self.assertEqual(result['usage']['total_tokens'], 100)
        self.assertEqual(result['stage_attempt_counts'], {'prose': 1})
        self.assertTrue(result['all_observed_prompt_estimates_match'])
        profile['texts']['persona'] += ' Ändrad text.'
        rp.write_json(self.run / 'profiles/fixture.json', profile)
        self.finish(profile)
        changed = audit_module.audit(self.run)
        self.assertFalse(changed['integrity_checks_passed'])
        self.assertTrue(any('normalized receipt' in e for e in changed['integrity_issues']))

    def test_missing_receipt_is_pending_until_invocation_finished(self):
        profile = self.generate()
        (self.run / 'stages/fixture/prose.attempt1.json').unlink()
        (self.run / 'stages/fixture/prose.json').unlink()
        (self.run / 'profiles/fixture.json').unlink()
        live = audit_module.audit(self.run, in_progress=True)
        self.assertEqual(live['operational_event_counts'], {'dispatch_pending_or_uncertain': 1})
        (self.run / 'profiles.jsonl').write_text('')
        failures = [{'id': 'fixture', 'error': 'uncertain dispatch'}]
        rp.write_json(self.run / 'failures.json', failures)
        rp.write_json(self.run / 'summary.json', {'expected_n': 1, 'generated_n': 0, 'failures': failures})
        final = audit_module.audit(self.run)
        self.assertEqual(final['operational_event_counts'], {'terminal_unknown_dispatch': 1})
        self.assertEqual(final['usage']['received_responses'], 0)
        self.assertTrue(final['integrity_checks_passed'])
        self.assertFalse(final['all_profiles_complete'])

    def test_context_block_is_not_uncertain_dispatch(self):
        self.budget['dispatch_allowed'] = False
        with self.assertRaisesRegex(ValueError, 'context budget'):
            rp.StageRunner(self.run, FakeClient()).run('fixture', 'prose', 'guide', {}, lambda value: [])
        result = audit_module.audit(self.run, in_progress=True)
        self.assertEqual(result['operational_event_counts'], {'context_blocked_without_dispatch': 1})
        self.assertFalse(result['operational_events'][0]['usage_unknown'])
        self.assertEqual(result['usage']['received_responses'], 0)

    def test_receipt_tampering_is_an_integrity_failure(self):
        profile = self.generate()
        self.finish(profile)
        path = self.run / 'stages/fixture/prose.attempt1.json'
        envelope = json.loads(path.read_text())
        envelope['receipt']['usage']['total_tokens'] = 101
        rp.write_json(path, envelope)
        result = audit_module.audit(self.run)
        self.assertFalse(result['integrity_checks_passed'])
        self.assertTrue(any('guard or receipt hash mismatch' in issue for issue in result['integrity_issues']))

    def test_optional_journal_and_duplicate_failure_rows_are_preserved(self):
        profile = self.generate()
        self.finish(profile)
        p = self.run / 'profiles/fixture.json'
        journal = {'invocation': 1, 'exit_code': 124,
                   'completed_profile_hashes': {'fixture': hashlib.sha256(p.read_bytes()).hexdigest()},
                   'unresolved_dispatches': []}
        rp.write_json(self.run / 'execution_invocation_1.json', journal)
        event = {'id': 'fixture', 'error': 'Repeated resume observation; not a new response'}
        (self.run / 'failure_events.jsonl').write_text(json.dumps(event) + '\n' + json.dumps(event) + '\n')
        result = audit_module.audit(self.run)
        self.assertTrue(result['integrity_checks_passed'], result['integrity_issues'])
        self.assertEqual(result['usage']['received_responses'], 1)
        self.assertEqual(result['usage']['total_tokens'], 100)
        self.assertEqual(result['failure_event_accounting']['events_preserved'], 2)
        self.assertEqual([r['line'] for r in result['append_only_failure_events']], [1, 2])
        self.assertEqual(result['invocation_journals'][0]['journal'], journal)
        self.assertIn('execution_invocation_1.json', result['source_sha256'])
        journal['completed_profile_hashes']['fixture'] = 'changed'
        rp.write_json(self.run / 'execution_invocation_1.json', journal)
        altered = audit_module.audit(self.run)
        self.assertFalse(altered['integrity_checks_passed'])
        self.assertTrue(any('Previously completed profile changed' in e for e in altered['integrity_issues']))

    def test_journal_does_not_turn_unknown_cost_into_zero_or_a_response(self):
        self.generate()
        folder = self.run / 'stages/fixture'
        (folder / 'prose.attempt1.json').unlink()
        (folder / 'prose.json').unlink()
        (self.run / 'profiles/fixture.json').unlink()
        dispatch = folder / 'prose.dispatch1.json'
        journal = {'invocation': 1, 'exit_code': 124, 'completed_profile_hashes': {},
                   'unresolved_dispatches': [{'person_id': 'fixture', 'stage': 'prose', 'attempt': 1,
                     'path': 'stages/fixture/prose.dispatch1.json', 'sha256': hashlib.sha256(dispatch.read_bytes()).hexdigest()}]}
        rp.write_json(self.run / 'execution_invocation_1.json', journal)
        result = audit_module.audit(self.run, in_progress=True)
        self.assertTrue(result['integrity_checks_passed'])
        self.assertEqual(result['usage']['received_responses'], 0)
        self.assertEqual(result['usage']['dispatches_without_saved_receipts'], 1)
        self.assertTrue(result['invocation_journals'][0]['unresolved_dispatch_observations'][0]['usage_still_unknown'])




def load_tests(loader, tests, pattern):
    # This protocol deliberately binds a historical implementation and receipts.
    from experiments.archive.frozen_runtime import historical_suite
    return historical_suite(__name__, tests, __file__, 'gemma_v1_broad48_checkpoint')


if __name__ == '__main__':
    unittest.main()
