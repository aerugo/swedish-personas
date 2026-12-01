"""Render a complete paired portrait reading without editing generated text."""
import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_writer_interface import FIELD_MAP,LIST_MAP


def read(p):return json.loads(p.read_text())
def esc(v):return html.escape(str(v),quote=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def render(run):
    cases,summary,reading=(read(run/n) for n in ('cases.json','summary.json','editorial_reading.json'))
    arms=list(reading['arm_titles'])
    profiles={a:{p['id']:p for p in map(json.loads,(run/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in arms}
    hashes={a:sha(run/'arms'/a/'profiles.jsonl') for a in arms}
    assert hashes==reading['profile_hashes']
    quote_count=0
    for f in reading['findings']:
        for q in f.get('references',[]):
            assert q['quote'] in profiles[q['arm']][q['id']]['texts'][q['field']]
            quote_count+=1
    expected={};articles=[]
    for i,c in enumerate(cases,1):
        ident=c['id'];base=c['source_profile']['base'];columns=[];expected[ident]={}
        for arm in arms:
            p=profiles[arm].get(ident)
            fields=[] if p is None else [(label,p['texts'][key]) for label,key in FIELD_MAP.items()]
            if p:fields += [(label,' · '.join(p[key])) for label,key in LIST_MAP.items()]
            expected[ident][arm]=[v for _,v in fields]
            content=''.join('<section><h4>'+esc(k)+'</h4><p>'+esc(v)+'</p></section>' for k,v in fields)
            if not p:content='<p>Inget komplett porträtt. Delresultat och fel finns kvar i körningen.</p>'
            raw=run/'arms'/arm/'stages'/ident/'prose.attempt1.json'
            if raw.exists():content+='<p><a href="'+str(raw.relative_to(run))+'">Oförändrat råsvar och begäran</a></p>'
            columns.append('<div class="arm"><h3>'+esc(reading['arm_titles'][arm])+'</h3>'+content+'</div>')
        articles.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+str(base['age'])+' år</small></h2><div class="pair">'+''.join(columns)+'</div></article>')
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.7rem}h2{font-size:2rem}a{color:#17624e}nav{display:flex;gap:1rem;flex-wrap:wrap}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm section p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small{color:#657066}p,li{overflow-wrap:anywhere}li{margin:.7rem 0}summary{cursor:pointer;font-weight:650}details{border-top:1px solid #d9ded5;padding:1rem 0}table{border-collapse:collapse;width:100%}td,th{padding:.6rem;text-align:left;border-bottom:1px solid #ddd}.scroll{overflow-x:auto}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style>'''
    page+='<title>'+esc(reading['title'])+'</title></head><body><main><h1>'+esc(reading['title'])+'</h1>'
    page+='<p>'+esc(reading['subtitle'])+'</p><nav>'+''.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))+'</nav>'
    page+='<div class="intro"><h2>Beslut</h2><p><strong>'+esc(reading['summary'])+'</strong></p>'
    page+=''.join('<p>'+esc(x)+'</p>' for x in reading['method'])
    page+='<div class="scroll"><table><thead><tr><th>Villkor</th><th>Färdiga</th><th>Alla token</th><th>Ord</th></tr></thead><tbody>'
    for arm in arms:
        s=summary['arms'][arm]
        page+='<tr><td>'+esc(reading['arm_titles'][arm])+'</td><td>'+str(s['complete'])+'</td><td>'+str(s['usage']['total_tokens'])+'</td><td>'+str(sum(s['words'].values()))+'</td></tr>'
    page+='</tbody></table></div><details id="reading"><summary>Fullständig läsning och konkreta fynd</summary><ul>'
    page+=''.join('<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in reading['findings'])
    page+='</ul><p>'+esc(reading['scope'])+'</p></details>'
    page+='<details id="pipeline"><summary>Konsekvenser för produktionspipeline</summary>'+''.join('<p>'+esc(x)+'</p>' for x in reading['pipeline'])+'</details>'
    page+='<p>'+esc(reading['inference'])+'</p><p>'+' · '.join('<a href="'+esc(path)+'">'+esc(title)+'</a>' for title,path in reading['links'])+'</p></div>'
    page+=''.join(articles)+'</main></body></html>'
    (run/'report.html').write_text(page)
    verification={'report_sha256':sha(run/'report.html'),'profile_hashes':hashes,'expected':expected,
        'exact_values':sum(len(v) for a in expected.values() for v in a.values()),'quote_checks':quote_count}
    (run/'report_verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in verification.items() if k!='expected'}))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('run',type=Path);args=ap.parse_args();render(args.run)
