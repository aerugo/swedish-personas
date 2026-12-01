"""Report integrity: unsafe generated content, provenance, and missing results."""
import json
import hashlib
import copy
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import rich_report as report
import audit_rich_narratives as audit


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.attributes = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attributes.append((tag, dict(attrs)))


def example():
    assignment = {'id': 'a', 'label_sv': 'Biblioteksbesök', 'value': 'no', 'value_sv': 'nej',
                  'origin': 'model_plausibility_edit', 'source_assigned_value': 'yes',
                  'source_ids': ['safe', 'unsafe'], 'reference_year': 2025,
                  'edit': {'reason': 'En uttrycklig modellbedömning'}}
    return {
        'profiles': [{
            'id': 'x', 'base': {'name': 'Testperson', 'age': 31, 'kommun': 'Umeå'},
            'texts': {f: 'Hon går till biblioteket.\n\nDär lånar hon böcker.' for f in report.FIELDS},
            'life_record': {'preferred_name': 'Testperson', 'current_activity': 'arbetar',
                            'major_attributes': [{'attribute': 'en uppgift', 'value': 'innehåll',
                                                  'origin': 'model_prior_assignment', 'component_ids': [],
                                                  'reason': 'Modellantagande, inte uppmätt'}]},
            'initial_components': [dict(assignment, value='yes', value_sv='ja', origin='empirical_assignment')],
            'selected_components': [assignment], 'editor': {'classification': 'very_unlikely', 'edits': []},
        }],
        'manifest': {'n': 1, 'model': 'test-only', 'recipe': 'test-only', 'editor': 'on'},
        'summary': {'words': {'x': 999999}, 'population_certified': False},
        'registry': {'components': [], 'sources': {
            'safe': {'title': 'Säker källa', 'url': 'https://example.org/table?a=1&b=2'},
            'unsafe': {'title': 'Osäker källa', 'url': 'javascript:alert(1)'}}},
        'failures': [], 'sampled': [],
    }


class RichReportTests(unittest.TestCase):
    def integrated_fixture(self):
        data = example()
        data['manifest'].update(recipe='rich-swedish-development-0.12', writer_style='swedish-guide-v1',
                                life_material_mode='concrete-notes', prelife_work={'version': 'prelife-work-1.0'})
        profile = data['profiles'][0]
        note = {'id': 'd1', 'text': 'Hon hämtar systern efter kvällspasset.',
                'origin': 'fictional_elaboration', 'entrypoint_candidate': True}
        profile['life_record']['details'] = [note, {'id': 'd2', 'text': 'De äter kvällsmat tillsammans.'}]
        profile['entrypoint_plan'] = {'status': 'selected', 'seed': 29,
                                     'candidate_ids': ['d1'], 'target_field': 'cultural_background',
                                     'selected': {'detail_id': 'd1', 'text': note['text']}}
        work = {'job_title': 'Testtitel', 'workplace': 'En fiktiv verkstad', 'seniority': 'erfaren',
                'tools': ['En skiftnyckel'], 'tasks': [{'task_id': '1234-01', 'share_percent': 100,
                 'detail': 'Hon kontrollerar skruvförbanden.', 'task': 'Kontrollera monterade delar', 'computer_based': 'nej'}]}
        profile['work_record'] = {'status': 'validated', 'origin': 'model_prior_assignment', 'occupation_code': '1234', 'work': work}
        profile['established_work'] = copy.deepcopy(profile['work_record'])
        return data

    def test_new_material_and_work_are_mode_scoped_not_recipe_assumed(self):
        data = self.integrated_fixture()
        document = report.pipeline_section(data, Path('/nonexistent'))
        for phrase in ('konkreta livsanteckningar', 'personens eget material', 'Skrivarens v1-stilprompt är oförändrad',
                       'Fastställ arbetet före livsunderlaget', 'utbildningens längd är inte en ålder',
                       'inte ett uppnått kvalitetsresultat'):
            self.assertIn(phrase, document)
        data['manifest'].update(life_material_mode='connected', writer_style='legacy')
        del data['manifest']['prelife_work']
        document = report.pipeline_section(data, Path('/nonexistent'))
        self.assertIn('Bygg ett sammanhängande livsunderlag', document)
        for phrase in ('personens eget material', 'Fastställ arbetet före livsunderlaget', 'v1-stilprompt är oförändrad'):
            self.assertNotIn(phrase, document)
        data['manifest']['recipe'] = 'rich-swedish-development-0.13'
        self.assertEqual(report.pipeline_section(data, Path('/nonexistent')), document.replace('rich-swedish-development-0.12', 'rich-swedish-development-0.13'))

    def test_readable_work_and_notes_do_not_enter_biography_counts(self):
        data = self.integrated_fixture()
        document = report.render_report(data, Path('/nonexistent'))
        self.assertIn('Katalogens uppgift:</strong> Kontrollera monterade delar', document)
        self.assertIn('Personens utförande:</strong> Hon kontrollerar skruvförbanden.', document)
        self.assertIn('inte uppmätta svenska tidsandelar', document)
        self.assertIn('Antalet anteckningar mäter inte deras kvalitet', document)
        self.assertIn('Valt stoff för Bakgrund och sammanhang · d1', document)
        self.assertIn('88</span> ord', document)
        parsed = Structure()
        parsed.feed(document)
        self.assertEqual(sum(tag == 'section' and 'bio-field' in attrs.get('class', '') for tag, attrs in parsed.attributes), 11)
        panels = [attrs for tag, attrs in parsed.attributes if tag == 'details' and attrs.get('class') in ('work-profile', 'life-material')]
        self.assertEqual(len(panels), 2)
        self.assertTrue(all('open' not in attrs for attrs in panels))
        self.assertLess(document.index('Hälsa och vård'), document.index('Arbetsprofil och veckans uppgifter'))

    def test_no_entrypoint_and_unresolved_work_remain_explicit(self):
        data = self.integrated_fixture()
        profile = data['profiles'][0]
        profile['entrypoint_plan'].update(status='no_eligible_candidate', candidate_ids=[], selected=None)
        profile['work_record'].update(status='catalogue_role_mismatch', work=None,
                                     problem={'reason': 'Bara två uppgifter passar den angivna verksamheten.'})
        profile['established_work'] = dict(profile['work_record'])
        document = report.render_report(data, Path('/nonexistent'))
        self.assertIn('Ingen behörig kandidat fanns', document)
        self.assertIn('Det betyder inte att personen är arbetslös', document)
        self.assertIn('Bara två uppgifter passar den angivna verksamheten.', document)
        self.assertNotIn('Personens utförande:', document)

    def test_new_generated_panels_escape_all_text(self):
        data = self.integrated_fixture()
        profile = data['profiles'][0]
        payload = '</summary><img src=x onerror=alert(1)>'
        profile['entrypoint_plan']['selected'].update(detail_id=payload, text=payload)
        profile['entrypoint_plan'].update(seed=payload, candidate_ids=[payload])
        profile['life_record']['details'][0].update(id=payload, text=payload)
        work = profile['established_work']['work']
        work.update(job_title=payload, workplace=payload, tools=[payload])
        work['tasks'][0].update(task_id=payload, task=payload, detail=payload, computer_based=payload)
        document = report.render_report(data, Path('/nonexistent'))
        parsed = Structure()
        parsed.feed(document)
        self.assertNotIn('img', parsed.tags)
        self.assertNotIn(payload, document)
        self.assertEqual(parsed.tags.count('script'), 1)

    def test_material_diagnostics_preserve_missing_nochoice_and_receipt_scope(self):
        data = self.integrated_fixture()
        original = data['profiles'][0]
        no_choice = copy.deepcopy(original)
        no_choice.update(id='y')
        no_choice['entrypoint_plan'].update(status='no_eligible_candidate', candidate_ids=[], selected=None)
        no_choice['life_record']['details'] = []
        no_choice['work_record'].update(status='catalogue_role_mismatch', work=None)
        missing = copy.deepcopy(original)
        missing.update(id='z')
        missing['life_record']['details'] = []
        del missing['entrypoint_plan']
        del missing['work_record']
        profiles = [original, no_choice, missing]
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'manifest.json').write_text(json.dumps(dict(data['manifest'], n=4)))
            (run / 'profiles.jsonl').write_text(''.join(json.dumps(p) + '\n' for p in profiles))
            (run / 'sampled.json').write_text('[]')
            for person, reused in [('x', False), ('failed-person', False), ('y', True)]:
                folder = run / 'stages' / person
                folder.mkdir(parents=True)
                receipt = {'receipt': {'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15}}}
                if reused:
                    receipt['reused_from'] = '/old-run'
                (folder / 'work.attempt1.json').write_text(json.dumps(receipt))
            result = audit.diagnostics(run)
        process = result['material_process']
        self.assertFalse(result['all_people_accounted_for'])
        self.assertEqual(process['life_notes']['total'], 2)
        self.assertEqual(process['background_entrypoints']['statuses'], {'selected': 1, 'no_eligible_candidate': 1})
        self.assertEqual(process['background_entrypoints']['missing_plans'], 1)
        self.assertEqual(process['background_entrypoints']['candidate_count'], 1)
        self.assertEqual(process['work']['statuses'], {'validated': 1, 'catalogue_role_mismatch': 1})
        self.assertEqual(process['work']['missing_records'], 1)
        self.assertEqual(result['usage_by_stage']['work']['requests_with_receipts'], 3)
        self.assertEqual(result['usage_by_execution']['new_inference']['total_tokens'], 30)
        self.assertEqual(result['usage_by_execution']['reused_receipts']['total_tokens'], 15)
        self.assertIsNone(result['people'][2]['material_process']['entrypoint'])
        data['narrative_diagnostics'] = result
        document = report.diagnostics_section(data)
        self.assertIn('Saknad plan är inte samma sak', document)
        self.assertIn('Arbetsstegets sparade modellsvar, inklusive omtag och återanvända svar', document)
        self.assertIn('inte porträttens rikedom', document)
        legacy = example()
        self.assertEqual(audit.material_process(legacy['profiles'], legacy['manifest']), (None, {}))

    def selection_fixture(self, profile):
        anchor = {'id': 'a', 'content': 'En återkommande vardagsvana.', 'anchor_ids': ['a'],
                  'detail_ids': [], 'inclusion_probability': .4, 'draw': .12,
                  'selected': True, 'reasons': ['ordinary_emphasis']}
        passage = {'id': 'detail:d1', 'content': 'Hon och systern reparerar cykeln tillsammans.',
                   'anchor_ids': ['a'], 'detail_ids': ['d1'], 'inclusion_probability': .9,
                   'draw': .25, 'selected': True, 'reasons': ['whole_passage_draw']}
        history = {'id': 'life:history', 'content': '[{"age": 20, "event": "flyttade"}]',
                   'anchor_ids': [], 'detail_ids': [], 'inclusion_probability': .86,
                   'draw': .3, 'selected': True, 'reasons': ['preserve_history_without_inferred_trauma']}
        profile['narrative_selection'] = {
            'anchors': {'version': 'rich-narrative-salience-0.1', 'variant_seed': 21,
                        'candidates': [anchor], 'selected': [anchor]},
            'passages': {'version': 'rich-narrative-salience-0.1', 'variant_seed': 21,
                         'candidates': [anchor, passage, history], 'selected': [anchor, passage, history]}}
        return passage

    def test_selection_panel_counts_whole_passages_without_double_counting_anchors(self):
        data = example()
        self.selection_fixture(data['profiles'][0])
        document = report.render_report(data, Path('/nonexistent'))
        self.assertIn('Valda grunduppgifter: <strong>1</strong>', document)
        self.assertIn('Prioriterade livspassager: <strong>1</strong>', document)
        self.assertIn('Vald samlad tidslinje: <strong>1</strong>', document)
        self.assertIn('Hon och systern reparerar cykeln tillsammans.', document)
        self.assertIn('Urvalschans (redaktionell): 90.0 %', document)
        self.assertIn('inte andelar i Sveriges befolkning', document)
        self.assertIn('Vald betyder inte att uppgiften faktiskt återges i sluttexten', document)
        self.assertIn('Fullständig berättelseplan och urvalsdiagnostik', document)
        self.assertIn('88</span> ord', document)

    def test_selection_content_and_metadata_are_escaped(self):
        data = example()
        passage = self.selection_fixture(data['profiles'][0])
        payload = '</script><img src=x onerror=alert(1)>'
        passage.update(content=payload, id=payload, reasons=[payload], draw=payload)
        data['profiles'][0]['narrative_selection']['anchors']['variant_seed'] = payload
        document = report.render_report(data, Path('/nonexistent'))
        parsed = Structure()
        parsed.feed(document)
        self.assertNotIn('img', parsed.tags)
        self.assertEqual(parsed.tags.count('script'), 1)
        self.assertNotIn(payload, document)
        self.assertIn('&lt;img', document)

    def test_new_pipeline_explanation_is_recipe_scoped(self):
        data = example()
        legacy = report.pipeline_section(data, Path('/nonexistent'))
        self.assertEqual(report.narrative_selection_panel(data['profiles'][0]), '')
        self.assertNotIn('kontextprojektion', legacy)
        self.assertNotIn('svenska JSON-nycklar', legacy)
        self.assertIn('Bygg ett gemensamt livsunderlag', legacy)
        data['manifest'].update(recipe='rich-swedish-development-0.10', revision_policy='score1 only')
        current = report.pipeline_section(data, Path('/nonexistent'))
        for phrase in ('kontextprojektion', 'eget berättelsefrö', 'Alla fakta begränsar',
                       'inget krav på minst 18 detaljer', 'De redan valda grunduppgifterna förs vidare',
                       'svenska JSON-nycklar: texter, kunskaper och intressen',
                       'befintliga exportformatet utan att ändra texten', 'Råa modellsvar'):
            self.assertIn(phrase, current)
        self.assertNotIn('Bygg ett gemensamt livsunderlag', current)

    def test_editorial_reading_is_bound_to_exact_displayed_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            profile = run / 'profiles.jsonl'
            profile.write_text(json.dumps(example()['profiles'][0]) + '\n')
            reading = {'profiles_jsonl_sha256': hashlib.sha256(profile.read_bytes()).hexdigest(),
                       'summary': 'Kvarstående fel', 'scope': 'Codex-läsning, inte mänsklig acceptans.',
                       'findings': [{'title': '<fel>', 'description': 'Sparad observation.'}]}
            (run / 'editorial_reading.json').write_text(json.dumps(reading))
            data = report.load_run(run)
            self.assertIn('&lt;fel&gt;', report.reading_section(data))
            profile.write_text(profile.read_text() + '\n')
            with self.assertRaisesRegex(ValueError, 'does not match'):
                report.load_run(run)

    def test_full_prose_counts_are_computed_not_trusted_from_summary(self):
        data = example()
        with tempfile.TemporaryDirectory() as tmp:
            document = report.render_report(data, Path(tmp))
        parsed = Structure()
        parsed.feed(document)
        fields = [attrs for tag, attrs in parsed.attributes if tag == 'section' and 'bio-field' in attrs.get('class', '')]
        self.assertEqual(len(fields), 11)
        self.assertEqual(sum(report.word_counts(data['profiles'][0]).values()), 88)
        self.assertIn('88</span> ord', document)
        self.assertNotIn('999999', document)
        self.assertIn('Modellantagande, inte uppmätt', document)
        self.assertIn('Före redigering: ja', document)
        self.assertIn('Ingen separat modellgranskning', document)

    def test_generated_html_and_unsafe_urls_cannot_execute(self):
        data = example()
        payload = '</script><script>alert(1)</script><img src=x onerror=alert(2)>'
        data['profiles'][0]['life_record']['preferred_name'] = payload
        data['profiles'][0]['texts']['persona'] = payload
        data['registry']['sources']['safe']['title'] = payload
        with tempfile.TemporaryDirectory() as tmp:
            document = report.render_report(data, Path(tmp))
        parsed = Structure()
        parsed.feed(document)
        self.assertEqual(parsed.tags.count('script'), 1)
        self.assertNotIn('img', parsed.tags)
        self.assertNotIn(payload, document)
        hrefs = [a.get('href', '') for t, a in parsed.attributes if t == 'a']
        self.assertFalse(any(h.startswith('javascript:') for h in hrefs))
        self.assertIn('https://example.org/table?a=1&b=2', hrefs)
        for url in ['data:text/html,hello', 'file:///tmp/a', '//example.org',
                    'https://u:p@example.org', 'https://example.org\n/x',
                    'https://example.org:bad/', 'https://example.org\\@bad.org']:
            self.assertIsNone(report.safe_url(url))

    def test_incomplete_run_is_explicit_and_profiles_can_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'manifest.json').write_text(json.dumps({'n': 2}))
            (run / 'profiles').mkdir()
            (run / 'profiles/x.json').write_text(json.dumps(example()['profiles'][0]))
            data = report.load_run(run)
            self.assertEqual(len(data['profiles']), 1)
            document = report.render_report(data, run)
            self.assertIn('Ofullständig körning', document)
            self.assertIn('1 sparade porträtt av 2 planerade', document)

    def test_model_review_does_not_become_human_acceptance(self):
        data = example()
        data['profiles'][0]['review'] = {'model': 'review-test', 'provisional_pass': False,
                                        'issues': [{'severity': 'major', 'field': 'persona',
                                                    'quote': '<bad>', 'reason': 'En motsägelse'}],
                                        'scores': {'richness': 5}, 'new_major_attributes': []}
        with tempfile.TemporaryDirectory() as tmp:
            document = report.render_report(data, Path(tmp))
        self.assertIn('inte uppfyllt', document)
        self.assertIn('inte en mänsklig kvalitetsstämpel', document)
        self.assertIn('&lt;bad&gt;', document)

    def test_failed_rereview_keeps_history_separate_from_current_prose(self):
        data = example()
        p = data['profiles'][0]
        p['prose_history'] = [{'stage': 'prose', 'prose': {'texts': {'persona': 'Den tidigare texten.'}}}]
        p['review_history'] = [{'review': {'provisional_pass': True, 'summary': 'Gällde den tidigare texten.'}}]
        p['prose_refinement'] = {'status': 'review_failed',
                                'targets': [{'id': 'issue:0', 'feedback': {'quote': '<osäkert>', 'reason': 'Granskarens tolkning'}}],
                                'adjudications': [{'target_id': 'issue:0', 'decision': 'retain', 'reason': 'Fiktionen fungerar.'}]}
        with tempfile.TemporaryDirectory() as tmp:
            document = report.render_report(data, Path(tmp))
        parsed = Structure()
        parsed.feed(document)
        fields = [a for t, a in parsed.attributes if t == 'section' and 'bio-field' in a.get('class', '')]
        self.assertEqual(len(fields), 11)  # Prior prose must not enter displayed-prose counts.
        self.assertIn('granskningen av den bearbetade texten misslyckades', document)
        self.assertIn('Ingen separat modellgranskning finns sparad', document)
        self.assertIn('Den tidigare texten.', document)
        self.assertIn('gäller tidigare text', document)
        self.assertIn('Behåll · issue:0', document)
        self.assertIn('&lt;osäkert&gt;', document)
        self.assertNotIn('preliminära tröskel: <strong>uppfyllt', document)


if __name__ == '__main__':
    unittest.main()
