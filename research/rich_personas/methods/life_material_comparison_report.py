"""Read-only side-by-side viewer for full-life runs and fixed-life writer controls.

Reuses the frozen broad style-guide report's visual components. This adapter
validates output lineage directly; it does not create synthetic generation
manifests, change generated text or assess prose quality.
"""
import argparse
import hashlib
import json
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


def render(run, control, output):
    run, control, output = run.resolve(), control.resolve(), output.resolve()
    manifest, profiles, bindings, prompts = validated_run(run)
    old_manifest, prior, old_bindings, old_prompts = validated_run(control)
    if list(profiles) != list(prior) or prompts != old_prompts:
        raise ValueError('Expected matched cohort and identical writer prompt')
    for ident in profiles:
        for key in ('base', 'initial_components', 'selected_components'):
            if profiles[ident][key] != prior[ident][key]:
                raise ValueError('Comparison changes ' + key + ': ' + ident)
    bindings.update(old_bindings)
    title = 'Nytt livsunderlag · samma skrivprompt'
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>', title, '</title><style>', CSS, EXTRA_CSS,
             'pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.life-grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}.life-grid>div{min-width:0}@media(max-width:760px){.life-grid{grid-template-columns:1fr}}</style>',
             '<body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · åtta förutbestämda personer</p><h1>', title, '</h1>',
             '<p>Här visas alla elva textfält och båda listorna från två skrivningar med samma Gemma-modell och den oförändrade svenska stilguiden v1. Till vänster används det äldre livsunderlaget; till höger används den nya livsgenereringen.</p>',
             '<p>Grundpersoner samt ursprungliga och eftergranskade komponenter är identiska för alla åtta par. Livsunderlag, familjeschema, validering och passageurval har ändrats. Det här visar därför en ny livsgenereringsmetod, inte effekten av en enskild promptmening. Varje version är ett stokastiskt skrivprov.</p>',
             '<p class="notice">Texterna är utvecklingsprov med kvarvarande språkfel, faktakonflikter och upprepningar. Att alla fält finns och stämmer med sparade modellsvar är inte ett kvalitetsgodkännande. Ingen separat modellbedömare eller mänsklig testpanel har bedömt prosan.</p>',
             '<p class="source-id">', esc(manifest['model']), ' · stilguide v1 · ', str(manifest['writer_contract']['max_tokens']),
             ' token svarstak · temperatur ', str(manifest['writer_contract']['temperature']), '</p></header>',
             '<section><h2>Vad som prövas</h2><p>Det nya livssteget ber om avgränsat berättelsestoff: vilka människor som gör något, vad de gör och vad som händer. Två korta exempel illustrerar konkretion. Antalet episoder och ämnen är fritt; ingen person måste få sorg, konflikt eller en särskild egenhet. Familjer får spårbara relationer och åldrar. Passageurvalet bevarar blandat material som innehåller både handlingar och uppgifter som bara begränsar vad texten får påstå.</p>',
             '<p>Skrivprompten är identisk i båda kolumnerna. Nya bakgrundsingångar har ännu inte införts. Återkommande uppväxtstarter och abstrakta omdömen kan därför läsas direkt, även där råmaterialet blivit mer specifikt.</p>',
             '<div class="evidence-links"><a href="', local_link(run/'report.html',output), '">Full rapport för den nya körningen</a><a href="',
             local_link(control/'report.html',output), '">Kontroll: v1 kontra v3 på samma äldre underlag</a></div></section>',
             '<section><h2>Läsning och spårbarhet</h2><p>Bedömningarna nedan är agentens redaktionella genomläsningar av hela porträtt, med exakta citat. De skiljer berättargrepp från språkfel och fel i måttens betydelse. Längd och detaljantal används inte som kvalitetsbetyg.</p><ul>']
    for name, label in [('reading_first4_vs_oldlife_control.json','Läsning av Martin, Yvonne, Asha och Christoffer'),('reading_last4.json','Läsning av Rickard, Fredrik, Erik och Liam')]:
        path = run/name
        if path.exists():
            reading=read(path)
            bindings[str(path)]=sha(path)
            parts += ['<li><a href="',local_link(path,output),'">',esc(label),'</a></li>']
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
            parts += ['<section class="field" data-field="',field,'"><h3>',esc(label),'</h3>',versions(old,p,field=field,baseline_label='Äldre livsunderlag · stilguide v1'),'</section>']
        parts += ['</div><details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key,label in LISTS.items(): parts += ['<h3>',esc(label),'</h3>',versions(old,p,list_key=key,baseline_label='Äldre livsunderlag · stilguide v1')]
        parts += ['</details><details><summary>Berättelsestoff före skrivningen — båda livsunderlagen</summary><div class="life-grid">']
        for label,profile in [('Äldre livsunderlag',old),('Nytt livsunderlag',p)]:
            parts += ['<div><h3>',label,'</h3><pre>',esc(json.dumps(profile['life_record'],ensure_ascii=False,indent=2)),'</pre></div>']
        parts += ['</div></details><p class="source-id">',ident,'</p><div class="evidence-links"><a href="',local_link(control/'profiles'/f'{ident}.json',output),
                  '">Äldre underlag med ny v1-text</a><a href="',local_link(run/'profiles'/f'{ident}.json',output),'">Nytt underlag och text</a></div></article>']
    receipt={'purpose':'Read-only all-eight paired viewer; no inference or grading','run':str(run),'control':str(control),
             'cohort_ids':list(profiles),'verified':{'all_eight_predeclared':True,'same_base':True,'same_initial_components':True,'same_selected_components':True,
              'same_writer_prompt':True,'all_eleven_fields_and_both_lists':True,'output_equals_saved_raw_result':True},'source_hashes':bindings,
             'renderer_sha256':sha(Path(__file__)),'visual_helpers_sha256':sha(Path(__file__).with_name('broad_styleguide_report.py'))}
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
    args=parser.parse_args()
    print(render(args.run,args.control,args.output))
