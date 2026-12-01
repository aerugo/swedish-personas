"""Read-only paired viewer for concrete notes, shared work and chosen openings.

Reuses the frozen broad style-guide report's visual components. This adapter
validates output lineage directly; it does not create synthetic generation
manifests, change generated text or assess prose quality.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from broad_styleguide_report import (
    CSS, EXTRA_CSS, SCRIPT, FIELDS, LISTS, check_profile, esc, load_profiles,
    local_link, normalized, read, sha, strict_result, versions,
)


def validated_run(run):
    manifest = read(run / 'manifest.json')
    profiles = load_profiles(run / 'profiles.jsonl')
    sample = read(run / 'sampled.json')
    ids = [row['id'] for row in sample]
    if len(ids) != len(set(ids)) or list(profiles) != ids or len(ids) != manifest['n']:
        raise ValueError('Expected complete predeclared cohort in source order: ' + str(run))
    bindings = {str(p): sha(p) for p in (run/'manifest.json', run/'sampled.json', run/'profiles.jsonl')}
    prompts = set()
    for ident, profile in profiles.items():
        check_profile(profile, ident)
        final_path = run / 'stages' / ident / 'prose.json'
        final = read(final_path)
        validations = final['validation_attempts']
        if not validations or validations[-1]['errors']:
            raise ValueError('No successful shape validation: ' + ident)
        raw_path = final_path.parent / ('prose.attempt' + str(validations[-1]['attempt']) + '.json')
        raw = read(raw_path)
        receipt = raw['receipt']
        request = receipt['request']
        if (receipt['request_sha256'] != hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()
                or request['model'] != manifest['model'] or receipt['model'] != manifest['model']
                or strict_result(receipt['text']) != final['result']
                or normalized(final['result']) != {key: profile[key] for key in ('texts', *LISTS)}):
            raise ValueError('Final text differs from archived request/result: ' + ident)
        prompt_hash = hashlib.sha256(request['messages'][0]['content'].encode()).hexdigest()
        contract = manifest['writer_contract']
        if (prompt_hash != contract['prompt_sha256'] or request['max_tokens'] != contract['max_tokens']
                or request['temperature'] != contract['temperature']):
            raise ValueError('Writer settings differ from contract: ' + ident)
        prompts.add(prompt_hash)
        for path in (final_path, raw_path, run/'profiles'/f'{ident}.json'):
            bindings[str(path)] = sha(path)
    return manifest, profiles, bindings, prompts


def replay_lineage(run, initial, manifest, cohort_ids):
    """Bind the incomplete first attempt and verify every explicitly reused receipt."""
    initial = initial.resolve()
    if Path(manifest.get('reuse_run') or '').resolve() != initial or initial == run.resolve():
        raise ValueError('Initial attempt differs from the declared replay source')
    initial_manifest = read(initial / 'manifest.json')
    sample_ids = [row['id'] for row in read(initial / 'sampled.json')]
    prior = load_profiles(initial / 'profiles.jsonl')
    failures = read(initial / 'failures.json')
    if sample_ids != cohort_ids or initial_manifest['n'] != len(cohort_ids) or not set(prior) <= set(cohort_ids):
        raise ValueError('Initial attempt does not contain the same predeclared cohort')
    bindings = {str(initial / name): sha(initial / name) for name in
                ('manifest.json', 'sampled.json', 'profiles.jsonl', 'failures.json', 'report.html')}
    counts = {'new_inference': Counter(), 'reused_receipts': Counter()}
    for path in sorted((run / 'stages').glob('*/*.attempt*.json')):
        envelope = read(path)
        stage = path.name.split('.attempt')[0]
        reused = envelope.get('reused_from')
        kind = 'reused_receipts' if reused else 'new_inference'
        counts[kind][stage] += 1
        bindings[str(path)] = sha(path)
        if reused:
            source = Path(reused['path']).resolve()
            try:
                source.relative_to(initial)
            except ValueError:
                raise ValueError('Reused receipt is outside the declared initial attempt: ' + str(path))
            if sha(source) != reused['sha256'] or read(source)['receipt'] != envelope['receipt']:
                raise ValueError('Replayed request/response differs from the preserved receipt: ' + str(path))
            bindings[str(source)] = sha(source)
    usage_by_run = {}
    for label, folder in [('initial_attempt', initial), ('validation_replay', run)]:
        totals = {'new_inference': Counter(), 'reused_receipts': Counter()}
        for path in sorted((folder / 'stages').glob('*/*.attempt*.json')):
            envelope = read(path)
            kind = 'reused_receipts' if envelope.get('reused_from') else 'new_inference'
            totals[kind]['responses'] += 1
            usage = envelope['receipt'].get('usage') or {}
            if all(isinstance(usage.get(key), int) for key in
                   ('prompt_tokens', 'completion_tokens', 'total_tokens')):
                for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                    totals[kind][key] += usage[key]
            else:
                totals[kind]['responses_without_token_usage'] += 1
            bindings[str(path)] = sha(path)
        usage_by_run[label] = {kind: dict(total) for kind, total in totals.items()}
    combined = Counter()
    for usage in usage_by_run.values():
        combined.update(usage['new_inference'])
    return {'initial_run': str(initial), 'initial_recipe': initial_manifest['recipe'],
            'initial_completed': len(prior), 'initial_expected': len(cohort_ids),
            'initial_failure_count': len(failures), 'initial_failed_ids': [f['id'] for f in failures],
            'receipt_counts_by_stage': {k: dict(v) for k, v in counts.items()},
            'usage_by_run': usage_by_run, 'combined_new_inference': dict(combined),
            'reused_receipts_equal_preserved_requests_and_responses': True}, bindings


def render(run, control, output, initial_run=None):
    run, control, output = run.resolve(), control.resolve(), output.resolve()
    manifest, profiles, bindings, prompts = validated_run(run)
    old_manifest, prior, old_bindings, old_prompts = validated_run(control)
    if (list(profiles) != list(prior) or prompts != old_prompts or manifest['model'] != old_manifest['model'] or
            any(manifest['writer_contract'][key] != old_manifest['writer_contract'][key]
                for key in ('max_tokens', 'temperature'))):
        raise ValueError('Expected matched cohort and identical writer prompt')
    for ident in profiles:
        for key in ('base', 'initial_components', 'selected_components'):
            if profiles[ident][key] != prior[ident][key]:
                raise ValueError('Comparison changes ' + key + ': ' + ident)
    bindings.update(old_bindings)
    lineage = None
    if initial_run is not None:
        lineage, initial_bindings = replay_lineage(run, Path(initial_run), manifest, list(profiles))
        bindings.update(initial_bindings)
    title = 'Konkreta anteckningar och gemensamt arbete · samma stilguide'
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>', title, '</title><style>', CSS, EXTRA_CSS,
             'pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.life-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}.life-grid>div{min-width:0}.usage-table{overflow-x:auto}.usage-table th,.usage-table td{text-align:left;padding:6px 12px 6px 0}@media(max-width:760px){.life-grid{grid-template-columns:1fr}}</style>',
             '<body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · åtta förutbestämda personer</p><h1>', title, '</h1>',
             '<p>Här visas alla elva textfält och båda listorna från två skrivningar med samma Gemma-modell och den oförändrade svenska stilguiden v1. Till vänster används det äldre livsunderlaget; till höger används den nya livsgenereringen.</p>',
             '<p>Grundpersoner samt ursprungliga och eftergranskade komponenter är identiska för alla åtta par. Till höger byggs konkreta livsanteckningar, arbetsprofilen bestäms före livet och bakgrundens ingång väljs ur personens eget material. Vissa måttförklaringar har förtydligats. Det här jämför två metoder, inte effekten av en enskild ändring. Varje version är ett stokastiskt skrivprov.</p>',
             '<p class="notice">Texterna är utvecklingsprov. Att alla fält finns och stämmer med sparade modellsvar är inte ett kvalitetsgodkännande. Läsprotokollen redovisar observerade styrkor och kvarstående fel. Ingen separat modellbedömare eller mänsklig testpanel har bedömt prosan.</p>',
             '<p class="source-id">', esc(manifest['model']), ' · stilguide v1 · ', str(manifest['writer_contract']['max_tokens']),
             ' token svarstak · temperatur ', str(manifest['writer_contract']['temperature']), '</p></header>',
             '<section><h2>Vad som prövas</h2><p>Livssteget skriver korta, konkreta anteckningar som kan bilda sammanhängande handlingar och relationer. Antalet är flexibelt och ingen person måste få en scen, sorg eller konflikt. Bland markerade möjligheter väljer kod en reproducerbar bakgrundsingång utan ett extra modellanrop. Familjeschemat och det varierade urvalet av uppgifter behålls.</p>',
             '<p>Skrivprompten är identisk i båda kolumnerna. För etablerade arbeten får livssteget och skribenten samma titel, arbetsplats och kataloguppgifter. Dessa är fiktiva modellval inom de tilldelade yrkesramarna. Utbildningens längd skiljs uttryckligen från personens ålder; bilåtkomst, mat och vissa hälsomått får tydligare betydelser. Granska om ändringarna faktiskt ger rikare och mer individuella porträtt.</p>',
             '<div class="evidence-links"><a href="', local_link(run/'report.html',output), '">Full rapport för den nya körningen</a><a href="',
             local_link(control/'report.html',output), '">Föregående kompletta åttapersonersförsök</a></div></section>',
             '<section><h2>Läsning och spårbarhet</h2><p>Bedömningarna nedan är agentens redaktionella genomläsningar av hela porträtt, med exakta citat. De skiljer berättargrepp från språkfel och fel i måttens betydelse. Längd och detaljantal används inte som kvalitetsbetyg.</p><ul>']
    if lineage is not None:
        initial = Path(lineage['initial_run'])
        parts += ['<li><strong>Bevarat första försök: ', str(lineage['initial_completed']), ' av ',
                  str(lineage['initial_expected']), ' färdiga porträtt och ', str(lineage['initial_failure_count']),
                  ' sparade fel.</strong> Den nya körningen använder korrigerad validering. Identiska sparade '
                  'anrop och svar återanvänds där de matchar; övriga anrop görs på nytt. Det är en utvecklingsreplay, '
                  'inte åtta oberoende nya dragningar. <a href="',local_link(initial/'report.html',output),
                  '">Läs det ofullständiga första försöket</a> · <a href="',local_link(initial/'failures.json',output),
                  '">Läs de bevarade felen</a>.<pre>',esc(json.dumps(lineage['receipt_counts_by_stage'],ensure_ascii=False,indent=2)),
                  '</pre>Antalen avser sparade modellsvar per steg, inklusive omtag. De mäter inte kvalitet eller fullständig serverförbrukning.</li>']
        parts += ['<li><strong>Ny inferens för hela försöket.</strong><div class="usage-table"><table id="experiment-usage"><thead><tr><th>Etapp</th><th>Nya svar</th><th>Token totalt</th></tr></thead><tbody>']
        for label, usage in [
                ('Första försöket', lineage['usage_by_run']['initial_attempt']['new_inference']),
                ('Valideringsreplay', lineage['usage_by_run']['validation_replay']['new_inference']),
                ('Sammanlagt', lineage['combined_new_inference'])]:
            parts += ['<tr><td>',label,'</td><td>',str(usage.get('responses',0)),
                      '</td><td>',format(usage.get('total_tokens',0),',').replace(',',' '),'</td></tr>']
        parts += ['</tbody></table></div>Summan räknar varje nytt sparat modellsvar en gång, inklusive omtag. Återanvända kvitton räknas inte som ny inferens. Replayens kostnad ensam är alltså inte kostnaden för hela försöket. Tokenantalet kommer från leverantörens sparade användningsuppgifter; eventuell serverförbrukning utan ett sparat svar ingår inte.']
        missing = lineage['combined_new_inference'].get('responses_without_token_usage',0)
        if missing:
            parts += [' <strong>',str(missing),' nya svar saknar tokenuppgift; totalsumman är därför ofullständig.</strong>']
        parts += ['</li>']
    for name, label in [('reading_first4_vs_previous.json','Läsning av Martin, Yvonne, Asha och Christoffer'),('reading_last4.json','Läsning av Rickard, Fredrik, Erik och Liam')]:
        path = run/name
        if path.exists():
            reading=read(path)
            for source in reading.get('source_bindings', {}).values():
                source_path = Path(source['path'])
                if not source_path.is_absolute():
                    source_path = Path(__file__).resolve().parents[3] / source_path
                if source.get('sha256') and sha(source_path) != source['sha256']:
                    raise ValueError('Editorial reading has a changed source: ' + str(source_path))
            bindings[str(path)]=sha(path)
            parts += ['<li><a href="',local_link(path,output),'">',esc(label),'</a></li>']
    for name, label in [('editorial_reading.json','Samlad läsbedömning och beslut'),
                        ('validation_recovery.json','Valideringsrättelse: oförändrade första livssvar'),
                        ('work_export_audit.json','Arbetsunderlagets koppling till exporten'),
                        ('narrative_diagnostics.json','Mekaniska räkningar och resursåtgång')]:
        path = run / name
        if path.exists():
            bindings[str(path)] = sha(path)
            parts += ['<li><a href="',local_link(path,output),'">',esc(label),'</a></li>']
    for path in (run/'report.html',control/'report.html'):
        if path.exists():
            bindings[str(path)] = sha(path)
    events=control/'failure_events.jsonl'
    if events.exists():
        bindings[str(events)]=sha(events)
        parts += ['<li><a href="',local_link(events,output),'">Tidigare transportfel i kontrollkörningen</a>; alla åtta personer färdigställdes vid omkörning. Felen är bevarade.</li>']
    parts += ['</ul></section><div class="controls"><label>Vy<select id="view"><option value="compare">Jämför sida vid sida</option><option value="new">Nytt livsunderlag</option><option value="prior">Äldre livsunderlag</option></select></label>',
              '<label>Person<select id="person-filter"><option value="all">Alla åtta</option>']
    for ident,p in profiles.items(): parts += ['<option value="',ident,'">',esc(p['base']['name']),'</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for field,label in FIELDS.items(): parts += ['<option value="',field,'">',esc(label),'</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count"></span></div>']
    for ident,p in profiles.items():
        old=prior[ident]
        parts += ['<article class="person" id="',ident,'" data-person-id="',ident,'"><h2>',esc(p['base']['name']),
                  ' <span class="inline-count">',str(p['base']['age']),' år · ',esc(p['base']['kommun']),'</span></h2><div class="fields">']
        for field,label in FIELDS.items():
            parts += ['<section class="field" data-field="',field,'"><h3>',esc(label),'</h3>',versions(old,p,field=field,baseline_label='Föregående metod · stilguide v1'),'</section>']
        parts += ['</div><details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key,label in LISTS.items(): parts += ['<h3>',esc(label),'</h3>',versions(old,p,list_key=key,baseline_label='Föregående metod · stilguide v1')]
        parts += ['</details><details><summary>Berättelsestoff före skrivningen — båda livsunderlagen</summary><div class="life-grid">']
        for label,profile in [('Äldre livsunderlag',old),('Nytt livsunderlag',p)]:
            parts += ['<div><h3>',label,'</h3><pre>',esc(json.dumps(profile['life_record'],ensure_ascii=False,indent=2)),'</pre></div>']
        parts += ['</div></details><p class="source-id">',ident,'</p><div class="evidence-links"><a href="',local_link(control/'profiles'/f'{ident}.json',output),
                  '">Föregående kompletta personpost</a><a href="',local_link(run/'profiles'/f'{ident}.json',output),'">Nytt underlag och text</a></div></article>']
    receipt={'purpose':'Read-only all-eight paired viewer; no inference or grading','run':str(run),'control':str(control),
             'cohort_ids':list(profiles),'verified':{'all_eight_predeclared':True,'same_base':True,'same_initial_components':True,'same_selected_components':True,
              'same_writer_prompt':True,'all_eleven_fields_and_both_lists':True,'output_equals_saved_raw_result':True},'source_hashes':bindings,
             'renderer_sha256':sha(Path(__file__)),'visual_helpers_sha256':sha(Path(__file__).with_name('broad_styleguide_report.py'))}
    if lineage is not None:
        receipt['initial_attempt_lineage'] = lineage
    receipt_path=output.with_suffix('.manifest.json')
    receipt_path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    parts += ['<footer><p><a href="',local_link(receipt_path,output),'">Visningskvitto med kontrollsummor</a>. Fiktiva personer. Kontroll av proveniens ersätter inte granskning av innehållet.</p></footer></main><script>',SCRIPT,'</script></body></html>']
    output.write_text(''.join(parts),encoding='utf-8')
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--control',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--initial-run',type=Path,help='Preserved incomplete notes/work attempt used for explicit replay')
    args=parser.parse_args()
    print(render(args.run,args.control,args.output,args.initial_run))
