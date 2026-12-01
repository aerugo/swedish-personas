"""Read-only complete paired viewer for the first-person life-note diagnostic."""
import argparse
import json
from pathlib import Path

from broad_styleguide_report import CSS, FIELDS, LISTS, esc, local_link, read, sha
from first_person24_run import ARMS, ROOT, VOICE, frozen, verify_profile, pipeline, guide
from rich_material import choose_entrypoint
from rich_request_representation import payload_text
from rich_salience import passage_selection

LABELS = {'control': 'A · Vanliga livsanteckningar', 'first_person': 'B · Livsanteckningar i jagform'}
STYLE = """
main{max-width:1440px}.compare{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}
.arm{min-width:0}.arm+.arm{border-left:1px solid #d6ded5;padding-left:28px}.arm-label{font:700 13px/1.5 system-ui;color:#2d6654;margin-bottom:12px}
.field{margin:26px 0;padding-top:18px;border-top:1px solid #d6ded5}.prose,.note-text{font:18px/1.8 Georgia,serif;white-space:pre-wrap;overflow-wrap:anywhere}
.note{margin:18px 0}.note-meta,.source-id{font:12px/1.6 ui-monospace,monospace;overflow-wrap:anywhere;color:#52675d}
.notice{padding:15px 18px;border-left:3px solid #b58028;background:#faf0db}.status{font-size:14px}.links{display:flex;gap:9px 20px;flex-wrap:wrap;margin:16px 0}
.controls{position:sticky;top:0;z-index:2;background:#f4f2eaf5;padding:14px 0;display:flex;gap:16px;flex-wrap:wrap;align-items:end;border-bottom:1px solid #cbd6ca}
.controls label{display:grid;grid-template-columns:minmax(0,1fr);gap:5px;font:600 13px system-ui;min-width:0}select{font:inherit;padding:8px;background:#fffefa;border:1px solid #aebbaf;border-radius:5px;min-width:0;max-width:100%;width:100%}
.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #d6ded5}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}
.reading{padding:16px;background:#edf1e9;margin:16px 0}.reading p{white-space:pre-wrap}.reading blockquote{white-space:pre-wrap;border-left:3px solid #a4b5a3;padding-left:16px;margin-left:0}
[hidden]{display:none!important}body[data-view=control] .arm[data-arm=first_person],body[data-view=first_person] .arm[data-arm=control]{display:none}
body[data-view=control] .compare,body[data-view=first_person] .compare{display:block}body[data-view=first_person] .arm+.arm{border:0;padding-left:0}
@media(max-width:800px){main{padding:16px}.person,.card{padding:20px}.compare{grid-template-columns:1fr;gap:20px}.arm+.arm{border-left:0;border-top:1px solid #d6ded5;padding:18px 0 0}.controls{position:static}.controls label{flex:1 1 150px}.prose,.note-text{font-size:17px}h1{overflow-wrap:anywhere}}
@media print{.controls{display:none}.person{break-before:page}.prose,.note-text{font-size:12pt}}
"""
SCRIPT = """
(()=>{const person=document.getElementById('person-filter'),field=document.getElementById('field-filter'),view=document.getElementById('view');
function apply(){document.body.dataset.view=view.value;let n=0;document.querySelectorAll('article.person').forEach(p=>{p.hidden=person.value!=='all'&&p.dataset.personId!==person.value;if(!p.hidden)n++;p.querySelectorAll('[data-field]').forEach(f=>f.hidden=field.value!=='all'&&field.value!==f.dataset.field);});document.getElementById('visible-count').textContent=n+' personer';}
[person,field,view].forEach(e=>e.addEventListener('change',apply));apply();})();
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pre(value):
    return '<pre>' + esc(json.dumps(value, ensure_ascii=False, indent=2)) + '</pre>'


def link(path, output, label):
    return '<a href="' + local_link(Path(path), output) + '">' + esc(label) + '</a>'


def paired(values):
    return '<div class="compare">' + ''.join('<div class="arm" data-arm="' + arm + '"><p class="arm-label">' +
        LABELS[arm] + '</p>' + values[arm] + '</div>' for arm in ARMS) + '</div>'


def reading_html(value):
    if isinstance(value, str):
        return '<p>' + esc(value) + '</p>'
    if isinstance(value, list):
        return ''.join('<div class="reading">' + reading_html(v) + '</div>' for v in value)
    if isinstance(value, dict):
        out = []
        for key, v in value.items():
            if key in ('source_sha256', 'source_hashes', 'source_bindings'):
                continue
            if key in ('evidence', 'references'):
                out.append('<details><summary>Källhänvisningar</summary>' + pre(v) + '</details>')
            elif key == 'quote':
                out.append('<blockquote>' + esc(v) + '</blockquote>')
            else:
                out.append('<strong>' + esc(key.replace('_', ' ')) + '</strong>' + reading_html(v))
        return ''.join(out)
    return '<p>' + esc(json.dumps(value, ensure_ascii=False)) + '</p>'


def load(run, in_progress=False):
    manifest, cases = frozen(run)
    bindings = {}
    def bind(path):
        path = Path(path).resolve()
        bindings[str(path)] = sha(path)
    for name in ('manifest.json', 'cases.json', 'prompts.json', 'runner.py', 'plan.md', 'offline_budgets.json', 'summary.json'):
        if (run / name).exists():
            bind(run / name)
    cells, usage, unknown = {}, {}, []
    for arm in ARMS:
        arm_run = run / 'arms' / arm
        bind(arm_run / 'manifest.json')
        usage[arm] = {s: dict(responses=0, prompt_tokens=0, completion_tokens=0, total_tokens=0, missing_usage=0) for s in ('life', 'prose')}
        for case in cases:
            ident = case['id']; folder = arm_run / 'stages' / ident
            profile_path = arm_run / 'profiles' / (ident + '.json')
            failure_path = arm_run / 'failures' / (ident + '.json')
            profile = read(profile_path) if profile_path.exists() else None
            failure = read(failure_path) if failure_path.exists() else None
            require(not (profile and failure), 'Conflicting success and failure: ' + ident)
            life_path = folder / 'life_record.json'
            life = read(life_path) if life_path.exists() else None
            if profile:
                verify_profile(arm_run, arm, case, profile)
                require(profile['life_record'] == life, 'Life sidecar differs')
                anchors = case['source_profile']['narrative_selection']['anchors']
                passages = passage_selection(ident, life, anchors, variant_seed=0)
                entrypoint = choose_entrypoint(life, ident, 0)
                require(profile['narrative_selection'] == {'anchors': anchors, 'passages': passages}, 'Selection differs')
                require(profile['entrypoint_plan'] == entrypoint, 'Opening differs')
                expected = guide.build_payload(case['row']['base'], profile['selected_components'], life, anchors, passages,
                    established_work=case['source_profile'].get('established_work'), entrypoint=entrypoint,
                    precise=True, scope_clarifications=True)
                receipt = read(folder / 'prose.attempt1.json')['receipt']
                require(receipt['request']['messages'] == [{'role': 'system', 'content': guide.SYSTEM},
                    {'role': 'user', 'content': payload_text(expected)}], 'Writer request differs from complete reconstructed input')
                bind(profile_path)
            if failure:
                bind(failure_path)
            if life_path.exists():
                bind(life_path)
            for stage in ('life', 'prose'):
                attempts = list(folder.glob(stage + '.attempt*.json'))
                require(len(attempts) <= 1, 'More than one response attempt')
                for path in attempts:
                    envelope = read(path)
                    require('reused_from' not in envelope, 'Historical response counted as new')
                    pipeline.StageRunner.validate_saved_attempt(folder, ident, stage, 1, envelope, require=True)
                    receipt = envelope['receipt']; req = receipt['request']
                    require(req['model'] == manifest['model'] and req['temperature'] == 0.7 and req['max_tokens'] == 8192, 'Receipt settings differ')
                    totals = usage[arm][stage]; totals['responses'] += 1
                    values = receipt.get('usage') or {}
                    for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                        if type(values.get(key)) is int:
                            totals[key] += values[key]
                    totals['missing_usage'] += not all(type(values.get(k)) is int for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
                marker = folder / (stage + '.dispatch1.json')
                if marker.exists() and not attempts:
                    unknown.append({'arm': arm, 'id': ident, 'stage': stage, 'status': 'in_flight_or_unreceipted' if in_progress else 'unreceipted_unknown_cost'})
                for path in folder.glob(stage + '*.json'):
                    bind(path)
            for name in ('narrative_anchors.json', 'narrative_passages.json', 'narrative_entrypoint.json', 'writer_contract.json'):
                if (folder / name).exists():
                    bind(folder / name)
            status = 'färdigt porträtt' if profile else ('stoppat · sparat fel' if failure else ('pågår eller väntar' if in_progress else 'ofullständigt · sluttext saknas'))
            cells[(arm, ident)] = {'profile': profile, 'life': life, 'failure': failure, 'status': status}
    for name, expected in manifest['source_input_hashes'].items():
        path = run / 'source_snapshot' / name
        require(sha(path) == expected, 'Source snapshot differs')
        bind(path)
    return manifest, cases, cells, usage, unknown, bindings


def render(run, output=None, reading_paths=None, in_progress=False):
    run = Path(run).resolve(); output = Path(output).resolve() if output else run / 'report.html'
    manifest, cases, cells, usage, unknown, bindings = load(run, in_progress)
    completed = sum(c['profile'] is not None for c in cells.values())
    failures = sum(c['failure'] is not None for c in cells.values())
    parts = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Vems röst blir ett porträtt?</title><style>', CSS, STYLE,
        '</style></head><body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · parat utvecklingsprov</p><h1>Vems röst blir ett porträtt?</h1>',
        '<p>Tre personer, två sätt att skriva nya livsanteckningar. Samma svenska stilguide skriver sedan alla elva biografifält. De fullständiga porträtten och listorna visas utan ändringar.</p>',
        '<p class="notice" id="run-status">', str(completed), ' av 6 porträtt färdiga · ', str(failures), ' sparade fel. ', 'Körningen pågår.' if in_progress else 'Saknade resultat räknas inte som lyckade prov.',
        ' Detta är återanvända utvecklingspersoner, inte populationsvalidering eller en godkänd produktionsversion.</p></header>',
        '<section class="card" id="method"><h2>Det enda experimentella tillägget</h2>',
        '<p>Båda armarna får samma grundperson, statistiska tilldelningar, prioriteringar, etablerade familj, historia och arbetsprofil. Kod kopplar den fasta livskärnan till de nya anteckningarna. Gamla detaljutkast och färdiga biografier går inte in i modellerna.</p>',
        '<p>A använder den befintliga metoden för konkreta livsanteckningar. B lägger till:</p><blockquote>', esc(VOICE), '</blockquote>',
        '<p>Båda får samma förtydligande av giltiga base-ankare. Den oförändrade v1-skribenten får varje arms nya material. Urvalspolicy och frö 0 är lika, men nya anteckningar och vald bakgrundsingång kan skilja sig. Jagformen är påhittat arbetsmaterial, inte ett insamlat intervjusvar eller ny statistisk evidens.</p>',
        '<p>', esc(manifest['model']), ' · temperatur 0,7 · 8 192 token per steg · ett svarsförsök per steg · högst två samtidiga arbetare. Thinking anges inte uttryckligen. Inga nya klassificerare, redigerare, arbetsprofiler eller modellbedömare körs.</p>',
        '<p>Det deklarerade fortsättningskravet är tydlig helhetspreferens i minst två av tre par och ingen tydlig försämring av rikedom eller faktisk kontinuitet. Längd, format och antalet fakta är inte kvalitetsmått. Misslyckanden får inte väljas bort.</p><div class="links">',
        link(run / 'plan.md', output, 'Fryst försöksplan'), link(run / 'manifest.json', output, 'Körningskontrakt'), link(run / 'prompts.json', output, 'Exakta livspromptar'),
        link(run / 'offline_budgets.json', output, 'Kontextkontroll före körning'), '</div></section>',
        '<section class="card" id="editorial"><h2>Redaktionell läsning</h2>']
    paths = list(reading_paths or [])
    if not paths and (run / 'editorial_reading.json').exists():
        paths = [run / 'editorial_reading.json']
    if not paths:
        parts += ['<p>Ingen jämförande kvalitetsbedömning är infogad ännu. Tekniska kontroller visar att materialet återges troget, inte vilket porträtt som är bättre.</p>']
    for path in paths:
        path = Path(path).resolve(); data = read(path)
        declared = data.get('source_sha256', data.get('source_hashes', {}))
        for rel, expected in declared.items():
            source = Path(rel) if Path(rel).is_absolute() else (run / rel if (run / rel).exists() else ROOT / rel)
            require(sha(source) == expected, 'Editorial source differs: ' + str(source))
            bindings[str(source.resolve())] = expected
        bindings[str(path)] = sha(path)
        parts += ['<p>Efterföljande Codex-läsning, separat från formatkontroll och inte oberoende mänsklig acceptans.</p>',
            reading_html({k: v for k, v in data.items() if k != 'lasprotokoll'}),
            '<div class="links">', link(path, output, 'Samlad läsning')]
        for person, rel in data.get('lasprotokoll', {}).items():
            source = (run / rel).resolve()
            require(source.is_file(), 'Individual reading missing: ' + str(source))
            bindings[str(source)] = sha(source)
            parts += [link(source, output, 'Läsprotokoll · ' + person.capitalize())]
        parts += ['</div>']
    parts += ['</section><div class="controls"><label>Person<select id="person-filter"><option value="all">Alla tre</option>',
        ''.join('<option value="' + c['id'] + '">' + esc(c['row']['base']['name']) + '</option>' for c in cases),
        '</select></label><label>Visa<select id="view"><option value="compare">Båda versionerna</option><option value="control">A · Vanliga anteckningar</option><option value="first_person">B · Jagform</option></select></label>',
        '<label>Textfält<select id="field-filter"><option value="all">Alla fält</option>', ''.join('<option value="' + f + '">' + esc(label) + '</option>' for f, label in FIELDS.items()),
        '<option value="lists">Båda listorna</option></select></label><span id="visible-count"></span></div>']
    for case in cases:
        ident, base = case['id'], case['row']['base']
        parts += ['<article class="person" id="person-', ident, '" data-person-id="', ident, '"><h2>', esc(base['name']), '</h2><p class="muted">', esc(base['age']), ' år · ', esc(base['kommun']), '</p>',
            paired({arm: '<p class="status" data-status="' + arm + '">' + esc(cells[(arm, ident)]['status']) + '</p>' for arm in ARMS})]
        for field, label in FIELDS.items():
            values = {}
            for arm in ARMS:
                p = cells[(arm, ident)]['profile']
                values[arm] = '<div class="prose" data-final-field="' + field + '">' + esc(p['texts'][field]) + '</div>' if p else '<p class="muted">Ingen färdig sluttext finns.</p>'
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>', paired(values), '</section>']
        parts += ['<section class="field" data-field="lists"><h3>Kunskaper och intressen</h3>', paired({arm:
            ''.join('<h4>' + esc(label) + '</h4><ul data-list="' + key + '">' + ''.join('<li>' + esc(item) + '</li>' for item in cells[(arm, ident)]['profile'][key]) + '</ul>' for key, label in LISTS.items())
            if cells[(arm, ident)]['profile'] else '<p>Inga färdiga listor finns.</p>' for arm in ARMS}), '</section>',
            '<details class="life-notes"><summary>Hela de nya livsanteckningarna</summary>']
        note_html = {}
        for arm in ARMS:
            cell = cells[(arm, ident)]; life = cell['life']
            note_html[arm] = ''.join('<div class="note" data-note-id="' + esc(d['id']) + '"><div class="note-text">' + esc(d['text']) + '</div><p class="note-meta">' + esc(d['id']) + ' · ' + esc(d['origin']) + '</p></div>' for d in life['details']) if life else '<p>Inget godkänt livsunderlag finns.</p>'
            if life:
                note_html[arm] += '<details><summary>Komplett livsrecord och metadata</summary>' + pre(life) + '</details>'
        parts += [paired(note_html), '</details><details class="fixed-core"><summary>Gemensamma fasta förhållanden och källor</summary>',
            '<p>Den befintliga familjen och historien är etablerad fiktion där uppgifterna inte följer av en angiven källa. De hålls lika mellan armarna; detta gör dem inte till uppmätta personuppgifter.</p>',
            '<details><summary>Fast livskärna</summary>', pre(case['fixed_core']), '</details><details><summary>Statistiska tilldelningar och deras betydelser</summary>', pre(case['life_payload']['components']),
            '</details><details><summary>Etablerat arbete</summary>', pre(case['source_profile'].get('established_work')), '</details><div class="links">',
            link(run / 'source_snapshot' / 'profiles' / (ident + '.json'), output, 'Arkiverad ursprungsprofil'), link(run / 'cases.json', output, 'Samtliga frysta indata'), '</div></details>',
            '<details class="execution"><summary>Körningsstatus, fel och validerade resultat</summary>']
        for arm in ARMS:
            cell = cells[(arm, ident)]; folder = run / 'arms' / arm
            parts += ['<h4>', LABELS[arm], '</h4>']
            if cell['failure']:
                parts += ['<div class="notice" data-failure="', arm, '">', pre(cell['failure']), '</div>']
            parts += ['<div class="links">']
            for rel, label in ((f'profiles/{ident}.json', 'Hela nya profilen'), (f'stages/{ident}/life.json', 'Validerat livsresultat'), (f'stages/{ident}/prose.json', 'Validerat skrivresultat')):
                if (folder / rel).exists():
                    parts += [link(folder / rel, output, label)]
            parts += ['</div>']
        parts += ['</details><p class="source-id">', ident, '</p></article>']
    parts += ['<section class="card" id="usage"><h2>Nya svar och tokenåtgång</h2><div class="table-wrap"><table><thead><tr><th>Arm</th><th>Steg</th><th>Svar</th><th>Indata</th><th>Utdata</th><th>Totalt</th></tr></thead><tbody>']
    for arm in ARMS:
        for stage, totals in usage[arm].items():
            parts += ['<tr data-usage="', arm, ':', stage, '"><th>', LABELS[arm], '</th><td>', 'Livsunderlag' if stage == 'life' else 'Skribent', '</td>',
                ''.join('<td>' + str(totals[k]) + '</td>' for k in ('responses', 'prompt_tokens', 'completion_tokens', 'total_tokens')), '</tr>']
    missing = sum(v['missing_usage'] for values in usage.values() for v in values.values())
    parts += ['</tbody></table></div><p>Alla mottagna nya svar räknas, även underkända. Historiska arbets- och klassificeringssvar räknas inte igen. ', str(missing),
        ' svar saknar fullständig tokenredovisning. ', str(len(unknown)), ' startade anrop saknar mottaget kvitto; deras kostnad är okänd', ' och de kan fortfarande pågå' if in_progress else '', '.</p>']
    if unknown:
        parts += ['<details><summary>Anrop utan kvitto</summary>', pre(unknown), '</details>']
    parts += ['<div class="links">', link(run / 'summary.json', output, 'Körningssammanställning'), link(output.with_suffix('.manifest.json'), output, 'Visningskvitto och källhashar')]
    for name, label in (('execution_verification.json', 'Granskning av anrop och tokenbudget'),
                        ('writer_payload_verification.json', 'Rekonstruerade skribentindata'),
                        ('editorial_reference_verification.json', 'Kontrollerade läshänvisningar')):
        path = run / name
        if path.exists():
            bindings[str(path)] = sha(path)
            parts += [link(path, output, label)]
    parts += ['</div></section></main><script>', SCRIPT, '</script></body></html>']
    for name in ('first_person24_report.py', 'first_person24_run.py', 'broad_styleguide_report.py', 'gemma_styleguide_report.py', 'writer_structure_report.py'):
        path = Path(__file__).with_name(name); bindings[str(path)] = sha(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(''.join(parts), encoding='utf-8')
    receipt = {'report_sha256': sha(output), 'renderer_sha256': sha(__file__), 'source_hashes': bindings,
        'cases': [c['id'] for c in cases], 'arms': list(ARMS), 'complete_profiles': completed,
        'saved_failures': failures, 'in_progress': in_progress, 'new_usage_by_arm_stage': usage,
        'dispatches_without_receipts': unknown, 'editorial_readings': [str(Path(p).resolve()) for p in paths],
        'scope': 'Faithful display, reconstructed writer inputs and saved receipt guards. No inference, prose edits or literary/population acceptance.'}
    output.with_suffix('.manifest.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    return output


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--output', type=Path)
    ap.add_argument('--reading', type=Path, action='append', default=[])
    ap.add_argument('--in-progress', action='store_true')
    args = ap.parse_args()
    print(render(args.run, args.output, args.reading, args.in_progress))
