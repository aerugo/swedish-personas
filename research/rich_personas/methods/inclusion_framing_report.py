"""All paired fields plus a quote-checked editorial reading; no prose edits."""
import argparse
import hashlib
import html
import json
from pathlib import Path
from inclusion_framing_run import ARMS, frozen, read
from rich_writer_interface import FIELD_MAP, LIST_MAP


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def esc(value): return html.escape(str(value), quote=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True)
    run=ap.parse_args().run; _,cases=frozen(run)
    summary=read(run/'summary.json');reading=read(run/'editorial_reading.json')
    profiles={a:{p['id']:p for p in map(json.loads,(run/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in ARMS}
    hashes={a:sha(run/'arms'/a/'profiles.jsonl') for a in ARMS};assert reading['profile_hashes']==hashes
    quotes=0
    for finding in reading['findings']:
        for ref in finding.get('references',[]):
            assert ref['quote'] in profiles[ref['arm']][ref['id']]['texts'][ref['field']]
            quotes+=1
    blocks=[];expected={}
    for i,c in enumerate(cases,1):
        columns=[];expected[c['id']]={}
        for arm,title in (('control','Kontroll: nuvarande signaler'),('inclusion','Kandidat: samma innehåll, färre signaler')):
            p=profiles[arm].get(c['id'])
            items=[] if p is None else [(label,p['texts'][key]) for label,key in FIELD_MAP.items()]
            if p:items += [(label,' · '.join(p[key])) for label,key in LIST_MAP.items()]
            expected[c['id']][arm]=[value for _,value in items]
            body=''.join('<section><h4>'+esc(label)+'</h4><p>'+esc(value)+'</p></section>' for label,value in items)
            if not p:body='<p>Inget färdigt porträtt; se bevarat fel i körningsresultatet.</p>'
            receipt='arms/'+arm+'/stages/'+c['id']+'/prose.attempt1.json'
            columns.append('<div class="arm"><h3>'+esc(title)+'</h3>'+body+'<p><a href="'+receipt+'">Modellanrop och råsvar</a></p></div>')
        base=c['source_profile']['base']
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+str(base['age'])+' år</small></h2><div class="pair">'+''.join(columns)+'</div></article>')
    findings=''.join('<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in reading['findings'])
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Swedish Personas · Innehåll och berättelsens tyngd</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.7rem}h2{font-size:2rem}a{color:#17624e}nav{display:flex;gap:1rem;flex-wrap:wrap}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm section p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small,.meta{color:#657066}p,li{overflow-wrap:anywhere}li{margin:.6rem 0}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main><h1>Vad ska finnas med – och vad får ta över?</h1><p>Tre fiktiva personer · två färska skrivningar var · alla fakta och tio personlighetsaspekter oförändrade</p>'''
    page+='<nav>'+''.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))+'</nav>'
    page+='<div class="intro"><h2>Vad prövas?</h2><p>Båda versionerna får samma faktiska förutsättningar, samtliga vardagsanteckningar och samma valda fakta. Kandidaten får inte anteckningarnas betydelsebetyg, markeringar för möjliga inledningar, urvalsreglernas interna skäl eller en påbjuden bakgrundsingång. Inga anteckningar eller prioriterade fakta väljs bort. Skrivguiden är exakt densamma. Flera signaler ändras samtidigt; försöket isolerar deras samlade effekt.</p>'
    page+='<h2>Läsning och beslut</h2><p><strong>'+esc(reading['summary'])+'</strong></p><ul>'+findings+'</ul><p>'+esc(reading['scope'])+'</p>'
    page+='<h2>Följder för produktionspipeline</h2><p>Denna forskningsvariant ändrar endast skribentens indata, utan extra modellanrop i ett framtida produktionsflöde. Ett införande skulle kräva en versionerad projektion med sparade urvalsbeslut, återskapning av exakt skrivfråga och exportkontroller. Den här jämförelsen ändrar inga produktionsstandarder och är inte en accepterad befolkningsmodell.</p><p>Personlighetens samband med yrke och historia ligger kvar i den separata statistiska modellen. Ovanliga kombinationer bevaras; ingen korrelation förstärks för att göra texten mer dramatisk. Det måste fortfarande gå att skriva en fyllig vardag utan att varje ovanlig uppgift blir en psykologisk förklaring.</p>'
    u=summary['usage'];page+='<p>Gemma 4 31B · temperatur 0,7 · 8 192 utdatatoken · ett försök per skrivning. '+str(u['responses'])+' nya svar, '+str(u['prompt_tokens'])+' indatatoken och '+str(u['completion_tokens'])+' utdatatoken. Inga modellgranskningar eller omskrivningsrundor.</p>'
    page+='<p><a href="manifest.json">Fryst protokoll</a> · <a href="cases.json">Exakta indata och borttagna signaler</a> · <a href="summary.json">Alla utfall</a> · <a href="editorial_reading.json">Textbunden läsning</a> · <a href="../../../research/rich_personas/methods/INCLUSION_FRAMING_PLAN_2026-11-29.md">Förhandsplan</a> · <a href="../../../docs/RICH_PERSONAS_POR.md">Plan of Record</a></p></div>'+''.join(blocks)+'</main></body></html>'
    (run/'report.html').write_text(page)
    result={'report_sha256':sha(run/'report.html'),'profile_hashes':hashes,'expected':expected,
        'exact_values':sum(len(v) for a in expected.values() for v in a.values()),'quote_checks':quotes}
    (run/'report_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='expected'}))


if __name__=='__main__':main()
