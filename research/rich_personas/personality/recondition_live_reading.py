"""Audit and display the complete, unedited two-person integration pilot."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_report import load_run, render_report

RUN = ROOT / 'artifacts/rich/gemma_reconditioning_live2'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, obj):
    (RUN / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


profiles = [json.loads(s) for s in (RUN / 'profiles.jsonl').read_text().splitlines()]
manifest = read(RUN / 'manifest.json')
protocol = read(RUN / 'pilot_protocol.json')
assert protocol['manifest_sha256'] == sha(RUN / 'manifest.json')
assert protocol['protocol_sha256'] == sha(RUN / 'pilot_protocol.md')
assert protocol['protocol_sha256'] == sha(ROOT / protocol['protocol_path'])
assert len(profiles) == 2 and read(RUN / 'failures.json') == []

for key, folder in [('source_code_hashes', 'code_snapshot'), ('source_input_hashes', 'source_inputs')]:
    for path, digest in manifest[key].items():
        assert sha(ROOT / path) == digest, path
        assert sha(RUN / folder / path) == digest, path

calls = []
for path in sorted((RUN / 'stages').glob('*/*.attempt*.json')):
    attempt = read(path)
    receipt = attempt['receipt']
    budget = read(path.with_name(path.name.replace('.attempt', '.budget')))['budget']
    assert receipt['usage']['prompt_tokens'] == budget['estimated_prompt_tokens']
    assert receipt['transport_errors'] == []
    assert receipt['response']['choices'][0]['finish_reason'] == 'stop'
    assert 'reused_from' not in attempt and 'reused_from' not in receipt
    calls.append({'id': path.parent.name, 'stage': path.name.split('.')[0],
                  'attempt': int(path.stem.split('attempt')[1]),
                  'usage': receipt['usage'], 'finish_reason': 'stop',
                  'input_budget_exact': True})
assert len(calls) == 10 and all(c['attempt'] == 1 for c in calls)
assert not list((RUN / 'stages').glob('*/editor.attempt*.json'))
for path in (RUN / 'stages').glob('*/*.dispatch*.json'):
    assert path.with_name(path.name.replace('.dispatch', '.attempt')).exists()

for p in profiles:
    assert p['believability']['score'] == 5 and p['editor_invoked'] is False
    assert p['initial_components'] == p['selected_components']
    assert p['history_reconditioning']['status'] == 'unchanged_link'
    assert p['history_reconditioning']['invalidated_stages'] == []
    row = next(r for r in read(RUN / 'sampled.json') if r['id'] == p['id'])
    assert p['personality_joint_state'] == row['personality_joint_state']
    for key, n in [('personality_big_five', 5), ('personality_bfas_aspects', 10)]:
        assert len(next(a for a in p['selected_components'] if a['id'] == key)['value']) == n
    assert len(p['texts']) == 11
    assert read(RUN / 'stages' / p['id'] / 'writer_budget_selection.json')['selected'] == 'full'

export = read(RUN / 'development_export/personas_provenance.json')
assert export['rows'] == 2 and export['dropped_records'] == 0
assert export['work_profile_count'] == 2
for name, digest in export['output_sha256'].items():
    assert sha(RUN / 'development_export' / name) == digest, name

old = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
assert sha(old / 'profiles.jsonl') == '66cc8c173310d2dfac10b0eaecd69c63cb12c929bc81e9b63035804c31637070'
assert sha(old / 'report.html') == '930718f7c59252e4cf25bafca06ef1b781743311a3b651dcbf01bf925193b261'


def quote(name, field, text):
    p = next(p for p in profiles if p['base']['name'] == name)
    assert text in p['texts'][field]
    return {'id': p['id'], 'name': name, 'path': 'texts.' + field, 'quote': text}


def note(name, detail_id):
    p = next(p for p in profiles if p['base']['name'] == name)
    d = next(d for d in p['life_record']['details'] if d['id'] == detail_id)
    c = next(c for c in p['narrative_selection']['passages']['candidates']
             if c['id'] == 'detail:' + detail_id)
    return {'id': p['id'], 'name': name,
            'path': 'life_record.details[id=' + detail_id + '].text',
            'quote': d['text'], 'origin': d['origin'], 'selected': c['selected']}


findings = [
    {'title': 'Båda verkliga klassificeringarna behåller den samplade personen.',
     'kind': 'integration_scope',
     'description': 'Gemma svarar 5 för båda grundregistren. Ingen redaktör anropas. Alla ursprungliga komponenter, fem domäner och tio aspekter är identiska efter granskningen. Den nya redigeringsvägen är prövad med explicita offline-fixturer; den har inte aktiverats av modellen i detta liveförsök. Poängen gäller grundregistret före livsnoter och skrivning, inte kvaliteten på de färdiga porträtten.'},
    {'title': 'Fredriks barn blir ett ansvar i stället för en relation.',
     'kind': 'selected_material_loss',
     'description': 'Livsunderlaget har två barn, fyra och två år, hos den andra föräldern och regelbundna helgträffar. d11 är vald för betoning och når skrivaren. Ingen av de elva texterna återger barnens antal, åldrar eller boende/kontakt. I stället återkommer föräldraskap som oro och balans. Detta är en meningsfull förlust av vald fiktion och familjesammanhang, inte ett krav att alla familjefakta alltid ska skrivas ut.',
     'references': [note('Fredrik Björn', 'd11'),
                    quote('Fredrik Björn', 'career_goals_and_ambitions', 'sitt ansvar som förälder')]},
    {'title': 'Användbara vardagsdetaljer finns också kvar.',
     'kind': 'positive_editorial_observation',
     'description': 'Fredrik blir kort mot kollegor vid kvartalsslut; vännernas spelkväll och hjälpen till föräldrarna finns kvar. Mikael låter barnen välja film och hjälper Saga vid köksbordet. Det är konkret material i den efterfrågade riktningen. Att Fredrik bor ensam och ibland går på museum med en partner är förenligt med den samplade relationen, inte ett familjefel. Den nätbaserade bedrägeriutsattheten är fiktiv precisering inom det bredare brottsoffermåttet, inte en separat uppmätt undertypsfördelning.',
     'references': [quote('Fredrik Björn', 'professional_persona', 'blir kort i tonen mot sina kollegor'),
                    quote('Mikael Sjöstedt', 'arts_persona', 'på lördagarna låter han barnen styra valet av film'),
                    quote('Mikael Sjöstedt', 'career_goals_and_ambitions', 'sitter vid köksbordet och hjälper Saga med läxorna')]},
    {'title': 'Mikaels historik blir en förklaring till hans moraliska utveckling.',
     'kind': 'upstream_fiction_amplified_in_prose',
     'description': 'Den modellerade registerhistoriken avser minst ett lagföringsbeslut mellan 15 och 45 år. Uppgiften finns med, men d16 lägger redan till tystnad och en formad ansvarskänsla. Författaren förstärker detta till en berättelse om rastlös ungdom, trygghet och vilja att göra rätt. Det är varken en slutsats från statistiken eller från personlighetslänken. Jämfört med Fredrik Sunell-referensen blir det en pålagd upplösning. Felet kan därför inte tillskrivas enbart sista skrivsteget.',
     'references': [note('Mikael Sjöstedt', 'd16'),
                    quote('Mikael Sjöstedt', 'persona', 'en stark känsla av ansvar och en vilja att göra rätt för sig'),
                    quote('Mikael Sjöstedt', 'cultural_background', 'det är just därifrån hans nuvarande ansvarskänsla och strävan efter stabilitet har sprungit')]},
    {'title': 'Hälsans källbetydelse blir svagare och en ny försäkran tillkommer.',
     'kind': 'source_precision_loss_and_unsupported_assurance',
     'description': 'Mikael har inte valt vare sig bra eller mycket bra som allmän hälsa. Prosan nämner bara mycket bra och tillför att han saknar större medicinska besvär. Det följer inte av frågan eller av ett negativt funktionsnedsättningssvar. Samtidigt kan gott psykiskt välbefinnande samexistera med sämre allmän hälsa; dessa samplade svar behöver inte rättas till.',
     'references': [quote('Mikael Sjöstedt', 'healthcare_persona', 'inte skattar sin allmänna hälsa som mycket bra'),
                    quote('Mikael Sjöstedt', 'healthcare_persona', 'utan några större medicinska besvär eller funktionsnedsättningar')]},
    {'title': 'Ordning, återhämtning och generiska omdömen dominerar igen.',
     'kind': 'editorial_pattern_not_population_estimate',
     'description': 'Båda porträtten börjar med ”är en man som”, båda färdighetsfälten med ”besitter en djup kunskap”. Mikael får ordning, struktur, lugn och träslöjd, medan många av Fredriks aktiviteter förklaras som stresshantering. Enstaka sådana drag kan passa en person; den upprepade berättarramen är problemet. Mikaels ordning och träslöjd finns redan i livsnoterna. Hans två vuxna egna barn och styvfamilj blir också mindre tydliga än Sagas läxhjälp. Denna läsning av två utvalda män är ingen frekvensskattning för befolkningen.',
     'references': [quote('Fredrik Björn', 'skills_and_expertise', 'Fredrik besitter en djup kunskap'),
                    quote('Mikael Sjöstedt', 'skills_and_expertise', 'Mikael besitter en djup kunskap'),
                    quote('Mikael Sjöstedt', 'persona', 'finner ro i ordning och struktur'),
                    note('Mikael Sjöstedt', 'd11'), note('Mikael Sjöstedt', 'd14')]},
    {'title': 'Negativa inventeringar och en för stark religiös tolkning kvarstår.',
     'kind': 'editorial_and_source_interpretation',
     'description': 'Mikaels text räknar upp frånvaro av idrottsförening och funktionsnedsättning. Tron beskrivs som en inre kompass trots att religionens personliga betydelse är samplad som inte alls viktig. Gudstro och låg religiös betydelse är förenliga; problemet är den betydelse som berättaren lägger till. Själfullt språk finns redan i d08. Det behövs ingen korrigering av den ovanliga grundkombinationen för att skriva den troget.',
     'references': [quote('Mikael Sjöstedt', 'sports_persona', 'Han rör sig inte i några organiserade idrottsföreningar'),
                    quote('Mikael Sjöstedt', 'cultural_background', 'en tro på Gud som ger honom en inre kompass'),
                    note('Mikael Sjöstedt', 'd08')]},
]

reading = {
    'summary': 'Teknisk integration och full export passerar. De två porträtten innehåller användbara vardagsdetaljer men når inte det efterfrågade stilresultatet. Ingen ny produktionsstandard eller litterär förbättring är visad.',
    'scope': 'Icke-blind Codex-läsning av samtliga 22 textfält och fyra listor, med livsunderlag, urval, komponenter och de föredragna Stig/Julia- och Fredrik Sunell-referenserna. Två i förväg valda utvecklingsfall; ingen färsk kontrollgrupp, oberoende mänsklig bedömning eller populationsskattning.',
    'findings': findings,
    'next_steps': [
        'Behåll opt-in-integrationen, men mät verklig redigeringsfrekvens och fördelningsförskjutning separat. Tvinga inte fram modellredigeringar för att visa funktionen.',
        'Skilj samplade samband från fiktiva orsaksförklaringar. En lagföring behöver ingen berättelse om ånger eller upprättelse; en ovanlig kombination behöver ingen förklarande bakgrund.',
        'Följ valda relationer genom hela skrivkedjan. Fredriks d11 visar fortsatt förlust trots att materialet finns tillgängligt. Kräv inte att varje livsnot återges och ändra inte prevalenser för att förbättra proseffekten.',
        'Återvänd till källbetydelse och konkreta relationer med en avgränsad ny hypotes. Fulla rika porträtt och en senare fryst bredare utvärdering återstår.'
    ],
    'profiles_jsonl_sha256': sha(RUN / 'profiles.jsonl'),
    'decision': {'integration_checks_pass': True, 'live_edit_path_exercised': False,
                 'all_completed_portraits_read': True, 'recipe_accepted': False,
                 'production_active': False, 'causal_writing_gain_claimed': False},
}
write('editorial_reading.json', reading)

usage = {k: sum(c['usage'][k] for c in calls) for k in ['prompt_tokens', 'completion_tokens', 'total_tokens']}
evidence = {
    'scope': 'Real development generator/export; technical integration distinct from literary or population acceptance.',
    'model': manifest['model'], 'tests_passed_before_live_inference': protocol['tests_passed'],
    'profiles_sha256': sha(RUN / 'profiles.jsonl'), 'manifest_sha256': sha(RUN / 'manifest.json'),
    'source_code_files_verified': len(manifest['source_code_hashes']),
    'source_input_files_verified': len(manifest['source_input_hashes']),
    'requests': calls, 'usage': usage, 'retries': 0, 'pending_dispatches': 0,
    'editor_calls': 0, 'review_calls': 0, 'classifier_scores': [p['believability']['score'] for p in profiles],
    'unchanged_original_and_selected_components': True, 'ten_aspects_retained': True,
    'full_writer_payloads': 2, 'canonical_budget_fallbacks': 0,
    'export': {k: export[k] for k in ['export_status', 'rows', 'dropped_records', 'work_profile_count', 'acceptance_issues']},
    'export_files_verified': len(export['output_sha256']),
    'fields_read': 22, 'lists_read': 4,
    'quotes_checked': sum(len(f.get('references', [])) for f in findings),
    'old_twelve_person_profiles_and_report_unchanged': True,
    'live_edit_path_exercised': False, 'production_active': False,
}
write('integration_evidence.json', evidence)

html = render_report(load_run(RUN))
notice = ('<div class="notice"><strong>Två kompletta utvecklingsporträtt · PoR v1.76.</strong> '
          'Den nya integrationsvägen är aktiverad, men båda verkliga klassificeringarna '
          'svarade 5 och behöll personen. Ingen modellredigering utfördes. '
          '22 textfält, fyra listor och två arbetsprofiler har exporterats. '
          'Tekniska kontroller passerar; skrivstilen är ännu inte accepterad. '
          '<a href="#editorial-reading">Läs hela bedömningen</a>.</div>')
marker = '<nav class="top-links" aria-label="Rapportavsnitt">'
assert html.count(marker) == 1
html = html.replace(marker, notice + marker)
marker = '<h2>Vad ändras i produktionsflödet?</h2>'
extra = ('<h3>Ny utvecklingsoption: omdra berörda personlighetsmått efter en historikändring</h3>'
         '<p><code>--recondition-history</code> kräver sparat ursprungligt gemensamt '
         'tillstånd. Bara den befintliga klassificerarens poäng 1 öppnar redaktören. '
         'Ett faktiskt ändrat historikankare får egen modellproveniens och en ny '
         'villkorad dragning av fem domäner och tio aspekter. Ursprungliga dragningar '
         'bevaras separat. Exporten kontrollerar kedjan mot de verkliga modellsvaren.</p>'
         '<p>Efter en sådan ändring får äldre temperament, arbete, livsunderlag eller '
         'prosa inte återanvändas från en annan körning. Oförändrade fall behåller '
         'sina värden och ordinarie modellindata. Ingen särskild brottssektion, extra '
         'klassificering eller rutinmässig omskrivningsrunda har lagts till. '
         '52 fokuserade tester passerade före detta liveförsök. Redigeringsvägen '
         'testades där med explicita offline-svar, inte med påhittade liveklassificeringar.</p>'
         '<p>Försöket ändrar inga koefficienter, prevalenser eller produktionsstandarder. '
         'En konsekvent villkorad person kan ändå ingå i en felkalibrerad population '
         'efter många modellredigeringar. Verklig redigeringspolicy, bredare samband '
         'och rik svensk prosa behöver fortfarande utvärderas var för sig.</p>'
         '<p>Alla tio anrop avslutades vid första försöket. Totalt '
         + format(usage['total_tokens'], ',').replace(',', ' ') + ' token. '
         'Denna körning aktiverade varken redaktör eller automatisk kvalitetsdomare.</p>'
         '<ol>' + ''.join('<li>' + escape(s) + '</li>' for s in reading['next_steps']) + '</ol>'
         '<p><a href="integration_evidence.json">Genomförande och verifiering</a> · '
         '<a href="editorial_reading.json">Läsning och exakta citat</a> · '
         '<a href="development_export/personas_provenance.json">Faktisk utvecklingsexport</a> · '
         '<a href="../../../research/rich_personas/personality/RECONDITION_INTEGRATION_RESULTS_2026-11-29.md">Resultat och begränsningar</a></p>')
assert html.count(marker) == 1
html = html.replace(marker, marker + extra)
(RUN / 'report.html').write_text(html)
print(json.dumps({'profiles': 2, 'usage': usage, 'quotes_checked': evidence['quotes_checked'],
                  'export_files_verified': evidence['export_files_verified'], 'report_sha256': sha(RUN / 'report.html')}))
