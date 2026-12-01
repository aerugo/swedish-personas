"""Paired, read-only viewer for the four-person continuous-life experiment.

Renders only when invoked. All material and final fields are preserved verbatim;
lineage checks are structural, not a literary or population acceptance decision.
Optional editorial files must bind their source files before being displayed.
"""
import argparse
import json
from pathlib import Path

from broad_styleguide_report import CSS, FIELDS, LISTS, esc, local_link, load_profiles, read, sha
from continuous_life_run import (ARMS, ROOT, assemble, digest, frozen_inputs,
                                 profile_for, require, stage_input, verify_receipt)

LABELS = {'notes': 'A · Nya konkreta anteckningar', 'account': 'B · Sammanhängande livsunderlag'}
STAGES = {'life': 'Livsunderlag', 'prose': 'Elva sluttexter'}
STYLE = """
main{max-width:1400px}.compare{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}
.compare>.arm{min-width:0}.compare>.arm+ .arm{border-left:1px solid #d4dbd2;padding-left:28px}
.arm-label{font-size:13px;font-weight:750;color:#345d51;margin:0 0 12px}
.field{margin:22px 0}.field h3{margin-bottom:12px}.material{font:18px/1.8 Georgia,serif;white-space:pre-wrap;overflow-wrap:anywhere}
.note{padding:0 0 14px;margin:0 0 14px;border-bottom:1px solid #e3e7dd}.note:last-child{border:0}
.note-meta{font:12px/1.4 system-ui,sans-serif;color:#60716b}.notice{padding:14px 18px;background:#fbf1df;border-left:3px solid #b87b38}
.controls{position:sticky;top:0;z-index:3;background:#f3f1e9f5;padding:12px 0;display:flex;align-items:end;flex-wrap:wrap;gap:16px;border-bottom:1px solid #c8d1c7}
.controls label{display:grid;font-size:13px;gap:4px}select{font:inherit;padding:7px;border:1px solid #b6c4ba;border-radius:6px;background:#fffefa;max-width:100%}
.sources{display:flex;gap:8px 18px;flex-wrap:wrap;font-size:13px}.facts-list{padding-left:21px}.source-id{font:12px/1.6 ui-monospace,monospace;overflow-wrap:anywhere}
.status-line{font-size:14px;color:#586b63}.reading{padding:16px;background:#f2f4ec;border-radius:8px;margin:16px 0}.reading blockquote{border-left:3px solid #b8c6bb;margin:10px 0;padding-left:15px;white-space:pre-wrap}
[hidden]{display:none!important}body[data-view=notes] .arm[data-arm=account],body[data-view=account] .arm[data-arm=notes]{display:none}
body[data-view=notes] .compare,body[data-view=account] .compare{display:block}body[data-view=account] .compare>.arm+ .arm{border:0;padding-left:0}
@media(max-width:800px){main{padding:16px}.card,.person{padding:20px}.compare{grid-template-columns:1fr;gap:18px}.compare>.arm+ .arm{border-left:0;border-top:1px solid #d4dbd2;padding:18px 0 0}.controls{position:static}.controls label{flex:1 1 160px}.material{font-size:17px}.person{scroll-margin-top:15px}}
@media print{.controls{display:none}.person{break-before:page}.field{break-inside:auto}.material{font-size:12pt}}
"""
SCRIPT = """
(() => {
 const person=document.getElementById('person-filter'), field=document.getElementById('field-filter'), view=document.getElementById('view');
 function apply(){document.body.dataset.view=view.value;let n=0;
 document.querySelectorAll('article.person').forEach(p=>{p.hidden=person.value!=='all'&&p.dataset.personId!==person.value;if(!p.hidden)n++;
 p.querySelectorAll('[data-field]').forEach(f=>{f.hidden=field.value!=='all'&&f.dataset.field!==field.value;});});
 document.getElementById('visible-count').textContent=n+(n===1?' person':' personer');}
 [person,field,view].forEach(e=>e.addEventListener('change',apply));
 document.querySelectorAll('[data-jump-person]').forEach(e=>e.addEventListener('click',()=>{person.value='all';apply();}));apply();
})();
"""


def bind(path, bindings):
    path = Path(path).resolve()
    bindings[str(path)] = sha(path)


def link(path, output, label):
    return '<a href="' + local_link(Path(path), output) + '">' + esc(label) + '</a>'


def pre(value):
    return '<pre>' + esc(json.dumps(value, ensure_ascii=False, indent=2)) + '</pre>'


def paired(values):
    return '<div class="compare">' + ''.join(
        '<div class="arm" data-arm="' + arm + '"><p class="arm-label">' + LABELS[arm] + '</p>' + values[arm] + '</div>'
        for arm in ARMS) + '</div>'


def resolve_binding(path, run):
    path = Path(path)
    if path.is_absolute():
        return path
    return run / path if (run / path).exists() else ROOT / path


def reading_html(value):
    """Present supplied findings without inventing an evaluation or score."""
    if isinstance(value, str):
        return '<p class="text">' + esc(value) + '</p>'
    if value is None or isinstance(value, (bool, int, float)):
        return '<p>' + esc(json.dumps(value, ensure_ascii=False)) + '</p>'
    if isinstance(value, list):
        return ''.join('<div class="reading">' + reading_html(item) + '</div>' for item in value)
    if isinstance(value, dict):
        out = []
        for key, content in value.items():
            if key in ('source_bindings', 'profiles_jsonl_sha256', 'packet_sha256', 'source_case_sha256', 'mechanical_verification'):
                continue
            if key in ('references', 'evidence', 'source_hashes'):
                out.append('<details><summary>' + esc(key) + '</summary>' + pre(content) + '</details>')
            elif key in ('quote', 'source_quote') and isinstance(content, str):
                out.append('<blockquote>' + esc(content) + '</blockquote>')
            else:
                out.append('<div><strong>' + esc(key.replace('_', ' ')) + '</strong>' + reading_html(content) + '</div>')
        return ''.join(out)
    raise ValueError('Unsupported editorial value')


def readings(paths, run, bindings):
    result = []
    for path in paths:
        path = Path(path).resolve()
        data = read(path)
        require(isinstance(data, dict), 'Editorial reading must be an object')
        source_bindings = data.get('source_bindings', {})
        profile_hashes = data.get('profiles_jsonl_sha256', {})
        require(bool(source_bindings) or bool(profile_hashes), 'Editorial reading lacks source bindings: ' + str(path))
        for item in source_bindings.values():
            source = resolve_binding(item['path'], run)
            require(sha(source) == item['sha256'], 'Editorial source hash differs: ' + str(source))
            bind(source, bindings)
        require(isinstance(profile_hashes, dict), 'Editorial profile hashes must name the experiment arms')
        for arm, expected in profile_hashes.items():
            require(arm in ARMS, 'Editorial reading has unknown arm')
            source = run / 'arms' / arm / 'profiles.jsonl'
            require(sha(source) == expected, 'Editorial profiles differ: ' + arm)
            bind(source, bindings)
        bind(path, bindings)
        result.append((path, data))
    return result


def load_cells(run, parent, cases, bindings):
    cells, usage = {}, {}
    for arm in ARMS:
        folder = run / 'arms' / arm
        profiles = load_profiles(folder / 'profiles.jsonl')
        failures = read(folder / 'failures.json') if (folder / 'failures.json').exists() else []
        failed = {x['id']: x for x in failures}
        require(len(failed) == len(failures), 'Duplicate failures')
        require(set(profiles) <= {c['id'] for c in cases}, 'Unknown final profile')
        require(set(failed) <= {c['id'] for c in cases}, 'Unknown failure')
        for name in ('manifest.json', 'profiles.jsonl', 'failures.json', 'summary.json'):
            if (folder / name).exists(): bind(folder / name, bindings)
        usage[arm] = {stage: dict(responses=0, prompt_tokens=0, completion_tokens=0,
                                  total_tokens=0, responses_without_complete_usage=0,
                                  recorded_transport_errors=0) for stage in STAGES}
        for case in cases:
            ident = case['id']; stage_dir = folder / 'stages' / ident
            cell = {'profile': None, 'life': None, 'life_result': None, 'receipts': {},
                    'failure': failed.get(ident), 'status': 'väntar'}
            for stage in STAGES:
                attempts = sorted(stage_dir.glob(stage + '.attempt*.json'))
                require(len(attempts) <= 1, 'Unexpected additional response attempt')
                if attempts:
                    envelope = read(attempts[0]); receipt = envelope['receipt']
                    require('reused_from' not in envelope, 'Historical receipt must not count as a fresh response')
                    require(receipt.get('model') == parent['model'], 'Receipt model mismatch')
                    bind(attempts[0], bindings)
                    cell['receipts'][stage] = {'path': attempts[0], 'receipt': receipt}
                    totals = usage[arm][stage]; totals['responses'] += 1
                    values = receipt.get('usage') or {}
                    totals['responses_without_complete_usage'] += not all(type(values.get(k)) is int for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
                    totals['recorded_transport_errors'] += len(receipt.get('transport_errors', []))
                    for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                        if type(values.get(key)) is int: totals[key] += values[key]
                accepted = stage_dir / (stage + '.json')
                if accepted.exists():
                    require(stage != 'prose' or cell['life'] is not None, 'Writer lacks accepted life')
                    raw, receipt = verify_receipt(case, arm, stage, folder, parent, cell['life'])
                    bind(accepted, bindings)
                    for suffix in ('.payload.json', '.context.json', '.dispatch.json'):
                        path = stage_dir / (stage + suffix)
                        if path.exists(): bind(path, bindings)
                    if stage == 'life':
                        cell['life_result'] = raw; cell['life'] = assemble(raw, case, arm)
                        require(read(stage_dir / 'life_record.json') == cell['life'], 'Assembled life differs')
                        bind(stage_dir / 'life_record.json', bindings)
                        cell['status'] = 'livsunderlag färdigt; sluttexter saknas'
                    else:
                        _, metadata = stage_input(case, arm, 'prose', cell['life'])
                        require(read(stage_dir / 'passage_metadata.json') == metadata, 'Writer material metadata differs')
                        expected = profile_for(case, arm, cell['life'], raw, metadata, run)
                        require(profiles.get(ident) == expected and read(folder / 'profiles' / (ident + '.json')) == expected,
                                'Final profile differs from saved result: ' + ident)
                        bind(stage_dir / 'passage_metadata.json', bindings)
                        bind(folder / 'profiles' / (ident + '.json'), bindings)
                        require(cell['failure'] is None, 'Complete profile conflicts with terminal failure')
                        cell['profile'] = expected; cell['status'] = 'livsunderlag och sluttexter färdiga'
            if cell['profile'] is None:
                require(ident not in profiles, 'Profile exists without accepted writer')
            if cell['failure']:
                cell['status'] = 'stoppad eller underkänd'
            cells[(arm, ident)] = cell
    return cells, usage


def material_html(cell, arm):
    raw = cell['life_result']
    if raw is None:
        receipt = cell['receipts'].get('life')
        text = '<p class="muted">Inget godkänt livsunderlag finns för denna cell.</p>'
        if receipt:
            text += '<details><summary>Hela mottagna svaret · inte godkänt</summary><pre>' + esc(receipt['receipt'].get('text', '')) + '</pre></details>'
        return text
    if arm == 'account':
        result = '<div class="material" data-material="account">' + esc(raw['life_account_sv']) + '</div>'
    else:
        result = '<div data-material="notes">' + ''.join(
            '<div class="note"><div class="material">' + esc(note['text']) + '</div><div class="note-meta">' +
            esc(note['id']) + ' · ' + esc(note.get('origin', '')) + '</div></div>' for note in raw['details']) + '</div>'
    additions = raw['major_attribute_additions']
    result += '<details><summary>Redovisade nya betydande modelluppgifter (' + str(len(additions)) + ')</summary>' + pre(additions) + '</details>'
    return result


def common_html(case, run, output):
    base, core = case['row']['base'], case['core']
    facts = base['grounded_dossier']['facts']
    out = ['<details><summary>Gemensamma fasta förhållanden och justeringar</summary>',
           '<p>Statistiska tilldelningar ligger fast. Namn, relationer, åldrar och livshändelser i det gemensamma livskärnet är etablerad fiktion där de inte följer av ett angivet mått.</p>',
           '<ul class="facts-list">', ''.join('<li>' + esc(f['text']) + '</li>' for f in facts), '</ul>',
           '<p><strong>Hushåll:</strong> ', esc(core['household']['description']), '</p>',
           '<div class="table-wrap"><table><thead><tr><th>Person</th><th>Relation</th><th>Ålder</th><th>Bor i hushållet</th></tr></thead><tbody>']
    for member in core['household']['members']:
        out += ['<tr><td>', esc(member.get('name') or 'Namn inte fastställt'), '</td><td>', esc(member['relation']),
                '</td><td>', esc(member['age'] if member['age'] is not None else 'Inte fastställd'),
                '</td><td>', 'Ja' if member['co_resident'] else 'Nej', '</td></tr>']
    out += ['</tbody></table></div><p><strong>Tidslinje · huvudpersonens ålder:</strong></p><ul>',
            ''.join('<li>' + esc(event['age']) + ' år: ' + esc(event['event']) + '</li>' for event in core['timeline']), '</ul>',
            '<p><strong>Gemensam bakgrundsingång:</strong> ', esc(case['entrypoint']['text']),
            '</p><p class="muted">Den här ingången är hämtad ur det arkiverade underlaget. Dess gamla antecknings-ID används inte som ID för nytt stoff.</p>',
            '<details><summary>Hela livskärnet, arbetsprofilen och de statistiska tilldelningarna</summary>',
            pre({'core': core, 'established_work': case['established_work'], 'selected_components': case['source_profile']['selected_components']}), '</details>']
    for change in case['reconciliation']['changes']:
        out += ['<div class="reading"><strong>', esc(change['operation']), ' · ', esc(change['source_json_pointer']), '</strong>',
                '<p>', esc(change['reason']), '</p>']
        if change['operation'] != 'exclude_material_from_core':
            out += ['<details><summary>Exakt före och efter</summary>', pre(change), '</details>']
        else:
            out += ['<p class="muted">De ', str(len(change['old'])), ' gamla anteckningarna ingår inte i det nya livsunderlaget.</p>']
        out += ['</div>']
    out += ['<details><summary>Bevarade ovanliga kombinationer och granskningsnoteringar</summary>',
            pre(case['reconciliation']['reviewed_preservations_and_open_issues']), '</details>',
            '<div class="sources">', link(run / 'reconciliation.json', output, 'Fullständig ändringslogg'),
            link(run / 'source_snapshot' / 'profiles' / (case['id'] + '.json'), output, 'Arkiverad ursprungsprofil'), '</div></details>']
    return ''.join(out)


def render(run, output=None, reading_paths=None):
    run = Path(run).resolve(); output = Path(output).resolve() if output else run / 'report.html'
    parent, cases = frozen_inputs(run)
    bindings = {}
    for name in ('manifest.json', 'cases.json', 'prompts.json', 'life_inputs.json', 'reconciliation.json', 'summary.json', 'context_budget.json', 'offline_context.json'):
        if (run / name).exists(): bind(run / name, bindings)
    cells, usage = load_cells(run, parent, cases, bindings)
    paths = list(reading_paths or [])
    if not paths and (run / 'editorial_reading.json').exists(): paths = [run / 'editorial_reading.json']
    editorial = readings(paths, run, bindings)
    title = 'Anteckningar eller sammanhängande liv · fyra personer'
    parts = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>', title, '</title><style>', CSS, STYLE, '</style></head><body data-view="compare"><main>',
             '<header><p class="eyebrow">Swedish Personas · avgränsat forskningsprov</p><h1>', title, '</h1>',
             '<p>Två nya versioner av livsunderlag och biografier för samma fyra fiktiva personer. Till vänster skriver modellen konkreta anteckningar; till höger ett sammanhängande livsunderlag. Samtliga elva sluttexter och båda listorna visas, utan redaktionella ändringar.</p>',
             '<p class="notice">Detta är ett forskningsprov, inte en godkänd produktionspipeline eller befolkningsvalidering. Att underlaget är tekniskt giltigt och fälten kompletta avgör inte om porträttet är rikt, trovärdigt eller välskrivet.</p>',
             '<p class="source-id">', esc(parent['model']), ' · temperatur ', esc(parent['temperature']),
             ' · ', esc(parent['max_tokens']), ' token svarstak per livs- och skrivarsteg · högst ', esc(parent['planned_response_n']), ' mottagna svar</p></header>',
             '<section class="card" id="method"><h2>Vad som förändras i arbetsflödet</h2>',
             '<p>Båda armarna får samma grundperson, komponenter, urvalsbeslut, arbetsprofil och förberedda livskärna. Familjemedlemmar, tidslinje och befintliga betydande uppgifter kopplas till modellsvaren av kod. Tidigare detaljanteckningar och biotexter används inte som nytt stoff. En tidigare vald bakgrundsingång bevaras separat och är gemensam.</p>',
             '<p><strong>A:</strong> Livssteget lämnar nya anteckningar med ID, ursprung och ankare. <strong>B:</strong> Livssteget lämnar en sammanhängande text med naturliga stycken, utan parallell anteckningslista. Båda kan redovisa nya betydande modelluppgifter separat. Vanliga förenliga handlingar, samtal och motiv får utvecklas; ingen person måste få sorg, konflikt eller en viss mängd scener.</p>',
             '<p>Skribenten använder samma oförändrade svenska stilguide v1. Dess användarunderlag skiljer sig mellan armarna, eftersom både det nya stoffet och sättet att presentera det skiljer sig. Det här prövar hela detta alternativ, inte enbart formatering av identiskt innehåll. Inga nya klassificerare, redigerare, arbetsprofiler eller modellbedömare anropas. Ett svarsförsök per steg; misslyckanden behålls.</p>',
             '<p>Den gemensamma livskärnan har först förtydligats och jämkats mot källmåtten. Bland annat skiljs Yvonnes ensamboende från hennes civilstånd. Fredriks boende med en annan vuxen och hustrun på en annan adress är ett uttryckligt gemensamt fiktionsval för att passa hans tilldelade hushållsställning. Det är inte en observerad privat omständighet. De exakta ändringarna visas för respektive person.</p>',
             '<p>Ingen produktionsstandard ändras automatiskt av detta prov. Ett eventuellt nästa steg kräver läsning av hela livsunderlag och porträtt, bevarade källbetydelser och senare bredare prövning. Fyra återanvända utvecklingspersoner visar inte hela Sveriges variation.</p>',
             '<p>Den bredare produktionsplanen omfattar källbundna biografiska komponenter med rätt population och tidsperiod, dokumenterade osäkra samband, en billig trovärdighetsklassificering, slumpmässigt urval av berättelsestoff med större synlighet för ovanliga tilldelningar, svensk skrivhandledning och granskning av färdiga porträtt. För status, kvarstående brister och villkor för en ny version: ', link(ROOT / 'docs/RICH_PERSONAS_POR.md', output, 'hela planen och dess avstämningar'), '.</p>',
             '<div class="sources">', link(run / 'manifest.json', output, 'Körningskontrakt'), link(run / 'prompts.json', output, 'Exakta systempromptar'),
             link(run / 'reconciliation.json', output, 'Gemensamma justeringar'), link(run / 'context_budget.json', output, 'Kontext och leverantörens tokenantal'), '</div></section>',
             '<section class="card" id="evaluation"><h2>Redaktionell läsning</h2>']
    if editorial:
        parts += ['<p>Följande läsprotokoll är tillförda efter granskning och knutna till sparade källfiler. De återges separat från teknisk validering. Slutsatserna kommer inte från en automatisk poängsättning.</p>']
        if isinstance(editorial[0][1].get('summary'), str):
            parts += ['<p class="notice">', esc(editorial[0][1]['summary']), '</p>']
        for path, data in editorial:
            parts += ['<details><summary>', esc(path.name), '</summary>', reading_html(data),
                      '<p>', link(path, output, 'Hela läsprotokollet med citat och källhashar'), '</p></details>']
    else:
        parts += ['<p>Ingen redaktionell slutsats har ännu lagts till. Antal färdiga fält, textlängd och tokenåtgång är inte kvalitetsbetyg.</p>']
    parts += ['</section><nav class="nav">', ''.join('<a data-jump-person href="#' + c['id'] + '">' + esc(c['row']['base']['name']) + '</a>' for c in cases),
              '</nav><div class="controls"><label>Person<select id="person-filter"><option value="all">Alla fyra</option>',
              ''.join('<option value="' + c['id'] + '">' + esc(c['row']['base']['name']) + '</option>' for c in cases),
              '</select></label><label>Visa<select id="view"><option value="compare">Båda armarna</option><option value="notes">A · Anteckningar</option><option value="account">B · Sammanhängande</option></select></label>',
              '<label>Textfält<select id="field-filter"><option value="all">Alla fält</option><option value="life">Livsunderlag</option>',
              ''.join('<option value="' + f + '">' + esc(label) + '</option>' for f, label in FIELDS.items()),
              '<option value="lists">Kunskaper och intressen</option></select></label><span id="visible-count" class="muted"></span></div>']
    for case in cases:
        ident, base = case['id'], case['row']['base']
        parts += ['<article class="person" id="', ident, '" data-person-id="', ident, '"><h2>', esc(base['name']),
                  '</h2><p class="muted">', esc(base['age']), ' år · ', esc(base['kommun']), '</p>', common_html(case, run, output),
                  '<section class="field" data-field="life"><h3>Hela det nya livsunderlaget</h3>',
                  paired({arm: '<p class="status-line">' + esc(cells[(arm, ident)]['status']) + '</p>' + material_html(cells[(arm, ident)], arm) for arm in ARMS}), '</section>']
        for field, label in FIELDS.items():
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>', paired({arm:
                '<div class="text" data-final-field="' + field + '">' + esc(cells[(arm, ident)]['profile']['texts'][field]) + '</div>'
                if cells[(arm, ident)]['profile'] else '<p class="muted">Ingen färdig sluttext finns.</p>' for arm in ARMS}), '</section>']
        parts += ['<section class="field" data-field="lists"><h3>Kunskaper och intressen</h3>', paired({arm:
            ''.join('<h4>' + esc(label) + '</h4><ul data-list="' + field + '">' + ''.join('<li>' + esc(item) + '</li>' for item in cells[(arm, ident)]['profile'][field]) + '</ul>' for field, label in LISTS.items())
            if cells[(arm, ident)]['profile'] else '<p class="muted">Inga färdiga listor finns.</p>' for arm in ARMS}), '</section>',
            '<details><summary>Kvitton, indatamaterial och eventuella fel</summary>']
        for arm in ARMS:
            cell = cells[(arm, ident)]; folder = run / 'arms' / arm / 'stages' / ident
            parts += ['<h4>', LABELS[arm], '</h4><div class="sources">']
            for stage in STAGES:
                for suffix, label in (('.payload.json', 'indata'), ('.attempt1.json', 'mottaget svar'), ('.json', 'validerat resultat')):
                    path = folder / (stage + suffix)
                    if path.exists(): parts += [link(path, output, STAGES[stage] + ' · ' + label)]
            parts += ['</div>']
            if cell['failure']: parts += [pre(cell['failure'])]
            if cell['profile'] is None and 'prose' in cell['receipts']:
                parts += ['<details><summary>Hela mottagna skrivsvaret · inte godkänt</summary><pre>', esc(cell['receipts']['prose']['receipt'].get('text', '')), '</pre></details>']
        parts += ['</details><p class="source-id">', ident, '</p></article>']
    parts += ['<section class="card" id="usage"><h2>Mottagna svar och tokenåtgång</h2><div class="table-wrap"><table><thead><tr><th>Arm</th><th>Steg</th><th>Svar</th><th>Indata</th><th>Utdata</th><th>Totalt</th></tr></thead><tbody>']
    for arm in ARMS:
        for stage, values in usage[arm].items():
            parts += ['<tr><th scope="row">', LABELS[arm], '</th><td>', STAGES[stage], '</td>',
                      ''.join('<td>' + str(values[k]) + '</td>' for k in ('responses', 'prompt_tokens', 'completion_tokens', 'total_tokens')), '</tr>']
    missing = sum(v['responses_without_complete_usage'] for u in usage.values() for v in u.values())
    transport = sum(v['recorded_transport_errors'] for u in usage.values() for v in u.values())
    parts += ['</tbody></table></div><p>Alla mottagna svar i de två nya armarna räknas, även underkända svar. Historiska källkvitton räknas inte igen. ',
              str(missing), ' svar saknar fullständig tokenredovisning; ', str(transport), ' transportfel finns noterade i mottagna kvitton. Anrop utan mottaget kvitto har okänd tokenåtgång.</p>',
              '<p>', link(run / 'summary.json', output, 'Full körningsstatus och sammanräkning'), '</p></section>',
              '<footer>Fiktiva personer · forskningsmaterial. ', link(output.with_suffix('.manifest.json'), output, 'Visningskvitto och källhashar'),
              '</footer></main><script>', SCRIPT, '</script></body></html>']
    # Renderer imports are part of this view, not a change to frozen generation.
    for name in ('continuous_life_run.py', 'broad_styleguide_report.py', 'gemma_styleguide_report.py', 'writer_structure_report.py'):
        bind(Path(__file__).with_name(name), bindings)
    bind(ROOT / 'docs/RICH_PERSONAS_POR.md', bindings)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(''.join(parts), encoding='utf-8')
    report_manifest = {'renderer_sha256': sha(Path(__file__)), 'source_hashes': bindings,
        'report_sha256': sha(output), 'case_ids': [c['id'] for c in cases], 'arms': list(ARMS),
        'counts': {arm: {'complete_profiles': sum(cells[(arm,c['id'])]['profile'] is not None for c in cases),
                        'accepted_lives': sum(cells[(arm,c['id'])]['life'] is not None for c in cases)} for arm in ARMS},
        'new_usage_by_arm_stage': usage, 'editorial_readings': [str(path) for path, _ in editorial],
        'scope': 'Faithful display and lineage validation. No model calls, prose edits or automatic literary/population judgment.'}
    output.with_suffix('.manifest.json').write_text(json.dumps(report_manifest, ensure_ascii=False, indent=2)+'\n')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--reading', type=Path, action='append', default=[])
    args = parser.parse_args()
    print(render(args.run, args.output, args.reading))
