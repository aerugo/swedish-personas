"""Derived editing must preserve statistical/life truth and its review trail."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from grounded_population import FIELDS
from biography_polish import (expected_patch, validate_patch, apply_patch, revise,
    verify_revision, verify_revision_chain, record_review, load_reviewed_profiles, accepted_trace, STAGE)
from rich_model_policy import KIMI_K31
from rich_pipeline import digest


class Client:
    model = KIMI_K31
    url = 'https://inference-api.nvidia.com/v1'
    reasoning_effort = 'low'
    def __init__(self, answer): self.answer, self.calls = answer, 0
    def transport_config(self): return {'max_attempts': 1, 'timeout_seconds': 600}
    def chat(self, messages, temperature, max_tokens):
        self.calls += 1
        request = {'model': self.model, 'messages': messages, 'temperature': temperature,
                   'max_tokens': max_tokens, 'stream': False, 'reasoning_effort': 'low'}
        return {'model': self.model, 'endpoint': self.url, 'request': request,
                'text': json.dumps(self.answer, ensure_ascii=False), 'usage': {'total_tokens': 123},
                'response': {'choices': [{'finish_reason': 'stop', 'message': {'reasoning_content': 'private-reasoning-marker'}}]},
                'transport_config': self.transport_config(), 'http_attempts': 1, 'transport_errors': []}


def fixture():
    profile = {'id': 'a' * 32, 'recipe': 'rich-swedish-development-0.30',
               'base': {'name': 'Åsa Test', 'age': 41},
               'initial_components': [{'id': 'children', 'value': 2}],
               'selected_components': [{'id': 'children', 'value': 2}],
               'life_record': {'household': 'Two children, original fictional ledger.'},
               'texts': {key: 'Åsa rivar osten vid köksbordet medan barnen dukar fram maten tillsammans.' for key in FIELDS},
               'skills_and_expertise_list': ['Matlagning och bakning'], 'hobbies_and_interests_list': ['Läsning'],
               'other_fixed_metadata': {'retain': True}}
    findings = [{'id': 'verb', 'field': 'culinary_persona', 'target': 'texts.culinary_persona',
                 'quote': 'rivar osten', 'replacement': 'river osten', 'status': 'confirmed',
                 'reviewed_by': 'Codex editorial review', 'finding': 'Incorrect Swedish verb form.'}]
    return profile, findings


class PatchTests(unittest.TestCase):
    def test_only_exact_named_correction_changes(self):
        original, findings = fixture(); before = copy.deepcopy(original)
        patch = expected_patch(original, findings); result = apply_patch(original, patch, findings)
        self.assertIn('river osten', result['texts']['culinary_persona'])
        for field in set(FIELDS) - {'culinary_persona'}:
            self.assertEqual(result['texts'][field], original['texts'][field])
        for key in set(original) - {'texts'}: self.assertEqual(result[key], original[key])
        self.assertEqual(before, original)

    def test_broader_rewrites_statistical_edits_and_unreviewed_findings_fail(self):
        original, findings = fixture(); expected = expected_patch(original, findings)
        for patch in ({**expected, 'base': {'age': 42}}, {'texts': {'culinary_persona': 'A different complete paragraph with enough words to pass length checking.'}},
                      {'texts': {**expected['texts'], 'persona': original['texts']['persona']}}):
            self.assertTrue(validate_patch(patch, original, findings))
        for change in ({'status': 'suggested'}, {'field': 'age', 'target': 'base.age'}, {'quote': 'not in source'}):
            broken = [{**findings[0], **change}]
            with self.assertRaises(ValueError): expected_patch(original, broken)

    def test_lists_can_be_corrected_without_changing_other_items(self):
        original, _ = fixture()
        original['skills_and_expertise_list'].append('Extra item')
        findings = [{'id':'list','field':'skills_and_expertise_list','target':'skills_and_expertise_list',
                     'list_index':0,'quote':'Matlagning','replacement':'Vardagsmatlagning','status':'confirmed','reviewed_by':'reviewer'}]
        revised = apply_patch(original, expected_patch(original, findings), findings)
        self.assertEqual(revised['skills_and_expertise_list'], ['Vardagsmatlagning och bakning', 'Extra item'])
        self.assertEqual(revised['texts'], original['texts'])


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.directory = Path(self.temp.name)
        self.original, self.findings = fixture()
        self.client = Client(expected_patch(self.original, self.findings))
    def tearDown(self): self.temp.cleanup()
    def build(self): return revise(self.original, self.findings, self.directory, self.client)
    def accept(self):
        return record_review(self.original, self.directory,
            {'kind':'codex_editorial_review','name':'Test reviewer'}, ['verb'], 'Read all fields; correction is narrow and resolved.',
            all_final_texts_read=True, fixed_facts_checked=True)

    def test_durable_revision_requires_separate_review_and_preserves_original(self):
        before = copy.deepcopy(self.original); result = self.build()
        self.assertEqual(result['editorial_status'], 'pending_separate_review')
        self.assertEqual(self.original, before)
        with self.assertRaisesRegex(ValueError, 'separate complete editorial'):
            load_reviewed_profiles([self.original], self.directory)
        with self.assertRaisesRegex(ValueError, 'Explicit complete reading'):
            record_review(self.original, self.directory, {'kind':'human','name':'reader'}, ['verb'], 'test')
        self.accept()
        delivered, evidence = load_reviewed_profiles([self.original], self.directory)
        self.assertEqual(evidence[0]['text_source'], 'reviewed_revision')
        self.assertEqual(delivered[0]['life_record'], self.original['life_record'])
        trace = accepted_trace(self.original, self.directory)
        self.assertEqual(trace['stages'][0]['status'], 'validated')
        self.assertNotIn('private-reasoning-marker', json.dumps(trace))
        self.build(); self.assertEqual(self.client.calls, 1, 'Resume must reuse guarded completed response')

    def test_changed_original_fixed_fact_or_revision_artifact_is_rejected(self):
        self.build(); self.accept()
        original = copy.deepcopy(self.original); original['base']['age'] += 1
        with self.assertRaises(ValueError): verify_revision(original, self.directory)
        path = self.directory/self.original['id']/'profile.json'
        changed = json.loads(path.read_text()); changed['life_record']['household'] = 'Changed family'
        path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, 'fixed fields'):
            verify_revision(self.original, self.directory)

    def test_changed_findings_or_receipt_or_review_is_rejected(self):
        self.build(); self.accept()
        folder = self.directory/self.original['id']
        for relative, edit in [
            ('input.json', lambda value: value['findings'][0].update(replacement='changes source')),
            ('review.json', lambda value: value.update(resolved_findings=[])),
            (f'stages/{self.original["id"]}/{STAGE}.attempt1.json', lambda value: value['receipt'].update(text='{"texts":{}}'))]:
            with self.subTest(relative=relative):
                path = folder/relative; raw = path.read_bytes(); value = json.loads(raw); edit(value)
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError): verify_revision(self.original, self.directory)
                path.write_bytes(raw)

    def test_original_passthrough_is_explicit_and_foreign_revision_rejected(self):
        profiles, provenance = load_reviewed_profiles([self.original], self.directory)
        self.assertEqual(profiles, [self.original]); self.assertEqual(provenance[0]['text_source'], 'original_generation')
        self.assertEqual(provenance[0]['original_profile_sha256'], digest(self.original))
        (self.directory/('b'*32)).mkdir()
        with self.assertRaisesRegex(ValueError, 'Foreign'):
            load_reviewed_profiles([self.original], self.directory)

    def test_invalid_model_output_is_archived_without_publishing_profile_or_retry(self):
        self.client.answer = {'base': {'age': 42}}
        with self.assertRaisesRegex(ValueError, 'failed'):
            self.build()
        folder = self.directory/self.original['id']
        self.assertTrue((folder/'stages'/self.original['id']/(STAGE+'.attempt1.json')).exists())
        self.assertFalse((folder/'profile.json').exists())
        self.assertEqual(self.client.calls, 1)

    def test_followup_chain_preserves_prior_evidence_and_requires_each_review(self):
        self.build(); self.accept()
        folder = self.directory/self.original['id']
        original_artifacts = {path: path.read_bytes() for path in folder.rglob('*') if path.is_file()}
        first = verify_revision(self.original, self.directory)['profile']
        second_findings = [{**self.findings[0], 'id': 'second-verb',
                            'field': 'persona', 'target': 'texts.persona'}]
        parent = folder/'followups'
        revise(first, second_findings, parent, Client(expected_patch(first, second_findings)))
        with self.assertRaisesRegex(ValueError, 'separate complete editorial'):
            load_reviewed_profiles([self.original], self.directory)
        record_review(first, parent, {'kind':'codex_editorial_review','name':'Second reader'},
                      ['second-verb'], 'Read all final text fields and checked fixed facts again.',
                      all_final_texts_read=True, fixed_facts_checked=True)
        profiles, evidence = load_reviewed_profiles([self.original], self.directory)
        self.assertIn('river osten', profiles[0]['texts']['persona'])
        self.assertIn('river osten', profiles[0]['texts']['culinary_persona'])
        self.assertEqual(set(evidence[0]['review']['resolved_findings']), {'verb', 'second-verb'})
        self.assertEqual(len(evidence[0]['layers']), 2)
        self.assertNotIn('directory', evidence[0]['layers'][0])
        trace = accepted_trace(self.original, self.directory)
        self.assertEqual([stage['editorial_layer'] for stage in trace['stages']], [1, 2])
        self.assertNotIn('private-reasoning-marker', json.dumps(trace))
        for path, before in original_artifacts.items(): self.assertEqual(path.read_bytes(), before)
        # A later layer is bound to the exact preceding result, not a bypassed
        # statistical source or a modified intermediate profile.
        with self.assertRaises(ValueError): verify_revision(self.original, parent)
        path = folder/'profile.json'; raw = path.read_bytes(); changed = json.loads(raw)
        changed['base']['age'] += 1; path.write_text(json.dumps(changed))
        with self.assertRaises(ValueError): verify_revision_chain(self.original, self.directory)
        path.write_bytes(raw)
        receipt = parent/self.original['id']/'stages'/self.original['id']/(STAGE+'.attempt1.json')
        raw = receipt.read_bytes(); changed = json.loads(raw); changed['receipt']['text'] = '{}'
        receipt.write_text(json.dumps(changed))
        with self.assertRaises(ValueError): verify_revision_chain(self.original, self.directory)
        receipt.write_bytes(raw)
        (parent/('b'*32)).mkdir()
        with self.assertRaisesRegex(ValueError, 'Foreign follow-up'):
            verify_revision_chain(self.original, self.directory)


if __name__ == '__main__': unittest.main()
