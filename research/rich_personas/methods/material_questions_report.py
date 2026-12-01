"""Paired portraits and automatically elicited everyday material."""
import argparse
import hashlib
import html
import json
import random
from pathlib import Path
from concise_writer_report import values


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def esc(s):return html.escape(str(s),quote=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True);ap.add_argument('--mask-only',action='store_true')
    a=ap.parse_args();r=a.run;cases=read(r/'cases.json');summary=read(r/'summary.json')
    for c in cases:
        compiled=r/'material'/'compiled'/(c['id']+'.json')
        c['changes']=read(compiled)['changes'] if compiled.exists() else []
    people={arm:{p['id']:p for p in map(json.loads,(r/'arms'/arm/'profiles.jsonl').read_text().splitlines())} for arm in ('control','elicited')}
    hashes={arm:sha(r/'arms'/arm/'profiles.jsonl') for arm in people}
    if a.mask_only:
        rng=random.Random(1840627);key={};folder=r/'masked';folder.mkdir(exist_ok=True)
        for i,c in enumerate(cases,1):
            arms=list(people);rng.shuffle(arms);key[c['id']]=dict(zip(('A','B'),arms))
            doc={'id':c['id'],'name':c['source_profile']['base']['name'],'versions':{}}
            for label,arm in key[c['id']].items():
                p=people[arm].get(c['id']);doc['versions'][label]=None if p is None else {
                    **p['texts'],'skills_and_expertise_list':p['skills_and_expertise_list'],'hobbies_and_interests_list':p['hobbies_and_interests_list']}
            path=folder/(str(i)+'.json');text=json.dumps(doc,ensure_ascii=False,indent=2)+'\n'
            if path.exists():assert path.read_text()==text
            else:path.write_text(text)
        path=r/'mask_key.json';text=json.dumps({'mapping':key,'profile_hashes':hashes},indent=2)+'\n'
        if path.exists():assert path.read_text()==text
        else:path.write_text(text)
        print(json.dumps({'masked_people':len(cases)}));return
    note=read(r/'editorial_reading.json') if (r/'editorial_reading.json').exists() else None
    if note:
        assert note['profile_hashes']==hashes
        for f in note.get('findings',[]):
            for ref in f.get('references',[]):assert ref['quote'] in people[ref['arm']][ref['id']]['texts'][ref['field']]
    conclusion='<p>Läsning ännu inte dokumenterad.</p>'
    if note:conclusion='<p><strong>'+esc(note['summary'])+'</strong></p><ul>'+''.join('<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in note['findings'])+'</ul><p>'+esc(note['scope'])+'</p>'
    blocks=[];count=0
    for i,c in enumerate(cases,1):
        base=c['source_profile']['base'];cols=[]
        for arm,label in [('control','A · Ursprungligt material'),('elicited','B · Modellens följdfrågesvar')]:
            p=people[arm].get(c['id']);items=values(p);count+=len(items)
            body=''.join('<section><h4>'+esc(title)+'</h4><p>'+esc(value)+'</p></section>' for _,title,value in items)
            cols.append('<div class="arm"><h3>'+esc(label)+'</h3>'+(body or '<p>Inget färdigt porträtt; felet är bevarat.</p>')+'</div>')
        edits='<p>'+esc(' | '.join(q['id']+': '+q['fraga'] for q in c['material_plan']['questions']))+'</p>'+''.join('<div class="edit"><h4>'+esc(x['id'])+'</h4><p><strong>Före:</strong> '+esc(x['old_text'])+'</p><p><strong>Efter:</strong> '+esc(x['new_text'])+'</p><p class="muted">'+esc(x['reason'])+'</p></div>' for x in c['changes'])
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+esc(base['age'])+' år</small></h2><div class="pair">'+''.join(cols)+'</div><details><summary>Frågor och ändrade livsanteckningar</summary>'+edits+'</details></article>')
    nav=' '.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))
    usage=summary['usage']
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Swedish Personas · Från uppgift till vardag</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.8rem}h2{font-size:2rem}a{color:#17624e}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section,.edit{border-top:1px solid #ddd;padding:.3rem 0}.arm p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small,.muted{color:#657066}details{border-top:1px solid #ddd;padding:1rem 0;margin-top:1rem}summary{cursor:pointer;font-weight:600}nav{display:flex;gap:1rem;flex-wrap:wrap}p,li{overflow-wrap:anywhere}li{margin:.6rem 0}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main><h1>Från uppgift till vardag</h1>
<p>Tre personer · sex nya porträtt · samma författare och fakta</p>'''
    page+='<nav>'+nav+'</nav><div class="intro"><h2>Vad prövas?</h2><p>Kan en avgränsad frågeuppgift ge användbart vardagsstoff? Gemma har besvarat slumpvalda följdfrågor om redan etablerade aktiviteter. Tolv anteckningar ändrades totalt. Metoden kan välja två till fyra; i detta frö fick alla tre fyra. Det är inte en kvot för sluttexterna. Alla fasta uppgifter och källramar låg kvar i frågeunderlaget.</p><p>Grundfakta, statistiska tilldelningar, familj, historia, arbete, urvalsbeslut och vald bakgrundsingång är oförändrade. Båda versionerna använder den uppskattade svenska stilguiden, Gemma 4 31B, temperatur 0,7 och högst 8 192 utdatatoken. Kandidaten kräver ett extra anrop per person för stoffet. Ingen kritikermodell eller kvalitetsstyrd omskrivningsslinga ingår.</p>'
    page+='<p>'+esc(usage['responses'])+' nya svar · '+esc(usage['prompt_tokens'])+' indatatoken · '+esc(usage['completion_tokens'])+' utdatatoken.</p><h2>Läsning och beslut</h2>'+conclusion
    page+='<p><a href="cases.json">Fullständiga frysta underlag</a> · <a href="manifest.json">Försökskontrakt</a> · <a href="summary.json">Utfall och användning</a> · <a href="execution_verification.json">Kontroll av oförändrade uppgifter</a></p></div>'+''.join(blocks)+'</main></body></html>'
    (r/'report.html').write_text(page)
    for arm in people.values():
        for p in arm.values():
            for _,_,value in values(p):assert '<p>'+esc(value)+'</p>' in page
    result={'profile_hashes':hashes,'report_sha256':sha(r/'report.html'),'exact_fields_and_lists':count,
            'reading_quote_checks':sum(len(f.get('references',[])) for f in (note or {}).get('findings',[]))}
    (r/'report_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
