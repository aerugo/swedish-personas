"""Complete paired portraits and intermediate material, with exact-text checks."""
import argparse
import hashlib
import html
import json
import random
from pathlib import Path
from concise_writer_report import values
from action_material_run import ARMS, read, converted
from rich_pipeline import parse_json, write_fixed_json


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def esc(s): return html.escape(str(s), quote=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--mask-only',action='store_true');args=parser.parse_args();run=args.run
    cases, summary=read(run/'cases.json'),read(run/'summary.json')
    profiles={arm:{p['id']:p for p in map(json.loads,(run/'arms'/arm/'profiles.jsonl').read_text().splitlines())} for arm in ARMS}
    hashes={arm:sha(run/'arms'/arm/'profiles.jsonl') for arm in ARMS}
    if args.mask_only:
        rng=random.Random(63189127);mapping={}
        for i,c in enumerate(cases,1):
            order=list(ARMS);rng.shuffle(order);mapping[c['id']]=dict(zip(('A','B'),order))
            data={'id':c['id'],'name':c['source_profile']['base']['name'],'versions':{}}
            for label,arm in mapping[c['id']].items():
                p=profiles[arm].get(c['id'])
                data['versions'][label]=None if p is None else {**p['texts'],
                    'skills_and_expertise_list':p['skills_and_expertise_list'],
                    'hobbies_and_interests_list':p['hobbies_and_interests_list']}
            write_fixed_json(run/'masked'/(str(i)+'.json'),data)
        write_fixed_json(run/'mask_key.json',{'mapping':mapping,'profile_hashes':hashes})
        print(json.dumps({'masked_people':len(cases)}));return
    reading=read(run/'editorial_reading.json') if (run/'editorial_reading.json').exists() else None
    if reading:
        assert reading['profile_hashes']==hashes
        for finding in reading['findings']:
            for ref in finding.get('references',[]):
                assert ref['quote'] in profiles[ref['arm']][ref['id']]['texts'][ref['field']]
    blocks=[];expected={};note_total=0;value_total=0
    for i,c in enumerate(cases,1):
        columns=[];expected[c['id']]={}
        for arm,title in (('notes','Befintliga anteckningar'),('actions','Handlingsförlopp och fristående uppgifter')):
            p=profiles[arm].get(c['id']);items=values(p);value_total+=len(items)
            body=''.join('<section><h4>'+esc(label)+'</h4><p>'+esc(text)+'</p></section>' for _,label,text in items)
            folder=run/'arms'/arm/'stages'/c['id'];attempt=folder/'life.attempt1.json'
            raw=parse_json(read(attempt)['receipt']['text']) if attempt.exists() else None
            notes=[]
            if p:notes=p['life_record']['details']
            elif raw:
                try:notes=converted(raw,c,arm)[2]['details']
                except (ValueError,TypeError,KeyError,AttributeError):pass
            if not p:
                fail=run/'arms'/arm/'failures'/(c['id']+'.json')
                body='<p class="failure">Inget färdigt porträtt.</p><details><summary>Bevarat fel</summary><p>'+esc(read(fail)['error'] if fail.exists() else 'Saknas')+'</p></details>'
            material='<details class="notes"><summary>Hela livsunderlaget ('+str(len(notes))+')</summary>'+''.join(
                '<p><strong>'+esc(d['id'])+'</strong> '+esc(d['text'])+'</p>' for d in notes)+'</details>'
            if raw is not None:material+='<details class="raw"><summary>Modellens ursprungliga JSON</summary><pre>'+esc(json.dumps(raw,ensure_ascii=False,indent=2))+'</pre></details>'
            note_total+=len(notes)
            expected[c['id']][arm]={'values':[v for _,_,v in items],
                                   'notes':[d['id']+' '+d['text'] for d in notes]}
            columns.append('<div class="arm"><h3>'+esc(title)+'</h3>'+body+material+'</div>')
        base=c['source_profile']['base']
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+str(base['age'])+' år</small></h2><div class="pair">'+''.join(columns)+'</div></article>')
    decision='<p>Läsning ännu inte dokumenterad.</p>'
    if reading:decision='<p><strong>'+esc(reading['summary'])+'</strong></p><ul>'+''.join('<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in reading['findings'])+'</ul><p>'+esc(reading['scope'])+'</p>'
    usage=summary['usage']
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Swedish Personas · Handlingar som livsunderlag</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.7rem}h2{font-size:2rem}a{color:#17624e}nav{display:flex;gap:1rem;flex-wrap:wrap}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small{color:#657066}details{border-top:1px solid #ddd;padding:1rem 0;margin-top:1rem}summary{cursor:pointer;font-weight:600}p,li,pre{overflow-wrap:anywhere}pre{white-space:pre-wrap;font-size:.8rem;background:#f0f3ec;padding:1rem}li{margin:.6rem 0}.failure{color:#9b331d}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main><h1>Handlingar som livsunderlag</h1><p>Tre fiktiva personer · två underlag var · samma svenska författare</p>'''
    page+='<nav>'+''.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))+'</nav>'
    page+='<div class="intro"><h2>Vad ändras i pipeline?</h2><p>Gemma bygger båda livsunderlagen från samma fullständiga fakta, familj, tidslinje, arbete och tio BFAS-aspekter. Den experimentella versionen kan skriva följder av aktör och handling samt fristående uppgifter. Kod sammanfogar handlingarna till anteckningar och bevarar varje steg. Båda använder tydliga aspektdefinitioner och en kontrollerad referenslista.</p><p>Den uppskattade svenska stilguiden och slutskribenten är oförändrade. Inga ämnen, konflikter eller antal scener är obligatoriska. Ingen extra modellgranskning eller omskrivningsrunda tillkommer. Ursprungliga svar, sammanfogning och referensändringar sparas. Detta är ett utvecklingsförsök; produktionsstandarder ändras inte genom en lyckad formatkontroll.</p><p>Gemma 4 31B · temperatur 0,7 · högst 8 192 utdatatoken per anrop. '+str(usage['responses'])+' mottagna svar; '+str(usage['prompt_tokens'])+' indatatoken och '+str(usage['completion_tokens'])+' utdatatoken.</p><h2>Läsning och beslut</h2>'+decision
    page+='<p><a href="manifest.json">Fryst protokoll</a> · <a href="cases.json">Fullständiga indata</a> · <a href="summary.json">Alla utfall och token</a> · <a href="execution_verification.json">Anrops- och fältkontroll</a> · <a href="life_reading.json">Källbunden läsning</a> · <a href="initial_reading.json">Första maskerade läsningen</a> · <a href="format_pattern_audit.json">Formatets upprepning</a></p></div>'+''.join(blocks)+'</main></body></html>'
    (run/'report.html').write_text(page)
    result={'report_sha256':sha(run/'report.html'),'profile_hashes':hashes,'exact_values':value_total,
            'notes':note_total,'expected':expected,
            'quote_checks':sum(len(f.get('references',[])) for f in (reading or {}).get('findings',[]))}
    (run/'report_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='expected'}))


if __name__=='__main__':main()
