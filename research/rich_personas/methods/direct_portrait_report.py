"""Complete paired portraits; source-bound editorial excerpts and exact values."""
import argparse
import hashlib
import html
import json
from pathlib import Path
from direct_portrait_run import ARMS, read, frozen
from rich_writer_interface import FIELD_MAP, LIST_MAP


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def esc(s): return html.escape(str(s), quote=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run',type=Path,required=True)
    run = ap.parse_args().run; _, cases = frozen(run)
    summary = read(run/'summary.json'); reading = read(run/'editorial_reading.json')
    profiles = {arm:{p['id']:p for p in map(json.loads,(run/'arms'/arm/'profiles.jsonl').read_text().splitlines())} for arm in ARMS}
    hashes = {arm:sha(run/'arms'/arm/'profiles.jsonl') for arm in ARMS}
    assert reading['profile_hashes'] == hashes
    quotes = 0
    for finding in reading['findings']:
        for r in finding.get('references',[]):
            assert r['quote'] in profiles[r['arm']][r['id']]['texts'][r['field']]
            quotes += 1
    expected, blocks = {}, []
    for i,c in enumerate(cases,1):
        columns = []; expected[c['id']] = {}
        for arm,title in (('notes','Med livsanteckningar'),('direct','Direkt från grunden')):
            p = profiles[arm].get(c['id']); items = []
            if p:
                items = [(label,p['texts'][key]) for label,key in FIELD_MAP.items()]
                items += [(label,' · '.join(p[key])) for label,key in LIST_MAP.items()]
            body = ''.join('<section><h4>'+esc(label)+'</h4><p>'+esc(value)+'</p></section>' for label,value in items)
            if not p: body = '<p>Inget färdigt porträtt. Se bevarade fel i körningsresultatet.</p>'
            expected[c['id']][arm] = [value for _,value in items]
            receipt = 'arms/'+arm+'/stages/'+c['id']+'/prose.attempt1.json'
            columns.append('<div class="arm"><h3>'+esc(title)+'</h3><p class="meta">'+
                ('Inga tidigare vardagsanteckningar eller föreslagen inledning skickades till skribenten.' if arm=='direct' else 'Hela det tidigare livsutkastet skickades till skribenten.')+
                '</p>'+body+'<p><a href="'+receipt+'">Exakt modellanrop och svar</a></p></div>')
        base=c['source_profile']['base']
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+str(base['age'])+' år</small></h2><div class="pair">'+''.join(columns)+'</div></article>')
    findings=''.join('<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in reading['findings'])
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Swedish Personas · Direkt från grunden</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.7rem}h2{font-size:2rem}a{color:#17624e}nav{display:flex;gap:1rem;flex-wrap:wrap}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm section p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small,.meta{color:#657066}p,li{overflow-wrap:anywhere}li{margin:.6rem 0}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main><h1>Porträtt direkt från grunden</h1><p>Tre fiktiva personer · två färska versioner var · samma fakta och tio personlighetsaspekter</p>'''
    page+='<nav>'+''.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))+'</nav>'
    page+='<div class="intro"><h2>Vad prövas?</h2><p>Kontrollen får tidigare livsanteckningar. Kandidaten får samma fullständiga statistiska ramar, familj, historia, arbete, tio BFAS-aspekter och prioriterade fakta, men inga vardagsanteckningar och ingen föreslagen inledning. Den uppskattade svenska stilguiden är exakt densamma. Även tidigare etablerad fiktion i livets kärna finns kvar; detta är inte ett nytt grundurval.</p><h2>Läsning och beslut</h2><p><strong>'+esc(reading['summary'])+'</strong></p><ul>'+findings+'</ul><p>'+esc(reading['scope'])+'</p>'
    page+='<h2>Följder för produktionspipeline</h2><p>Den prövade vägen skulle låta en enda skribent utveckla vardagsdetaljer och de elva texterna från den gemensamma grunden. Ett framtida införande måste först skapa den grunden utan att generera de anteckningar som sedan tas bort, bevara samtliga källbegränsningar och anpassa exportens spårbarhet. Inga produktionsstandarder ändras av detta försök.</p><p>Samband mellan personlighet och livsutfall hör fortsatt till den kalibrerade statistiska modellen. De ska ändra sannolikheter, behålla variation inom grupper och lämna utrymme för ovanliga kombinationer. De blir inte krav på förklaringar i texten. Yrkeslänken är experimentell; inget nytt samband mellan kriminalhistorik och personlighet aktiveras här.</p>'
    u=summary['usage']; page+='<p>Gemma 4 31B · temperatur 0,7 · 8 192 utdatatoken per anrop · ett försök. '+str(u['responses'])+' svar, '+str(u['prompt_tokens'])+' indatatoken och '+str(u['completion_tokens'])+' utdatatoken. Inga nya modellgranskningar eller omskrivningsrundor.</p>'
    page+='<p><a href="manifest.json">Fryst protokoll</a> · <a href="cases.json">Alla indata och borttaget material</a> · <a href="summary.json">Samtliga utfall</a> · <a href="editorial_reading.json">Exakt textbunden läsning</a> · <a href="source_reading.json">Faktakontrollens belägg</a> · <a href="../../../research/rich_personas/methods/DIRECT_PORTRAIT_PLAN_2026-11-29.md">Förhandsplan</a> · <a href="../../../docs/RICH_PERSONAS_POR.md">Plan of Record</a></p></div>'+''.join(blocks)+'</main></body></html>'
    (run/'report.html').write_text(page)
    result={'report_sha256':sha(run/'report.html'),'profile_hashes':hashes,'expected':expected,
        'exact_values':sum(len(v) for arms in expected.values() for v in arms.values()),'quote_checks':quotes}
    (run/'report_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='expected'}))


if __name__=='__main__': main()
