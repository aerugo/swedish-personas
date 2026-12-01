"""Display every paired portrait, failure and generated life note."""
import argparse
import hashlib
import html
import json
import random
import sys
from pathlib import Path
from concise_writer_report import values
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'src'))
from rich_pipeline import parse_json


def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def esc(s): return html.escape(str(s),quote=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True);ap.add_argument('--mask-only',action='store_true')
    a=ap.parse_args();r=a.run;cases=read(r/'cases.json');summary=read(r/'summary.json')
    arms=('gemma','qwen');people={arm:{p['id']:p for p in map(json.loads,(r/'arms'/arm/'profiles.jsonl').read_text().splitlines())} for arm in arms}
    hashes={arm:sha(r/'arms'/arm/'profiles.jsonl') for arm in arms}
    if a.mask_only:
        rng=random.Random(1840631);key={};folder=r/'masked';folder.mkdir(exist_ok=True)
        for i,c in enumerate(cases,1):
            order=list(arms);rng.shuffle(order);key[c['id']]=dict(zip(('A','B'),order))
            doc={'id':c['id'],'name':c['source_profile']['base']['name'],'versions':{}}
            for label,arm in key[c['id']].items():
                p=people[arm].get(c['id']);doc['versions'][label]=None if p is None else {**p['texts'],
                   'skills_and_expertise_list':p['skills_and_expertise_list'],'hobbies_and_interests_list':p['hobbies_and_interests_list']}
            text=json.dumps(doc,ensure_ascii=False,indent=2)+'\n';path=folder/(str(i)+'.json')
            if path.exists():assert path.read_text()==text
            else:path.write_text(text)
        text=json.dumps({'mapping':key,'profile_hashes':hashes},indent=2)+'\n';path=r/'mask_key.json'
        if path.exists():assert path.read_text()==text
        else:path.write_text(text)
        print(json.dumps({'masked_people':len(cases)}));return
    note=read(r/'editorial_reading.json') if (r/'editorial_reading.json').exists() else None
    if note:
        assert note['profile_hashes']==hashes
        for finding in note['findings']:
            for ref in finding.get('references',[]):assert ref['quote'] in people[ref['arm']][ref['id']]['texts'][ref['field']]
    intro='<p>Bedömning ännu inte dokumenterad.</p>'
    if note:intro='<p><strong>'+esc(note['summary'])+'</strong></p><ul>'+''.join('<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in note['findings'])+'</ul><p>'+esc(note['scope'])+'</p>'
    blocks=[];count=0;notes=0
    for i,c in enumerate(cases,1):
        columns=[]
        for arm,title in [('gemma','Gemma livsunderlag → Gemma porträtt'),('qwen','Qwen livsunderlag → Gemma porträtt')]:
            p=people[arm].get(c['id']);body='';material=''
            if p:
                items=values(p);count+=len(items)
                body=''.join('<section><h4>'+esc(title)+'</h4><p>'+esc(v)+'</p></section>' for _,title,v in items)
                life=p['life_record'];notes+=len(life['details'])
                material='<details class="notes"><summary>Alla nya livsanteckningar</summary>'+''.join('<p><strong>'+esc(d['id'])+'</strong> '+esc(d['text'])+'</p>' for d in life['details'])+'</details>'
            else:
                failure=r/'arms'/arm/'failures'/(c['id']+'.json')
                body='<p class="failure">Inget färdigt porträtt. Livsunderlaget passerade inte valideringen.</p><details class="failure"><summary>Fullständigt valideringsfel</summary><p>'+esc(read(failure)['error'] if failure.exists() else 'Utfall saknas.')+'</p></details>'
                attempt=r/'arms'/arm/'stages'/c['id']/'life.attempt1.json'
                if attempt.exists():
                    try: draft=parse_json(read(attempt)['receipt']['text'])
                    except (ValueError,TypeError):draft={}
                    if isinstance(draft.get('details'),list):
                        notes+=len(draft['details'])
                        material='<details class="notes"><summary>Mottagna livsanteckningar — underlaget avvisades</summary>'+''.join('<p><strong>'+esc(d['id'])+'</strong> '+esc(d['text'])+'</p>' for d in draft['details'])+'</details>'
            columns.append('<div class="arm"><h3>'+esc(title)+'</h3>'+body+material+'</div>')
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(c['source_profile']['base']['name'])+' <small>'+esc(c['source_profile']['base']['age'])+' år</small></h2><div class="pair">'+''.join(columns)+'</div></article>')
    nav=' '.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))
    usage=summary['usage']
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Swedish Personas · Automatiskt livsunderlag</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.8rem}h2{font-size:2rem}a{color:#17624e}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small{color:#657066}details{border-top:1px solid #ddd;padding:1rem 0;margin-top:1rem}summary{cursor:pointer;font-weight:600}nav{display:flex;gap:1rem;flex-wrap:wrap}p,li{overflow-wrap:anywhere}li{margin:.6rem 0}.failure{color:#9b331d}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main><h1>Automatiskt livsunderlag</h1><p>Tre personer · två modeller för råmaterial · samma svenska författare</p>'''
    page+='<nav>'+nav+'</nav><div class="intro"><h2>Försöket</h2><p>Kan en annan modell bygga mer användbart berättelsestoff i samma steg? Gemma 4 31B och Qwen3.5-397B-A17B får samma grundfakta, familj och historia, arbete, tio BFAS-aspekter och personlighetskiss. Tidigare anteckningar och färdiga porträtt skickas inte in. Qwen ombeds stänga av tänkandet. Båda använder temperatur 0,7 och högst 8 192 utdatatoken.</p><p>Gemma skriver sedan alla sluttexter med den oförändrade uppskattade stilguiden. Ingen modellgranskning, kvalitetsomskrivning eller extra produktionsetapp tillkommer. Vanliga detaljer får utvecklas som fiktion. Underlaget är ett utvecklingsförsök, inte en representativ befolkningsstudie.</p>'
    page+='<p>'+esc(usage['responses'])+' mottagna svar · '+esc(usage['prompt_tokens'])+' indatatoken · '+esc(usage['completion_tokens'])+' utdatatoken.</p><h2>Läsning och beslut</h2>'+intro
    page+='<p><a href="manifest.json">Fryst protokoll och modellval</a> · <a href="cases.json">Fullständiga gemensamma indata</a> · <a href="summary.json">Alla utfall och token</a> · <a href="execution_verification.json">Kontroll av anrop och fält</a></p></div>'+''.join(blocks)+'</main></body></html>'
    (r/'report.html').write_text(page)
    result={'profile_hashes':hashes,'report_sha256':sha(r/'report.html'),'exact_fields_and_lists':count,'life_notes':notes,
            'reading_quote_checks':sum(len(f.get('references',[])) for f in (note or {}).get('findings',[]))}
    (r/'report_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
