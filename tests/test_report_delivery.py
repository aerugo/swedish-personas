"""Delivery must bind exact people/values and expose only public trace fields."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from grounded_population import FIELDS
from population_store import project_row, decode
from population_supplement import project_dossier
from report_delivery import (validate_join, trace_for, read_trace, verify_population_acceptance,
    statistical_assignment_warnings, STATISTICAL_ASSIGNMENT_AUDIT, attach, file_hash)
from rich_model_policy import KIMI_K31
from rich_pipeline import StageRunner, digest
from recover_rate_limit import recover


def fixture():
    row = {'index': 17, 'id': 'a' * 32,
           'base': {'name': 'Åsa Test', 'first_name': 'Åsa', 'last_name': 'Test', 'age': 41, 'sex': 'Kvinna',
                    'grounded_dossier': {'assignments': [
                        {'attribute': 'education', 'value': 'US', 'source_ids': ['scb_education_2025']},
                        {'attribute': 'employee_register_member', 'value': False,
                         'source_ids': ['scb_occupation_2024', 'scb_education_denominator_2024']},
                        {'attribute': 'health_self_report', 'value': False,
                         'indicator': 'Diabetes', 'source_ids': ['fhm_test']}] }},
           'components': {'assignments': [{'id': 'score', 'value': {'level': 42}, 'origin': 'model_prior_assignment'}],
                          'unavailable': [{'id': 'child', 'reason': 'outside measured age eligibility'}]}}
    catalog = {}; projection = project_row(row, catalog)
    projection.update(project_dossier(row, catalog))
    person = {'uuid': row['id'], 'properties': {key: decode(value, catalog[key]) for key, value in projection.items() if key in catalog},
              'availability': {key[13:]: value for key, value in projection.items() if key.startswith('availability.')},
              'origins': {key[7:]: value for key, value in projection.items() if key.startswith('origin.')}}
    store = SimpleNamespace(manifest={'population_size': 100, 'seed': 3, 'biography_sample': {'indices': [17], 'count': 1, 'seed': 4}},
                            catalog=catalog, person=lambda index: person)
    manifest = {'model': KIMI_K31, 'editor': 'off', 'seed': 3,
                'population_selection': {'indices': [17], 'population_size': 100, 'sample_seed': 4}}
    profile = {'id': row['id'], 'base': copy.deepcopy(row['base']),
               'initial_components': copy.deepcopy(row['components']['assignments']),
               'selected_components': copy.deepcopy(row['components']['assignments']), 'editor_invoked': False,
               'texts': {key: 'Det här är åtta ord som bildar en tillräckligt lång mening.' for key in FIELDS},
               'skills_and_expertise_list': ['Test'], 'hobbies_and_interests_list': ['Test']}
    return store, manifest, row, profile, person


class JoinTests(unittest.TestCase):
    def test_delivery_requires_all_population_gates_and_exact_replay_cohort(self):
        population = {'contract_sha256': 'original-draw', 'population_size': 10000000,
                      'biography_sample': {'indices': [7, 42]}}
        acceptance = {'status': 'passed', 'population_contract_sha256': 'original-draw',
                      'population_size': 10000000, 'checks': {key: {'status': 'passed'} for key in
                          ('integrity', 'supplement_join', 'properties_and_denominators', 'declared_margins', 'full_replay')}}
        acceptance['checks']['full_replay']['indices'] = [7, 42]
        verify_population_acceptance(population, acceptance)
        for change in ('failed', 'other_draw', 'missing_supplement', 'partial_replay'):
            with self.subTest(change=change):
                changed = copy.deepcopy(acceptance)
                if change == 'failed': changed['checks']['declared_margins']['status'] = 'failed'
                elif change == 'other_draw': changed['population_contract_sha256'] = 'another-draw'
                elif change == 'missing_supplement': del changed['checks']['supplement_join']
                else: changed['checks']['full_replay']['indices'] = [7]
                with self.assertRaises(ValueError):
                    verify_population_acceptance(population, changed)

    def test_exact_join_and_complete_narratives(self):
        store, manifest, row, profile, _ = fixture()
        original = copy.deepcopy(profile)
        result = validate_join(store, manifest, [row], [profile])
        self.assertEqual(result[0]['index'], 17)
        self.assertEqual(result[0]['uuid'], row['id'])
        self.assertEqual(profile, original)

    def test_changed_statistical_value_missingness_or_origin_is_rejected(self):
        cases = [('properties', 'component.score.level', 43),
                 ('properties', 'component.grounded_health_self_report.outcome', True),
                 ('properties', 'component.grounded_employee_register_member', None),
                 ('properties', 'component.grounded_education_code', None),
                 ('availability', 'child', 'no'), ('origins', 'score', 'empirical_assignment')]
        for field, key, value in cases:
            with self.subTest(field=field):
                store, manifest, row, profile, person = fixture()
                person[field][key] = value
                with self.assertRaisesRegex(ValueError, 'population'):
                    validate_join(store, manifest, [row], [profile])

    def test_demographics_components_selection_and_model_cannot_change(self):
        for change in ('base', 'components', 'model', 'editor', 'seed', 'indices', 'foreign_id'):
            with self.subTest(change=change):
                store, manifest, row, profile, _ = fixture()
                if change == 'base': profile['base']['age'] = 42
                elif change == 'components': profile['selected_components'][0]['value']['level'] = 43
                elif change == 'model': manifest['model'] = 'another-model'
                elif change == 'editor': profile['editor_invoked'] = True
                elif change == 'seed': manifest['seed'] += 1
                elif change == 'indices': manifest['population_selection']['indices'] = [18]
                else: profile['id'] = 'b' * 32
                with self.assertRaises(ValueError):
                    validate_join(store, manifest, [row], [profile])

    def test_complete_cohort_and_text_shape_are_required(self):
        for change in ('cohort', 'missing_text', 'empty_list', 'duplicate_id'):
            with self.subTest(change=change):
                store, manifest, row, profile, _ = fixture()
                profiles = [profile]
                if change == 'cohort': profiles = []
                elif change == 'missing_text': profile['texts'].pop(next(iter(FIELDS)))
                elif change == 'empty_list': profile['skills_and_expertise_list'] = []
                else: profiles += [copy.deepcopy(profile)]
                with self.assertRaises(ValueError):
                    validate_join(store, manifest, [row], profiles)

    def test_missing_projected_property_descriptor_is_rejected(self):
        store, manifest, row, profile, person = fixture()
        del store.catalog['component.score.level']
        del person['properties']['component.score.level']
        with self.assertRaisesRegex(ValueError, 'catalog|projection|property'):
            validate_join(store, manifest, [row], [profile])


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.run = Path(self.temp.name)
        self.identifier = 'c' * 32; self.folder = self.run / 'stages' / self.identifier
        self.folder.mkdir(parents=True)

    def tearDown(self): self.temp.cleanup()

    def test_provider_reasoning_and_raw_response_are_omitted_but_exact_prompt_is_kept(self):
        messages = [{'role': 'user', 'content': '<script>not executable</script> Exact Swedish åäö.'}]
        envelope = {'input_sha256': 'signature', 'receipt': {'model': KIMI_K31,
            'text': '{"finished":"public answer"}', 'request': {'model': KIMI_K31, 'messages': messages,
            'max_tokens': 100, 'private_transport_secret': 'secret-test-token'},
            'response': {'model': KIMI_K31, 'choices': [{'finish_reason': 'stop', 'message': {'content': 'public answer',
                'reasoning_content': 'private-reasoning-marker'}}]}, 'raw_response': 'private-raw-marker',
            'authorization': 'secret-test-token', 'usage': {'total_tokens': 123}}}
        (self.folder / 'prose.attempt1.json').write_text(json.dumps(envelope))
        (self.folder / 'prose.json').write_text(json.dumps({'result': {'finished': 'public answer'},
            'validation_attempts': [{'attempt': 1, 'errors': []}]}))
        trace = trace_for(self.run, self.identifier); encoded = json.dumps(trace)
        self.assertEqual(trace['stages'][0]['receipt']['request']['messages'], messages)
        self.assertEqual(trace['stages'][0]['status'], 'validated')
        self.assertEqual(trace['stages'][0]['receipt']['finish_reason'], 'stop')
        self.assertEqual(trace['stages'][0]['receipt']['response_model'], KIMI_K31)
        for hidden in ('private-reasoning-marker', 'private-raw-marker', 'secret-test-token'):
            self.assertNotIn(hidden, encoded)

    def test_trace_path_cannot_escape_delivery(self):
        for identifier in ('../secret', 'a' * 31, 'A' * 32):
            with self.assertRaises(ValueError): read_trace(self.run, identifier)
            with self.assertRaises(ValueError): trace_for(self.run, identifier)

    def test_failure_and_receipt_without_authenticated_recovery_are_rejected(self):
        (self.folder / 'life.attempt1.json').write_text(json.dumps({'receipt': {}}))
        (self.folder / 'life.failure1.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'recovery'):
            trace_for(self.run, self.identifier)


class RecoveryEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.run = Path(self.temp.name)
        self.identifier = 'd' * 32; self.folder = self.run/'stages'/self.identifier
        self.folder.mkdir(parents=True)
        original = {'request': {'messages': [], 'model': KIMI_K31}, 'request_sha256': 'request-hash'}
        failure = {'received_response': False, 'receipt_persisted': False,
                   'error': 'Inference failed: [{"status":429}]'}
        self.save('life.dispatch1.json', original); self.save('life.failure1.json', failure)
        receipt = {'model': KIMI_K31, 'request': original['request'], 'text': '{"ok":true}'}
        envelope = {'receipt': receipt}
        for number in (1, 2):
            stem = f'life.recovery-for-attempt1-{number:03d}'
            marker = {'version':'explicit-429-recovery-1','recovery_number':number,
                      'original_dispatch_sha256':digest(original),'original_failure_sha256':digest(failure),
                      'request':original['request'],'request_sha256':original['request_sha256']}
            outcome = {'dispatch_sha256':digest(marker), **({'status':'rejected_429','error':failure['error']}
                      if number == 1 else {'status':'received','receipt':receipt})}
            self.save(stem+'.dispatch.json', marker); self.save(stem+'.outcome.json', outcome)
        envelope['recovery'] = {'version':marker['version'],'rejected_invocations_before_success':2,
            'original_failure_file':'life.failure1.json','original_failure_sha256':digest(failure),
            'dispatch_file':stem+'.dispatch.json','dispatch_sha256':digest(marker),
            'outcome_file':stem+'.outcome.json','outcome_sha256':digest(outcome)}
        self.save('life.attempt1.json', envelope)
        self.save('life.json', {'result':{'ok':True},'validation_attempts':[{'attempt':1,'errors':[]}]})

    def save(self, filename, value): (self.folder/filename).write_text(json.dumps(value))
    def tearDown(self): self.temp.cleanup()

    def test_complete_recovery_chain_is_exposed_and_authenticated(self):
        trace = trace_for(self.run, self.identifier)
        self.assertEqual(trace['stages'][0]['recovery']['rejected_invocations_before_success'], 2)
        self.assertEqual(trace['stages'][0]['status'], 'validated')

    def test_prior_outcome_marker_and_original_failure_tampering_is_rejected(self):
        for filename, change in [
            ('life.recovery-for-attempt1-001.outcome.json', {'dispatch_sha256':'changed'}),
            ('life.recovery-for-attempt1-001.dispatch.json', {'request_sha256':'changed'}),
            ('life.recovery-for-attempt1-001.outcome.json', {'status':'uncertain'}),
            ('life.failure1.json', {'received_response':True}),
            ('life.recovery-for-attempt1-002.outcome.json', {'receipt':{'text':'changed'}})]:
            with self.subTest(filename=filename, change=change):
                path = self.folder/filename; raw = path.read_bytes(); value = json.loads(raw)
                value.update(change); self.save(filename, value)
                with self.assertRaises(ValueError): trace_for(self.run, self.identifier)
                path.write_bytes(raw)


class AssignmentWarningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        _, self.manifest, row, self.profile, _ = fixture()
        row['components']['assignments'] = [
            {'id': 'som_cinema', 'value': 'yearly_less_than_quarterly',
             'reference_period': 'past 12 months', 'reference_year': 2025},
            {'id': 'som_film', 'value': 'none_in_year',
             'reference_period': 'past 12 months', 'reference_year': 2025}]
        second = copy.deepcopy(row)
        second.update(id='b' * 32, index=18)
        second['components']['assignments'] = []  # Unavailable does not mean no.
        self.sampled = [row, second]
        self.sample_path = self.root / 'sampled.json'
        self.sample_path.write_text(json.dumps(self.sampled))
        self.audit_path = self.root / STATISTICAL_ASSIGNMENT_AUDIT
        self.audit_path.parent.mkdir(parents=True)
        keys = ['som_cinema', 'som_film']
        values = {item['id']: item['value'] for item in row['components']['assignments']}
        flag = {'persona_id': row['id'], 'population_index': row['index'],
                'name': row['base']['name'], 'age': row['base']['age'],
                'sample_record_sha256': digest(row), 'values': values,
                'reference_periods': dict.fromkeys(keys, 'past 12 months'),
                'source_reference_years': dict.fromkeys(keys, 2025)}
        warning = {'id': 'activity-overlap:cinema_vs_film:' + row['id'],
            'persona_id': row['id'], 'name': row['base']['name'],
            'category': 'statistical_assignment_overlap', 'comparison_id': 'cinema_vs_film',
            'classification': 'source_wording_overlap_tension', 'component_ids': keys,
            'values': values, 'message': 'Preserved sampled activity overlap; no narrative edit required.',
            'audit_path': STATISTICAL_ASSIGNMENT_AUDIT.as_posix(),
            'requires_narrative_edit': False, 'fixed_values_changed': False,
            'sample_record_sha256': digest(row)}
        self.audit = {'schema_version': 'fixed100-activity-overlap-audit-1',
            'status': 'completed_bounded_statistical_assignment_audit', 'fixed_inputs_unchanged': True,
            'scope': 'Only the fixed sampled records; no population prevalence estimate.',
            'input': {'sample_file_sha256': file_hash(self.sample_path),
                      'sample_canonical_sha256': digest(self.sampled), 'record_count': 2},
            'summary': {'sample_count': 2, 'flagged_comparisons': 1, 'unique_flagged_people': 1},
            'comparisons': [{'id': 'cinema_vs_film', 'components': keys,
                            'classification': warning['classification'], 'matched_flags_count': 1,
                            'assigned_pair_count': 1, 'unavailable_pair_count': 1, 'flags': [flag]}],
            'per_person_warnings': [warning]}

    def tearDown(self): self.temp.cleanup()

    def project(self):
        self.audit_path.write_text(json.dumps(self.audit))
        return statistical_assignment_warnings(self.sampled, self.sample_path, self.audit_path)

    def test_exact_warning_projection_is_bounded_and_does_not_change_sample(self):
        original = copy.deepcopy(self.sampled)
        self.audit['per_person_warnings'][0]['private_annotation'] = 'not a public field'
        projected, evidence = self.project()
        warning = projected[self.sampled[0]['id']][0]
        self.assertNotIn('private_annotation', warning)
        self.assertEqual(warning['values'], self.audit['per_person_warnings'][0]['values'])
        self.assertEqual(projected[self.sampled[1]['id']], [])
        self.assertEqual(self.sampled, original)
        self.assertEqual(evidence['audit_file_sha256'], file_hash(self.audit_path))
        self.assertEqual((evidence['sample_count'], evidence['warning_count'], evidence['affected_people']), (2, 1, 1))
        self.assertFalse(evidence['population_prevalence_estimate'])
        self.assertFalse(evidence['narrative_findings_changed'])

    def test_stale_bytes_canonical_hash_and_cohort_counts_are_rejected(self):
        original = copy.deepcopy(self.audit)
        raw = self.sample_path.read_bytes()
        for change in ('file_hash', 'canonical_hash', 'record_count', 'summary_count', 'same_json_new_bytes'):
            with self.subTest(change=change):
                self.audit = copy.deepcopy(original)
                self.sample_path.write_bytes(raw)
                if change == 'file_hash': self.audit['input']['sample_file_sha256'] = '0' * 64
                elif change == 'canonical_hash': self.audit['input']['sample_canonical_sha256'] = '0' * 64
                elif change == 'record_count': self.audit['input']['record_count'] = 1
                elif change == 'summary_count': self.audit['summary']['sample_count'] = 1
                else: self.sample_path.write_bytes(raw + b'\n')
                with self.assertRaisesRegex(ValueError, 'exact sampled records'): self.project()

    def test_tampered_foreign_duplicate_or_omitted_warnings_are_rejected(self):
        original = copy.deepcopy(self.audit)
        for change in ('row_hash', 'assigned_value', 'foreign_id', 'duplicate_warning',
                       'duplicate_flag', 'missing_warning', 'source_window', 'name', 'component_id',
                       'narrative_edit', 'foreign_flag', 'changed_warning_id'):
            with self.subTest(change=change):
                self.audit = copy.deepcopy(original)
                warning = self.audit['per_person_warnings'][0]
                flag = self.audit['comparisons'][0]['flags'][0]
                if change == 'row_hash': warning['sample_record_sha256'] = '0' * 64
                elif change == 'assigned_value': warning['values'] = {**warning['values'], 'som_film': 'at_least_weekly'}
                elif change == 'foreign_id': warning['persona_id'] = 'f' * 32
                elif change == 'duplicate_warning': self.audit['per_person_warnings'].append(copy.deepcopy(warning))
                elif change == 'duplicate_flag':
                    self.audit['comparisons'][0]['flags'].append(copy.deepcopy(flag))
                    self.audit['comparisons'][0]['matched_flags_count'] = 2
                elif change == 'missing_warning': self.audit['per_person_warnings'] = []
                elif change == 'source_window': flag['reference_periods']['som_cinema'] = 'past month'
                elif change == 'name': warning['name'] = 'Somebody else'
                elif change == 'component_id': warning['component_ids'] = ['unavailable_measure']
                elif change == 'narrative_edit': warning['requires_narrative_edit'] = True
                elif change == 'foreign_flag': flag['persona_id'] = 'f' * 32
                else: warning['id'] += ':duplicate-alias'
                with self.assertRaises(ValueError): self.project()

    def test_duplicate_sample_members_cannot_be_hidden_by_matching_hashes(self):
        self.sampled[1] = copy.deepcopy(self.sampled[0])
        self.sample_path.write_text(json.dumps(self.sampled))
        self.audit['input'].update(sample_file_sha256=file_hash(self.sample_path),
                                   sample_canonical_sha256=digest(self.sampled))
        with self.assertRaisesRegex(ValueError, 'unique sampled member IDs'): self.project()

    def test_attach_projects_same_warning_into_biography_and_safe_trace_separately_from_findings(self):
        self.project()
        output = self.root / 'delivery'; run = output / 'biographies'; population = output / 'population'
        run.mkdir(parents=True); population.mkdir()
        (run / 'sampled.json').write_bytes(self.sample_path.read_bytes())
        profiles = []
        for row in self.sampled:
            profile = copy.deepcopy(self.profile); profile['id'] = row['id']; profiles.append(profile)
        def save(path, value): path.write_text(json.dumps(value))
        save(run / 'manifest.json', self.manifest)
        (run / 'profiles.jsonl').write_text('\n'.join(json.dumps(p) for p in profiles))
        save(run / 'failures.json', [])
        save(population / 'progress.json', {'status': 'complete'})
        save(output / 'population-acceptance.json', {})
        save(output / 'biography-export_provenance.json', {
            'source_manifest_sha256': digest(self.manifest), 'profiles_sha256': digest(profiles),
            'output_sha256': {}, 'export_status': 'passed', 'acceptance_issues': []})
        readings = [{'id': p['id'], 'life_only_warnings': ['preserved ledger warning'],
                     'findings': [{'id': 'narrative-1', 'status': 'confirmed'}]} for p in profiles]
        save(self.audit_path.parent / 'biography-review.json', {'profiles': readings})
        revision_evidence = [{'id': p['id'], 'text_source': 'reviewed_revision',
                             'review': {'resolved_findings': ['narrative-1']}} for p in profiles]
        store = SimpleNamespace(manifest={'contract_sha256': 'draw', 'biography_sample': {'indices': [17, 18]}},
            metadata=lambda: {'foundation_outcomes_complete': True}, summary=lambda: {},
            crosstab=lambda *a, **k: [], properties=lambda: [], close=lambda: None)
        def trace(_run, identifier):
            return {'id': identifier, 'stages': [{'stage_name': 'prose', 'status': 'validated',
                'receipt': {'model': KIMI_K31, 'request': {'model': KIMI_K31}, 'response_model': KIMI_K31}}]}
        with patch('report_delivery.ROOT', self.root), patch('report_delivery.PopulationStore', return_value=store), \
                patch('report_delivery.verify_population_acceptance'), \
                patch('report_delivery.validate_join', side_effect=lambda *args: args[3]), \
                patch('report_delivery.verify_editorial_review', return_value={'reviewed_count': 2}), \
                patch('biography_polish.load_reviewed_profiles', return_value=(profiles, revision_evidence)), \
                patch('biography_polish.accepted_trace', return_value=None), patch('report_delivery.trace_for', side_effect=trace):
            evidence = attach(output, self.root / 'frontend')
        bios = json.loads((population / 'biographies.json').read_text())
        for item in bios['items']:
            revision = item['editorial_revision']
            saved_trace = read_trace(population, item['id'])
            self.assertEqual(saved_trace['editorial_revision'], revision)
            self.assertEqual(revision['review']['resolved_findings'], ['narrative-1'])
            self.assertEqual(revision['life_only_warnings'], ['preserved ledger warning'])
            self.assertEqual(revision['original_reading']['findings'], readings[0]['findings'])
            self.assertEqual(len(revision['statistical_assignment_warnings']), int(item['id'] == self.sampled[0]['id']))
        self.assertEqual(evidence['statistical_assignment_audit']['audit_file_sha256'], file_hash(self.audit_path))


if __name__ == '__main__': unittest.main()
