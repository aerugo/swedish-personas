"""Complete controls, compositions and allocation attempts, including failures."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import argparse
import html
import json

from prose_assembly_run import read, sha
from experiments.archive.rich_prose_assembly import units, allocation_errors
from rich_writer_interface import FIELD_MAP
from concise_writer_report import values


def esc(value): return html.escape(str(value), quote=True)


def artifacts(run, case):
    ident = case['id']; result = {}
    for arm in ('control', 'assembled'):
        path = run/'arms'/arm/'profiles'/(ident+'.json')
        result[arm] = read(path) if path.exists() else None
    for stage in ('composition','allocation'):
        path = run/'arms/assembled/stages'/ident/(stage+'.json')
        result[stage] = read(path)['result'] if path.exists() else None
    return result


def preview(data):
    if data['assembled']: return values(data['assembled'])
    raw, allocation = data['composition'], data['allocation']
    if not raw or not allocation or allocation_errors(raw, allocation, require_coverage=False): return []
    by_id = {x['id']:x['text'] for x in units(raw)}
    return [(key, label, '\n\n'.join(by_id[i] for i in allocation['falt'][label]))
            for label,key in FIELD_MAP.items()] + [
        ('skills_and_expertise_list','Kunskapslista',', '.join(raw['kunskaper'])),
        ('hobbies_and_interests_list','Intresselista',', '.join(raw['intressen']))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True)
    run = ap.parse_args().run; cases = read(run/'cases.json'); summary = read(run/'summary.json')
    data = {c['id']:artifacts(run,c) for c in cases}
    note = read(run/'editorial_reading.json') if (run/'editorial_reading.json').exists() else None
    hashes = {a:sha(run/'arms'/a/'profiles.jsonl') for a in ('control','assembled')}
    if note:
        assert note['profile_hashes'] == hashes
        for f in note['findings']:
            for ref in f.get('references',[]):
                d=data[ref['id']]
                text = d['composition']['stycken'][ref['paragraph']-1] if ref['arm']=='composition' else d[ref['arm']]['texts'][ref['field']]
                assert ref['quote'] in text, ref
    nav = ' '.join('<a href="#p'+str(i)+'">'+esc(c['source_profile']['base']['name'])+'</a>' for i,c in enumerate(cases,1))
    intro = '<p>Läsning återstår.</p>' if not note else '<p><strong>'+esc(note['summary'])+'</strong></p><ul>'+''.join(
        '<li><strong>'+esc(f['title'])+'</strong> '+esc(f['description'])+'</li>' for f in note['findings'])+'</ul><p>'+esc(note['scope'])+'</p>'
    blocks = []; all_values = []
    for i,c in enumerate(cases,1):
        d=data[c['id']]; base=c['source_profile']['base']; cols=[]
        for arm, label, items in [('control','A · Elva fält skrivna direkt',values(d['control'])),
                ('assembled','B · Prosa fördelad utan omskrivning',preview(d))]:
            all_values.extend([v for _,_,v in items if v])
            status = ''
            if arm=='assembled' and not d['assembled']:
                failure = read(run/'arms/assembled/failures'/(c['id']+'.json'))
                status='<p class="failure">Ofullständig persona. '+esc(failure['error'])+'</p>'
            body=''.join('<section data-field="'+esc(k)+'"><h4>'+esc(t)+'</h4><p>'+esc(v or 'Ingen tilldelad text.')+'</p></section>' for k,t,v in items)
            cols.append('<div class="arm" data-arm="'+arm+'"><h3>'+esc(label)+'</h3>'+status+body+'</div>')
        composition=''
        if d['composition']:
            all_values.extend(d['composition']['stycken'])
            composition='<details class="composition"><summary>Sammanhängande originalprosa före fördelning</summary>'+''.join(
                '<p data-paragraph="'+str(j)+'">'+esc(p)+'</p>' for j,p in enumerate(d['composition']['stycken'],1))+'</details>'
        allocation='<details class="allocation"><summary>Fördelningsbeslut och textenheter</summary><pre>'+esc(json.dumps(d['allocation'],ensure_ascii=False,indent=2))+'</pre>'
        if d['composition']: allocation+=''.join('<p><code>'+esc(x['id'])+'</code> '+esc(x['text'])+'</p>' for x in units(d['composition']))
        allocation+='</details>'
        blocks.append('<article id="p'+str(i)+'"><h2>'+esc(base['name'])+' <small>'+esc(base['age'])+' år</small></h2><div class="pair">'+''.join(cols)+'</div>'+composition+allocation+'</article>')
    usage=summary['usage']
    page='''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Swedish Personas · Prosa före fält</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<style>*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.8rem}h2{font-size:2rem}a{color:#17624e}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm section p,.composition p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small{color:#657066}details{border-top:1px solid #ddd;padding:1rem 0;margin-top:1rem}summary{cursor:pointer;font-weight:600}nav{display:flex;gap:1rem;flex-wrap:wrap}p,li,pre{overflow-wrap:anywhere}pre{white-space:pre-wrap;font-size:.8rem}li{margin:.6rem 0}.failure{padding:.8rem;background:#fff0d3;border-left:4px solid #9b6725}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main><h1>Prosa före fält</h1><p>Tre personer · färdig prosa först · ordagrann fördelning till elva fält</p>'''
    page+='<nav>'+nav+'</nav><div class="intro"><h2>Vad prövas?</h2><p>Kan Gemma skriva mer sammanhängande porträtt om de elva fälten inte behöver fyllas ett i taget? Båda versionerna får exakt samma underlag: fakta, livsanteckningar, arbete, urval, fem breda personlighetsdrag och tio aspekter. A använder den tidigare svenska stilguiden. B behåller dess språk- och källregler men skriver sammanhängande slutprosa. Ett separat anrop fördelar endast textenheternas id; kod kopierar texten utan omskrivning.</p><p>Alla fält måste ha relevant innehåll, och hänvisningar ska fortfarande fungera. Tomma fält är bevarade misslyckanden. Ingen utfyllnad, kritikermodell eller kvalitetsstyrd omskrivning ingår. Fria kompositioner som inte klarar fördelningen är inte färdiga personor.</p><p>Gemma 4 31B · temperatur 0,7 · högst 8 192 utdatatoken för prosan. Fördelning: temperatur 0, högst 3 072 token. '+esc(usage['responses'])+' svar, '+esc(usage['prompt_tokens'])+' indatatoken och '+esc(usage['completion_tokens'])+' utdatatoken. Välkända utvecklingsfall; ingen ny representativ utvärdering.</p><h2>Läsning och beslut</h2>'+intro
    page+='<p><a href="cases.json">Frysta underlag</a> · <a href="manifest.json">Försökskontrakt</a> · <a href="summary.json">Utfall och användning</a> · <a href="execution_verification.json">Kopieringskontroll</a> · <a href="editorial_reading.json">Full läsanteckning</a> · <a href="../gemma_styleguide_v1_8k/report.html">Uppskattat stilprov</a></p></div>'+''.join(blocks)+'</main></body></html>'
    (run/'report.html').write_text(page)
    for v in all_values: assert esc(v) in page
    result={'profile_hashes':hashes,'report_sha256':sha(run/'report.html'), 'exact_text_values':len(all_values),
            'reading_quote_checks':sum(len(f.get('references',[])) for f in (note or {}).get('findings',[]))}
    (run/'report_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
