"""Compare six fixed recipe 0.19 profiles with optional interactions in 0.20.

Life and writer responses are new; classifier/work receipts are historical.
All fields remain untouched, without causal attribution or quality scoring.
"""
import argparse
import json
from pathlib import Path
import sys

from broad_styleguide_report import (CSS, EXTRA_CSS, FIELDS, LISTS, SCRIPT,
                                    check_profile, digest, esc, local_link,
                                    normalized, read, sha, versions)

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_export as export
from rich_practices import choose_practices


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(run):
    run = Path(run).resolve()
    bindings = {}

    def bind(path, expected=None):
        path = Path(path).resolve()
        value = sha(path)
        require(expected is None or value == expected, 'Source hash differs: ' + str(path))
        bindings[str(path)] = value
        return read(path) if path.suffix == '.json' else None

    protocol = bind(run / 'protocol.json')
    for name, value in protocol['input_hashes'].items():
        bind(run / name, value)
    for name, value in protocol['reference_sha256'].items():
        bind(ROOT / name, value)
    methods = Path(__file__).parent
    bind(methods / 'INTERACTION20_EXPERIMENT_2026-11-29.md', protocol['plan_sha256'])
    manifest, sampled = read(run / 'manifest.json'), read(run / 'sampled.json')
    require(manifest['recipe'] == 'rich-swedish-development-0.20', 'Wrong recipe')
    require(manifest['cohort_role'] == 'development', 'Expected a development cohort')
    require(Path(manifest['reuse_run']).resolve() == (ROOT / 'artifacts/rich/gemma_practice19_check').resolve(),
            'Wrong replay source')
    require(manifest['fresh_inference'] is False, 'Historical responses must be declared')
    cases = protocol['cases']
    historical_samples = {row['id']: row for row in read(ROOT / 'artifacts/rich/gemma_practice19_check/sampled.json')}
    ids = [case['id'] for case in cases]
    require(len(ids) == 6 and len(set(ids)) == 6, 'Expected all six distinct declared people')
    require(ids == protocol['ids'] == [row['id'] for row in sampled], 'Cohort order differs')
    library = export._practice_library(run, manifest)
    failures_path = run / 'failures.json'
    failures = bind(failures_path) if failures_path.exists() else []
    failed = {row['id']: row for row in failures}
    terminal = (run / 'summary.json').exists()
    if terminal:
        bind(run / 'summary.json')
    profiles = {}
    if (run / 'profiles.jsonl').exists():
        bind(run / 'profiles.jsonl')
        rows = [json.loads(line) for line in (run / 'profiles.jsonl').read_text().splitlines() if line.strip()]
        profiles = {row['id']: row for row in rows}
        require(len(rows) == len(profiles) and set(profiles) <= set(ids), 'Unexpected or repeated profile')
    pairs = []
    for case, row in zip(cases, sampled):
        ident = case['id']
        historical_row = historical_samples[ident]
        require(digest({k: v for k, v in row.items() if k != 'recipe'}) ==
                digest({k: v for k, v in historical_row.items() if k != 'recipe'}),
                'Sampled row differs beyond declared top-level recipe change: ' + ident)
        prior_path = ROOT / case['baseline_profile']
        require(case['baseline_profile'] in protocol['reference_sha256'], 'Unbound baseline: ' + ident)
        prior = read(prior_path)
        require(prior['id'] == ident, 'Baseline identity differs')
        check_profile(prior, ident)
        current_path = run / 'profiles' / (ident + '.json')
        current = bind(current_path) if current_path.exists() else None
        if current:
            require(current['id'] == ident, 'New profile identity differs')
            check_profile(current, ident)
            if terminal:
                require(digest(current) == digest(profiles.get(ident)), 'Final JSONL differs: ' + ident)
            raw, _ = export._stage(run, ident, 'prose', manifest)
            require(digest(normalized(raw)) == digest({key: current[key] for key in ('texts', *LISTS)}),
                    'Displayed profile differs from saved writer output: ' + ident)
        elif terminal:
            require(ident in failed, 'Terminal case has neither profile nor failure: ' + ident)
        folder = run / 'stages' / ident
        actual_path = folder / 'practice_selection.json'
        actual = bind(actual_path) if actual_path.exists() else None
        if actual:
            candidates = bind(folder / 'candidates.json')
            expected = choose_practices(row['base'], candidates['edited'], ident,
                                        manifest['narrative_seed'], library, interactions=True)
            require(digest(actual) == digest(expected), 'Post-editor practice plan differs: ' + ident)
            require(actual['status'] == prior['practice_selection']['status'] and
                    [card['id'] for card in actual['selected']] ==
                    [card['id'] for card in prior['practice_selection']['selected']],
                    'Card selection changed from historical comparison: ' + ident)
            if current:
                require(digest(current['practice_selection']) == digest(actual), 'Profile practice plan differs')
        for path in sorted(folder.glob('*.json')):
            bind(path)
        prior_manifest = bind(prior_path.parents[1] / 'manifest.json')
        pairs.append({'case': case, 'prior': prior, 'current': current, 'actual': actual,
                      'prior_recipe': prior_manifest['recipe'], 'failure': failed.get(ident),
                      'preflight_equal': digest(actual) == digest(case['plan']) if actual else None})
    for name in ('execution_audit.json', 'export_validation.json'):
        if (run / name).exists():
            bind(run / name)
    return run, protocol, manifest, pairs, bindings, terminal


def render(run, output=None):
    run, protocol, manifest, pairs, bindings, terminal = load(run)
    output = Path(output).resolve() if output else run / 'comparison.html'
    completed = sum(pair['current'] is not None for pair in pairs)
    failed = sum(pair['current'] is None and pair['failure'] is not None for pair in pairs)
    pending = len(pairs) - completed - failed
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Vardagliga samspel · sex porträtt</title><style>', CSS, EXTRA_CSS,
             'pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.source-id{overflow-wrap:anywhere}details{margin:16px 0}',
             '</style><body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · utvecklingsprov</p>',
             '<h1>Frivilliga samspel i livsunderlaget</h1><p>Sex personer jämförs med de historiska personposter som valdes före körningen. Alla elva textfält och båda listorna återges ordagrant. Den nya körningen använder den ursprungliga svenska stilguiden v1 och samma Gemma-modell.</p>',
             '<p class="notice">Detta är ingen kontrollerad effektmätning: jämförelsetexterna kommer från körningen 0.19. Klassificering och arbetsprofiler återanvänds genom exakt matchande sparade anrop, medan livsunderlag och färdiga texter genereras på nytt. Skillnader kan därför inte tillskrivas samspelsförslagen ensamma. Urvalet är ett utvecklingsprov, inte ett representativt befolkningsurval.</p>',
             '<p class="status">', str(completed), ' av 6 färdiga · ', str(failed), ' med sparat fel · ', str(pending), ' utan slutresultat</p></header>',
             '<section><h2>Vad ändrades i processen?</h2><p>Samma frysta bibliotek och samma korturval som i 0.19 används. Korten kan nu också innehålla ett uttryckligen fiktivt förslag till vardagligt samspel: något en person kan säga eller göra tillsammans med någon annan. Förslagen läggs bara till före livsgenereringen; inget extra modellsteg tillkommer. Skribentens stilguide är oförändrad.</p>',
             '<p>Korten är frivilliga möjligheter till fiktiv utveckling, inte nya personfakta. Att ett kort skickats betyder inte att dess detaljer används. Urvalet kan också ge noll kort: antingen saknas en passande aktivitet eller så väljer slumpningen att avstå. Sannolikheten att avstå är en redaktionell inställning, inte en befolkningssiffra.</p>',
             '<p>Nedan visas det faktiska urvalet efter klassificering och eventuell redigering, separat från förhandsurvalet. En person utan kort är fortfarande en ny generering och är ingen matchad kontroll.</p>',
             '<div class="evidence-links"><a href="', local_link(run / 'protocol.json', output), '">Fryst protokoll och exakt jämförelsepost per person</a>',
             '<a href="', local_link(run / 'inputs/practice_library.json', output), '">Fryst bibliotek</a></div></section>',
             '<div class="controls"><label>Vy<select id="view"><option value="compare">Jämför sida vid sida</option><option value="new">Ny körning 0.20</option><option value="prior">Historiska jämförelsetexter</option></select></label>',
             '<label>Person<select id="person-filter"><option value="all">Alla sex personer</option>']
    for pair in pairs:
        case = pair['case']
        parts += ['<option value="', esc(case['id']), '">', esc(case['name']), '</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for key, label in FIELDS.items():
        parts += ['<option value="', key, '">', esc(label), '</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count"></span></div>']
    for pair in pairs:
        case, current, actual = pair['case'], pair['current'], pair['actual']
        ident = case['id']
        label = 'Historisk jämförelse · ' + pair['prior_recipe'].rsplit('-', 1)[-1]
        parts += ['<article class="person" id="', esc(ident), '" data-person-id="', esc(ident), '"><h2>',
                  esc(case['name']), ' <span class="inline-count">', str(case['age']), ' år</span></h2>']
        if not current:
            parts += ['<p class="notice">', 'Sparat fel; ingen färdig ny biografi.' if pair['failure'] else 'Ingen färdig ny biografi finns ännu.', ' Personen är kvar i redovisningen.</p>']
        if actual:
            selected = actual['selected']
            parts += ['<p><strong>Faktiskt korturval:</strong> ', str(len(selected)), ' kort · ', esc(actual['status']),
                      '. Förhandsurvalet ', 'är oförändrat.' if pair['preflight_equal'] else 'skiljer sig från det faktiska urvalet; båda finns nedan.', '</p>',
                      '<details><summary>Faktiskt urval och förhandsurval — med ursprung</summary><pre>',
                      esc(json.dumps({'actual_post_editor_selection': actual, 'preflight_selection': case['plan']}, ensure_ascii=False, indent=2)), '</pre></details>']
        else:
            parts += ['<p>Inget faktiskt korturval har sparats ännu; förhandsurvalet räknas inte som genomfört.</p>']
        if pair['failure']:
            parts += ['<details><summary>Sparat fel</summary><pre>', esc(json.dumps(pair['failure'], ensure_ascii=False, indent=2)), '</pre></details>']
        for field, name in FIELDS.items():
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(name), '</h3>',
                      versions(pair['prior'], current, field=field, baseline_label=label), '</section>']
        parts += ['<details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key, name in LISTS.items():
            parts += ['<h3>', esc(name), '</h3>', versions(pair['prior'], current, list_key=key, baseline_label=label)]
        parts += ['</details><div class="evidence-links"><a href="', local_link(ROOT / case['baseline_profile'], output), '">Exakt historisk personpost</a>']
        if current:
            parts += ['<a href="', local_link(run / 'profiles' / (ident + '.json'), output), '">Ny komplett personpost</a>']
        parts += ['</div><p class="source-id">', esc(ident), '</p></article>']
    parts += ['<section><h2>Kontroller och läsbedömning</h2><p>Rapporten verifierar frysta jämförelseposter, faktiska korturval och att visade texter är oförändrade modellsvar. Dessa kontroller bedömer inte prosans kvalitet eller alla påståendens rimlighet.</p>']
    usage = None
    if (run / 'execution_audit.json').exists():
        audit = read(run / 'execution_audit.json')
        require(audit['source_sha256']['profiles.jsonl'] == sha(run / 'profiles.jsonl'), 'Audit binds other profiles')
        usage = {'new': audit['usage'], 'historical_replay': audit['replayed_usage']}
        parts += ['<h3>Nya och återanvända svar</h3><p>Nya svar: ', str(usage['new']['received_responses']),
                  ' · ', str(usage['new']['total_tokens']), ' token. Historiska kvitton som återanvänts: ',
                  str(usage['historical_replay']['replayed_receipts']), ' · ',
                  str(usage['historical_replay']['total_tokens']),
                  ' token i de ursprungliga anropen. De historiska tokenen är inte ny inferens eller ny förbrukning. Eventuella formatomtag ingår i de nya svaren.</p>']
    for name, label in [('execution_audit.json', 'Körningskontroll och faktisk tokenåtgång'),
                        ('export_validation.json', 'Kontroll av exporterade fält och arkiv'),
                        ('report.html', 'Samlad rapport och eventuell läsbedömning')]:
        if (run / name).exists():
            parts += ['<p><a href="', local_link(run / name, output), '">', label, '</a></p>']
    receipt_path = output.with_suffix('.manifest.json')
    receipt = {'version': 'interaction20-comparison-report-0.1', 'purpose': 'Exact predeclared historical pairs; no causal or population claim',
               'cohort_ids': [p['case']['id'] for p in pairs], 'terminal': terminal,
               'completed': completed, 'failed': failed, 'pending': pending,
               'usage': usage,
               'actual_practice_selections': [{'id': p['case']['id'], 'status': (p['actual'] or {}).get('status'),
                   'card_count': len(p['actual']['selected']) if p['actual'] else None,
                   'preflight_equal': p['preflight_equal']} for p in pairs],
               'source_sha256': bindings, 'renderer_sha256': sha(Path(__file__)),
               'helper_sha256': {name: sha(Path(__file__).with_name(name)) for name in ('broad_styleguide_report.py', 'gemma_styleguide_report.py')}}
    parts += ['</section><footer><p><a href="', local_link(receipt_path, output), '">Visningskvitto med kontrollsummor</a>. Fiktiva personer; utvecklingsmaterial.</p></footer></main><script>', SCRIPT, '</script></body></html>']
    output.write_text(''.join(parts), encoding='utf-8')
    receipt['report_sha256'] = sha(output)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    print(render(args.run, args.output))
