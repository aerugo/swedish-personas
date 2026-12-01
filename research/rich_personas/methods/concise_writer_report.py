"""Exact full-text display and masked reading files for the concise writer study."""
import argparse
import hashlib
import html
import json
import random
from pathlib import Path

FIELDS = (
    ('persona', 'Porträtt'), ('cultural_background', 'Bakgrund och sammanhang'),
    ('professional_persona', 'Arbetsliv och vardag'), ('skills_and_expertise', 'Kunskaper och färdigheter'),
    ('hobbies_and_interests', 'Intressen'), ('career_goals_and_ambitions', 'Planer och ambitioner'),
    ('sports_persona', 'Rörelse och idrott'), ('arts_persona', 'Konst och kultur'),
    ('travel_persona', 'Resor och utflykter'), ('culinary_persona', 'Mat och måltider'),
    ('healthcare_persona', 'Hälsa och omsorg'),
    ('skills_and_expertise_list', 'Kunskapslista'), ('hobbies_and_interests_list', 'Intresselista'))


def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def esc(s):return html.escape(str(s), quote=True)


def values(profile):
    if profile is None:return []
    return [(key, label, ', '.join(profile[key]) if key.endswith('_list') else profile['texts'][key])
            for key, label in FIELDS]


def main():
    ap = argparse.ArgumentParser();ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--mask-only', action='store_true');args = ap.parse_args();run = args.run
    cases, m, summary = read(run/'cases.json'), read(run/'manifest.json'), read(run/'summary.json')
    arms = {a: {p['id']: p for p in map(json.loads, (run/'arms'/a/'profiles.jsonl').read_text().splitlines())}
            for a in ('control','concise')}
    hashes = {a: sha(run/'arms'/a/'profiles.jsonl') for a in arms}
    if args.mask_only:
        rng = random.Random(82793405);key = {}
        folder = run/'masked';folder.mkdir(exist_ok=True)
        for i, case in enumerate(cases, 1):
            order = list(arms);rng.shuffle(order);ident = case['id'];key[ident] = dict(zip(('A','B'),order))
            doc = {'id': ident, 'name': case['profile']['base']['name'],
                   'age': case['profile']['base']['age'], 'versions': {}}
            for label, arm in key[ident].items():
                p = arms[arm].get(ident)
                doc['versions'][label] = None if p is None else {**p['texts'],
                    'skills_and_expertise_list':p['skills_and_expertise_list'],
                    'hobbies_and_interests_list':p['hobbies_and_interests_list']}
            path=folder/(str(i)+'.json')
            content=json.dumps(doc,ensure_ascii=False,indent=2)+'\n'
            if path.exists():assert path.read_text()==content
            else:path.write_text(content)
        target=run/'mask_key.json';content=json.dumps({'profile_hashes':hashes,'mapping':key},indent=2)+'\n'
        if target.exists():assert target.read_text()==content
        else:target.write_text(content)
        print(json.dumps({'masked_people':len(cases)}));return
    reading_path = run/'editorial_reading.json';reading = read(reading_path) if reading_path.exists() else None
    if reading:
        assert reading['profile_hashes']==hashes
        for finding in reading.get('findings',[]):
            for ref in finding.get('references',[]):
                p = arms[ref['arm']][ref['id']]
                assert ref['quote'] in p['texts'][ref['field']]
    blocks=[];count=0
    for i,case in enumerate(cases,1):
        ident=case['id'];cols=[]
        for arm,label in [('control','A · Ursprunglig stilguide'),('concise','B · Kortare skrivuppdrag')]:
            p=arms[arm].get(ident);items=values(p);count+=len(items)
            body=''.join('<section><h4>'+esc(label)+'</h4><p>'+esc(value)+'</p></section>' for _,label,value in items)
            if not p:body='<p>Inget färdigt porträtt. Felet finns kvar i körningen.</p>'
            cols.append('<div class="arm"><h3>'+esc(label)+'</h3>'+body+'</div>')
        base=case['profile']['base']
        material=case['profile']['life_record']['details']
        notes=''.join('<li><code>'+esc(d['id'])+'</code> '+esc(d['text'])+'</li>' for d in material)
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+esc(base['age'])+' år</small></h2>'
            +'<p class="muted">Samma fullständiga underlag i båda versionerna. Historisk källa: '+esc(Path(case['source_run']).name)+'</p>'
            +'<div class="pair">'+''.join(cols)+'</div><details><summary>Gemensamt berättelsematerial</summary><ol>'+notes+'</ol></details></article>')
    nav=' '.join('<a href="#p'+str(i)+'">'+esc(c['profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))
    conclusion='<p>Läsning ännu inte dokumenterad.</p>'
    if reading:
        conclusion='<p><strong>'+esc(reading['summary'])+'</strong></p><ul>'+''.join(
            '<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in reading['findings'])+'</ul><p>'+esc(reading['scope'])+'</p>'
    usage=summary['usage']
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Swedish Personas · Ett kortare skrivuppdrag</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.6 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.7rem}h2{font-size:2rem}h3,h4{line-height:1.4}a{color:#17624e}nav{display:flex;flex-wrap:wrap;gap:1rem}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small,.muted{color:#657066}details{border-top:1px solid #ddd;padding:1rem 0;margin-top:1rem}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f0f3ec;padding:1rem;font-size:.8rem}.intro p{max-width:1000px}p,li{overflow-wrap:anywhere}li{margin:.5rem 0}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}
</style></head><body><main><header><h1>Ett kortare skrivuppdrag</h1>
<p>Fyra personer · två nya versioner var · elva textfält och två listor</p></header>'''
    page+='<div class="intro"><h2>Vad jämförs?</h2><p>Gemma får exakt samma fakta, livsanteckningar, urval och personlighetsuppgifter i båda versionerna. Bara skrivuppdraget skiljer sig: den uppskattade stilguiden på 632 ord jämförs med ett kortare uppdrag på 292 ord. Båda tillåter vardagsfiktion och har samma format och riktning för fyllighet. Ingen omskrivningsrunda eller ny livsgenerering ingår.</p>'
    page+='<p>Modell: '+esc(m['model'])+' · temperatur 0,7 · högst 8 192 utdatatoken per svar. '
    page+=esc(usage['responses'])+' nya svar, '+esc(usage['prompt_tokens'])+' indatatoken och '+esc(usage['completion_tokens'])+' utdatatoken. Urvalet är ett utvecklingstest och beskriver inte befolkningen.</p>'
    page+='<h2>Läsning och beslut</h2>'+conclusion
    page+='<p><a href="cases.json">Fullständiga frysta underlag och historiska kvitton</a> · <a href="manifest.json">Försökskontrakt</a> · <a href="summary.json">Utfall och användning</a>'
    if reading:page+=' · <a href="editorial_reading.json">Källbunden läsning</a>'
    page+='</p><details><summary>De två exakta skrivuppdragen</summary>'
    for arm,prompt in read(run/'prompts.json').items():page+='<h3>'+esc(arm)+'</h3><pre>'+esc(prompt)+'</pre>'
    page+='</details></div><nav>'+nav+'</nav>'+''.join(blocks)+'</main></body></html>'
    (run/'report.html').write_text(page)
    expected=sum(len(values(p)) for arm in arms.values() for p in arm.values())
    assert count==expected
    for arm in arms.values():
        for p in arm.values():
            for _,_,value in values(p):assert '<p>'+esc(value)+'</p>' in page
    verification={'profile_hashes':hashes,'report_sha256':sha(run/'report.html'),
                  'exact_display_values':count,'complete_portraits':sum(len(a) for a in arms.values()),
                  'reading_quote_checks':sum(len(f.get('references',[])) for f in (reading or {}).get('findings',[]))}
    (run/'report_verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    print(json.dumps(verification))


if __name__=='__main__':main()
