"""Display every paired output without modifying its text or source record."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_report import render_report

RUN=ROOT/'artifacts/rich/gemma_timeline_view_pair3'
SOURCE=ROOT/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
profiles=[json.loads(s) for s in (RUN/'profiles.jsonl').read_text().splitlines()]
manifest=json.loads((RUN/'manifest.json').read_text())
reading=json.loads((RUN/'editorial_reading.json').read_text())
assert hashlib.sha256((RUN/'profiles.jsonl').read_bytes()).hexdigest()==reading['profiles_jsonl_sha256']
data={'profiles':profiles,'manifest':{**manifest,'n':6,'recipe':manifest['version'],'stage_scope':'writer_only'},
      'summary':json.loads((RUN/'summary.json').read_text()),
      'registry':json.loads((SOURCE/'registry.json').read_text()),
      'failures':[],'sampled':[],'editorial_reading':reading}
html=render_report(data)
labels={'control':'Kontroll · oförändrat underlag','elapsed_time':'Kandidat · beräknade tidsavstånd'}
for i,p in enumerate(profiles):
    marker='<span class="eyebrow">Fiktiv person '+str(i+1)+'</span>'
    assert html.count(marker)==1
    html=html.replace(marker,'<span class="eyebrow">'+escape(p['base']['name']+' · '+labels[p['experiment_arm']])+'</span>')
    name=p['life_record'].get('preferred_name') or p['base']['name']
    nav='href="#person-'+str(i)+'"><strong>'+escape(name)+'</strong>'
    assert html.count(nav)==1
    short='kontroll' if p['experiment_arm']=='control' else 'tidsstöd'
    html=html.replace(nav,'href="#person-'+str(i)+'"><strong>'+escape(name+' · '+short)+'</strong>')
html=html.replace('>6 av 6 personer</p>','>6 av 6 porträttversioner</p>')
html=html.replace("people.length + ' personer'", "people.length + ' porträttversioner'")
notice=('<div class="notice"><strong>Tre personer, två färska versioner var.</strong> '
        'Kontroll och kandidat visas direkt efter varandra. Kandidaten ändrar endast '
        'visningen av tidslinjen; fakta, livsanteckningar, prioriteringar och tio aspekter '
        'är desamma. Sex svar, 143 818 nya token. Tidsstödet förs inte vidare: båda '
        'Christer-texterna utelämnar flyttiden och ingen klar helhetsvinst visas. '
        '<a href="#editorial-reading">Läs bedömningen</a>.</div>')
marker='<nav class="top-links" aria-label="Rapportavsnitt">'
assert html.count(marker)==1;html=html.replace(marker,notice+marker)
marker='<h2>Vad ändras i produktionsflödet?</h2>'
extra=('<h3>Beslut från detta försök · PoR v1.73</h3><p>Ingen ny produktionsinställning '
       'aktiveras. Den fristående forskningsvyn räknar ungefärliga tidsavstånd från '
       'redan etablerade åldrar, utan nya datum eller livshändelser. Fem tester passerar, '
       'men nyttan i fullständiga biografier är inte visad. Den tidigare kompletta '
       'tolvpersoners körningen och exporten behålls oförändrade.</p>'
       '<p>Den kalibrerade gemensamma fördelningen och alla tio aspekter ligger kvar. '
       'En statistisk association ska påverka sannolikheter och bevara individuell '
       'variation; den kräver ingen psykologisk förklaring eller särskild scen i '
       'texten. Nästa arbete skiljer på narrativa prioriteringar och hur material '
       'faktiskt återges, med plats för både vardag och ovanliga liv.</p>'
       '<ol>'+''.join('<li>'+escape(s)+'</li>' for s in reading['next_steps'])+'</ol>'
       '<p><a href="editorial_reading.json">Full läsning och exakta citat</a> · '
       '<a href="summary.json">Genomförande och token</a> · '
       '<a href="../integrated_error_trace_v1/audit.json">Fyra källbundna felspår</a> · '
       '<a href="../../../research/rich_personas/methods/TIMELINE_VIEW_RESULTS_2026-11-29.md">Resultat och begränsningar</a> · '
       '<a href="../gemma_integrated30_fresh12_budget_recovered/report.html">Den kompletta tolvpersoners körningen</a></p>')
assert html.count(marker)==1;html=html.replace(marker,marker+extra)
(RUN/'report.html').write_text(html)
print(json.dumps({'portraits':len(profiles),'html_sha256':hashlib.sha256(html.encode()).hexdigest(),'bytes':len(html.encode())}))
