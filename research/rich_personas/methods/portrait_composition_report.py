"""Read-only paired viewer for the three-person, four-arm composition probe.

Render all declared cells, including pending/failed ones. Complete portraits must
match their frozen requests, accepted responses and production normalization.
No inference, editorial repair or production-source mutation is performed.
"""
import argparse
import json
from pathlib import Path

from broad_styleguide_report import (CSS, EXTRA_CSS, FIELDS, LISTS, check_profile,
                                    esc, load_profiles, local_link, read, sha,
                                    strict_result)
from canonical_brief_report import usage
from portrait_composition_run import (ARMS, FIELD_MAP, PLAN, ROOT, digest,
                                      frozen_inputs, profile_for, require,
                                      verify_receipt)

LABELS = {
    'control': 'Ny kontroll · stilguide v1',
    'reuse_permission': 'Tillåtet att utveckla samma stoff',
    'overview_last': 'Porträtt skrivs sist',
    'combined': 'Samma stoff + Porträtt sist',
}
HELPERS = ('broad_styleguide_report.py', 'gemma_styleguide_report.py',
           'canonical_brief_report.py', 'portrait_composition_run.py',
           'writer_brief_run.py', 'writer_demonstration_run.py')
EXTRA = """
pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}
.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse}
th,td{text-align:left;vertical-align:top;padding:9px;border-bottom:1px solid #d4dbd2}
details{margin:16px 0}.bio-text{white-space:pre-wrap}.status-grid{font-size:13px}
.status-grid td{min-width:130px}.source-id{overflow-wrap:anywhere}
.versions .version ul{padding-left:20px}.version-status{font-size:13px;color:#566960}
@media print{.version[hidden]{display:none!important}}
"""
SCRIPT = """
(() => {
  const arm = document.getElementById('arm-filter');
  const person = document.getElementById('person-filter');
  const field = document.getElementById('field-filter');
  function apply() {
    let people = 0, fields = 0;
    document.body.dataset.arm = arm.value;
    document.querySelectorAll('.version.new').forEach(el => {
      el.hidden = el.dataset.arm !== arm.value;
    });
    document.querySelectorAll('article.person').forEach(article => {
      article.hidden = person.value !== 'all' && article.dataset.personId !== person.value;
      if (!article.hidden) people++;
      article.querySelectorAll('.field').forEach(section => {
        section.hidden = field.value !== 'all' && section.dataset.field !== field.value;
        if (!article.hidden && !section.hidden) fields++;
      });
    });
    document.getElementById('visible-count').textContent = `${people} personer · ${fields} textfält · kontroll och en variant`;
  }
  [arm, person, field].forEach(control => control.addEventListener('change', apply));
  apply();
})();
"""


def bind(path, bindings):
    path = Path(path).resolve()
    bindings[str(path)] = sha(path)


def verify_reading(path, run, bindings):
    reading = read(path)
    hashes = reading.get('profiles_jsonl_sha256', {})
    require(isinstance(hashes, dict), 'Reading profile bindings must name the arms')
    for arm, expected in hashes.items():
        require(arm in ARMS, 'Reading names an unknown arm')
        source = run / 'arms' / arm / 'profiles.jsonl'
        require(sha(source) == expected, 'Reading refers to different profiles: ' + arm)
        bind(source, bindings)
    for source in reading.get('source_bindings', {}).values():
        path_source = Path(source['path'])
        if not path_source.is_absolute():
            path_source = ROOT / path_source
        require(sha(path_source) == source['sha256'], 'Reading source changed: ' + str(path_source))
        bind(path_source, bindings)
    bind(path, bindings)
    return reading


def load(run):
    run = Path(run).resolve()
    parent, cases, manifests = frozen_inputs(run)
    ids = {case['id'] for case in cases}
    require(dict(FIELDS) == {value: key for key, value in FIELD_MAP.items()}, 'Public field mapping differs')
    bindings, cells, totals = {}, {}, {}
    for relative in parent['source_input_hashes']:
        bind(run / 'source_snapshot' / relative, bindings)
    for path in (run / 'code_snapshot').rglob('*'):
        if path.is_file():
            bind(path, bindings)
    for name in ('manifest.json', 'cases.json', 'prompts.json', 'sampled.json', 'registry.json',
                 'input_audit.json', 'input_receipt_usage_audit.json', 'context_budget.json',
                 'summary.json', 'failure_events.jsonl'):
        if (run / name).exists():
            bind(run / name, bindings)
    for arm in ARMS:
        folder, manifest = run / 'arms' / arm, manifests[arm]
        indexed = load_profiles(folder / 'profiles.jsonl')
        require(set(indexed) <= ids, 'Unexpected person in output index: ' + arm)
        failures_path = folder / 'failures.json'
        failures_list = read(failures_path) if failures_path.exists() else []
        failures = {item['id']: item for item in failures_list}
        require(len(failures) == len(failures_list) and set(failures) <= ids, 'Invalid failure identities')
        receipts = sorted((folder / 'stages').glob('*/prose.attempt*.json'))
        require(all(path.parent.name in ids and path.name == 'prose.attempt1.json' for path in receipts),
                'Unexpected writer response or additional attempt')
        totals[arm] = usage(receipts)
        for path in folder.rglob('*.json*'):
            if path.is_file():
                bind(path, bindings)
        require({path.stem for path in (folder / 'profiles').glob('*.json')} <= ids,
                'Unexpected individual profile')
        for case in cases:
            ident = case['id']
            stage = folder / 'stages' / ident
            profile_path = folder / 'profiles' / (ident + '.json')
            receipt_path = stage / 'prose.attempt1.json'
            cell = {'profile': None, 'state': 'pending', 'failure': failures.get(ident),
                    'raw_order': None, 'order_adhered': None, 'receipt_path': None,
                    'finish_reason': None, 'usage': None}
            if receipt_path.exists():
                envelope = read(receipt_path)
                receipt = envelope['receipt']
                expected_request = {'model': parent['model'], 'messages': [
                    {'role': 'system', 'content': read(folder / 'prompts.json')['writer']},
                    {'role': 'user', 'content': case['source_user_content']}],
                    'temperature': parent['temperature'], 'max_tokens': parent['max_tokens'], 'stream': False}
                require(digest(receipt['request']) == digest(expected_request) and 'reused_from' not in envelope,
                        'Received request differs from the frozen fresh arm: ' + arm + '/' + ident)
                choices = receipt.get('response', {}).get('choices', [])
                cell.update(receipt_path=receipt_path, usage=receipt.get('usage'),
                            finish_reason=choices[0].get('finish_reason') if choices else None)
                try:
                    raw = strict_result(receipt['text'])
                    if isinstance(raw, dict) and isinstance(raw.get('texter'), dict):
                        cell['raw_order'] = list(raw['texter'])
                        cell['order_adhered'] = cell['raw_order'] == manifest['expected_raw_field_order']
                except (KeyError, TypeError, ValueError):
                    pass  # A failed/partial response remains visible as such.
            if profile_path.exists():
                require(ident not in failures, 'Completed profile conflicts with a terminal failure')
                raw, _ = verify_receipt(case, folder, manifest)
                profile = read(profile_path)
                require(digest(profile) == digest(profile_for(case, raw, folder, manifest)),
                        'Profile differs from frozen source/accepted response: ' + arm + '/' + ident)
                check_profile(profile, ident)
                require(cell['raw_order'] == list(raw['texter']), 'Raw/stage field order differs')
                cell.update(profile=profile, state='complete')
            elif ident in failures:
                cell['state'] = 'failed'
            elif receipt_path.exists() or (stage / 'dispatch.json').exists():
                cell['state'] = 'unfinished'
            if ident in indexed:
                require(cell['profile'] is not None and digest(indexed[ident]) == digest(cell['profile']),
                        'Aggregate output differs from verified individual profile')
            cells[(arm, ident)] = cell
    outcome_path = run / 'editorial_reading.json'
    outcome = verify_reading(outcome_path, run, bindings) if outcome_path.exists() else {}
    return run, parent, cases, cells, totals, bindings, outcome


def status(cell):
    return {'complete': 'Färdig', 'failed': 'Sparat fel', 'unfinished': 'Påbörjad, inget färdigt porträtt',
            'pending': 'Väntar på svar'}[cell['state']]


def versions(cells, ident, field=None, list_key=None):
    parts = ['<div class="versions">']
    for arm in ARMS:
        cell = cells[(arm, ident)]
        profile = cell['profile']
        classes = 'prior' if arm == 'control' else 'new'
        hidden = ' hidden' if arm not in ('control', 'reuse_permission') else ''
        parts += ['<div class="version ', classes, '" data-arm="', arm, '"', hidden, '>',
                  '<div class="version-label">', esc(LABELS[arm]), '</div>']
        if profile is None:
            parts += ['<p class="version-status">', esc(status(cell)), '.</p>']
        elif field:
            parts += ['<p class="bio-text">', esc(profile['texts'][field]), '</p>']
        else:
            parts += ['<ul class="bio-list">']
            for item in profile[list_key]:
                parts += ['<li>', esc(item), '</li>']
            parts += ['</ul>']
        parts += ['</div>']
    return ''.join(parts + ['</div>'])


def render(run):
    run, parent, cases, cells, totals, bindings, outcome = load(run)
    output = run / 'report.html'
    counts = {arm: {state: sum(cells[(arm, c['id'])]['state'] == state for c in cases)
                   for state in ('complete', 'failed', 'unfinished', 'pending')} for arm in ARMS}
    parts = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Hur porträttet sätts samman · Swedish Personas</title><style>', CSS, EXTRA_CSS, EXTRA,
             '</style></head><body data-view="compare" data-arm="reuse_permission"><main><header>',
             '<p class="eyebrow">Swedish Personas · avgränsat skrivförsök</p><h1>Hur porträttet sätts samman</h1>',
             '<p>Tre oförändrade liv, fyra nya skrivningar per person. Till vänster visas den nya kontrollen med stilguide v1; till höger väljer du en av tre varianter. Alla elva fält och båda listorna återges ordagrant i vanlig visningsordning.</p>',
             '<p class="status">', str(sum(v['complete'] for v in counts.values())), ' av 12 färdiga · ',
             str(sum(v['failed'] for v in counts.values())), ' med sparat fel</p>',
             '<p class="source-id">', esc(parent['model']), ' · temperatur 0,7 · 8 192 token svarstak i alla versioner</p></header>',
             '<section id="outcome"><h2>Resultat och beslut</h2><p>',
             esc(outcome.get('summary', 'Läsbedömningen är ännu inte färdig. Inget påstående om förbättrad prosa görs.')), '</p>']
    if outcome.get('decision'):
        decision = outcome['decision']
        parts += ['<p>', esc(decision if isinstance(decision, str) else json.dumps(decision, ensure_ascii=False)), '</p>']
    if outcome.get('case_results'):
        parts += ['<div class="table-wrap"><table><thead><tr><th>Person</th><th>Helhetsläsning</th></tr></thead><tbody>']
        for item in outcome['case_results']:
            parts += ['<tr><th scope="row">', esc(item['name']), '</th><td>', esc(item['assessment']), '</td></tr>']
        parts += ['</tbody></table></div>']
    if outcome.get('review_correction'):
        parts += ['<p class="notice">', esc(outcome['review_correction']), '</p>']
    parts += ['<p class="notice">Tekniska kontroller visar att texterna hör till rätt underlag och svar, inte att prosan håller hög kvalitet. Läsbedömningen görs av Codex under utvecklingen; den är inget extra modellbedömningssteg i produktionspipelinen.</p></section>',
              '<section id="method"><h2>Vad som ändras</h2><p>Försöket prövar två kompositionsval: att uttryckligen tillåta Porträtt att utveckla stoff som också finns i andra fält, och att skriva Porträtt sist. Den kombinerade varianten gör båda. Ordningstestet ändrar både JSON-mallens ordning och en kort instruktion om skrivordning.</p>',
              '<p>Personunderlagets exakta användarmeddelande, statistik, relationer, livshistoria, vardagsanteckningar, prioriteringar, bakgrundsingång och arbetsprofil är samma i alla fyra versionerna. Inga liv skapas på nytt och inga kvalitetsdomare, omskrivningsanrop eller formatomtag tillkommer. Produktionens standard ändras inte.</p>',
              '<p>Alla tolv planerade svar finns kvar i redovisningen, även vid fel eller avbrott. Historiska kvitton är enbart underlag. Detta är tre avsiktligt valda utvecklingspersoner, inte ett befolkningsprov; äldre och kvinnor saknas. Ett stokastiskt svar per ruta ger inga säkra effektmått.</p>',
              '<p>En variant är värd att pröva vidare först om hela porträttet förbättras för minst två av tre personer utan betydande förlust av personens särdrag eller nya allvarliga faktaförskjutningar hos den tredje. Vi väljer inte den snyggaste enskilda biografin från varje variant. Varma och händelsefattiga liv är välkomna; fler scener eller mer motgång är inga kvalitetskrav.</p>',
              '<div class="evidence-links">']
    for path, label in [(run / 'manifest.json', 'Försöksmanifest'), (run / 'input_audit.json', 'Indatakontroll'),
                        (run / 'input_receipt_usage_audit.json', 'Fullständig kontroll av indata, svar och tokenåtgång'),
                        (run / 'context_budget.json', 'Tokenutrymme och förkontroll'),
                        (run / 'prompts.json', 'Exakta systeminstruktioner'),
                        (run / 'editorial_reading.json', 'Samlad läsbedömning'),
                        (run / 'code_snapshot' / PLAN.relative_to(ROOT), 'Fryst förhandsplan')]:
        if path.exists():
            parts += ['<a href="', local_link(path, output), '">', esc(label), '</a>']
    for label, source in outcome.get('source_bindings', {}).items():
        source_path = Path(source['path'])
        if not source_path.is_absolute():
            source_path = ROOT / source_path
        parts += ['<a href="', local_link(source_path, output), '">', esc(label), '</a>']
    parts += ['</div></section>']
    if outcome.get('pipeline_changes'):
        parts += ['<section><h2>Konsekvenser för produktionspipelinen</h2>']
        for paragraph in outcome['pipeline_changes']:
            parts += ['<p>', esc(paragraph), '</p>']
        parts += ['</section>']
    parts += ['<div class="controls"><label>Variant till höger<select id="arm-filter">']
    for arm in ARMS[1:]:
        parts += ['<option value="', arm, '">', esc(LABELS[arm]), '</option>']
    parts += ['</select></label><label>Person<select id="person-filter"><option value="all">Alla tre</option>']
    for case in cases:
        parts += ['<option value="', case['id'], '">', esc(case['base']['name']), '</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for field, label in FIELDS.items():
        parts += ['<option value="', esc(field), '">', esc(label), '</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count" aria-live="polite"></span></div>']
    for case in cases:
        ident, base = case['id'], case['base']
        parts += ['<article class="person" id="', ident, '" data-person-id="', ident, '"><h2>', esc(base['name']),
                  ' <span class="inline-count">', str(base['age']), ' år · ', esc(base['kommun']), '</span></h2>',
                  '<div class="table-wrap status-grid"><table><caption>Status för samtliga fyra svar</caption><thead><tr>']
        for arm in ARMS:
            parts += ['<th scope="col">', esc(LABELS[arm]), '</th>']
        parts += ['</tr></thead><tbody><tr>']
        for arm in ARMS:
            cell = cells[(arm, ident)]
            parts += ['<td data-cell-status="', arm, '">', esc(status(cell)), '</td>']
        parts += ['</tr></tbody></table></div><div class="fields">']
        for field, label in FIELDS.items():
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>',
                      versions(cells, ident, field=field), '</section>']
        parts += ['</div><details class="lists"><summary>Kunskaper och intressen — båda listorna</summary>']
        for key, label in LISTS.items():
            parts += ['<section data-list="', key, '"><h3>', esc(label), '</h3>',
                      versions(cells, ident, list_key=key), '</section>']
        parts += ['</details><details><summary>Faktisk skrivordning, kvitton och eventuella fel</summary>',
                  '<p>Visningen ovan följer alltid den vanliga fältordningen. Ordningen nedan kommer från mottagen JSON; avvikelse ger inget nytt anrop.</p>']
        for arm in ARMS:
            cell = cells[(arm, ident)]
            parts += ['<h3>', esc(LABELS[arm]), '</h3><p>', esc(status(cell)), '. ']
            if cell['raw_order'] is not None:
                parts += ['Ordningen följs: ', 'ja' if cell['order_adhered'] else 'nej', '.</p><p>',
                          esc(' → '.join(cell['raw_order'])), '</p>']
            else:
                parts += ['Ingen fullständigt läsbar fältordning.</p>']
            if cell['receipt_path']:
                parts += ['<p><a href="', local_link(cell['receipt_path'], output), '">Sparat leverantörssvar</a> · avslut: ',
                          esc(cell['finish_reason'] or 'okänt'), '</p>']
            if cell['failure']:
                parts += ['<pre>', esc(json.dumps(cell['failure'], ensure_ascii=False, indent=2)), '</pre>']
        parts += ['</details><p class="source-id">', ident, '</p></article>']
    parts += ['<section id="usage"><h2>Mottagna skrivsvar och tokenåtgång</h2><div class="table-wrap"><table><thead><tr>',
              '<th>Version</th><th>Färdiga</th><th>Svar</th><th>Indata</th><th>Utdata</th><th>Totalt</th><th>Följer ordning</th>',
              '</tr></thead><tbody>']
    for arm in ARMS:
        order_n = sum(cells[(arm, c['id'])]['order_adhered'] is True for c in cases)
        order_known = sum(cells[(arm, c['id'])]['raw_order'] is not None for c in cases)
        parts += ['<tr data-usage-arm="', arm, '"><th scope="row">', esc(LABELS[arm]), '</th><td>',
                  str(counts[arm]['complete']), '/3</td>']
        for key in ('responses', 'prompt_tokens', 'completion_tokens', 'total_tokens'):
            parts += ['<td>', str(totals[arm][key]), '</td>']
        parts += ['<td>', str(order_n), '/', str(order_known), '</td></tr>']
    missing_usage = sum(v['responses_without_complete_usage'] for v in totals.values())
    parts += ['</tbody></table></div><p>Alla mottagna svar räknas, även underkända eller avbrutna svar med kvitto. ',
              str(missing_usage), ' svar saknar fullständig tokenredovisning. Historiska underlag och anrop utan mottaget leverantörskvitto ingår inte. Färdigställande och ordningsföljd mäter inte prosakvalitet.</p></section>']
    for name in HELPERS:
        bind(Path(__file__).with_name(name), bindings)
    report_manifest = {'source_hashes': bindings, 'renderer_sha256': sha(Path(__file__)),
        'renderer_path': str(Path(__file__).resolve()), 'cohort_ids': [c['id'] for c in cases],
        'arms': list(ARMS), 'cell_counts': counts, 'new_writer_usage': totals,
        'actual_orders': {arm: {c['id']: cells[(arm, c['id'])]['raw_order'] for c in cases} for arm in ARMS},
        'scope': 'Fresh four-arm writer-only development probe. Immutable text; no production acceptance or population claim.'}
    parts += ['<footer><a href="report.manifest.json">Visningskvitto och källhashar</a> · Fiktiva personer och utvecklingsmaterial.</footer>',
              '</main><script>', SCRIPT, '</script></body></html>']
    output.write_text(''.join(parts), encoding='utf-8')
    report_manifest['report_sha256'] = sha(output)
    (run / 'report.manifest.json').write_text(json.dumps(report_manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    print(render(parser.parse_args().run))
