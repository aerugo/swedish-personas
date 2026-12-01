"""Display every paired output without modifying its text or source record."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_report import render_report

RUN=ROOT/'artifacts/rich/gemma_priority_refs_pair3'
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
labels={'control':'Kontroll · oförändrat underlag','passage_refs':'Kandidat · referenser till valt livsmaterial'}
for i,p in enumerate(profiles):
    marker='<span class="eyebrow">Fiktiv person '+str(i+1)+'</span>'
    assert html.count(marker)==1
    html=html.replace(marker,'<span class="eyebrow">'+escape(p['base']['name']+' · '+labels[p['experiment_arm']])+'</span>')
    name=p['life_record'].get('preferred_name') or p['base']['name']
    nav='href="#person-'+str(i)+'"><strong>'+escape(name)+'</strong>'
    assert html.count(nav)==1
    short='kontroll' if p['experiment_arm']=='control' else 'livsprioritet'
    html=html.replace(nav,'href="#person-'+str(i)+'"><strong>'+escape(name+' · '+short)+'</strong>')
html=html.replace('>6 av 6 personer</p>','>6 av 6 porträttversioner</p>')
html=html.replace("people.length + ' personer'", "people.length + ' porträttversioner'")
notice=('<div class="notice"><strong>Tre personer, två färska versioner var.</strong> '
        'Kontroll och kandidat visas direkt efter varandra. Kandidaten lägger endast '
        'referenser till redan valt livsmaterial i prioriteringslistan. Fakta, '
        'urvalsbeslut, anteckningar och personlighetsmått är oförändrade. '
        'Sex svar, 113 522 nya token. En klar relativ helhetsvinst, en blandad '
        'jämförelse och en kontinuitetsförsämring: vyn förs inte vidare. '
        '<a href="#editorial-reading">Läs bedömningen</a>.</div>')
marker='<nav class="top-links" aria-label="Rapportavsnitt">'
assert html.count(marker)==1;html=html.replace(marker,notice+marker)
marker='<h2>Vad ändras i produktionsflödet?</h2>'
extra=('<h3>Beslut från detta försök · PoR v1.74</h3><p>Ingen ny produktionsinställning '
       'aktiveras. Forskningsvyn återger befintliga prioriteringar som referenser '
       'utan nya fakta, sannolikheter, livsnoter eller modellsteg. Fem tester '
       'passerar och alla tolv arkiverade indata kan återställas exakt. '
       'Förhandskravet på två tydliga helhetsvinster utan materiell försämring '
       'uppfylls inte. Den kompletta tolvpersoners körningen och exporten behålls.</p>'
       '<p>Personlighet och livsförhållanden ska samplas ur samma kalibrerade '
       'gemensamma fördelning: villkorade sannolikheter och individuell variation, '
       'inte typiska personer eller en kvot av undantag. Alla tio tillämpliga '
       'aspekter behålls. Statistiskt samspel, narrativ inkludering, kontinuitet '
       'och litterär kvalitet bedöms var för sig.</p>'
       '<ol>'+''.join('<li>'+escape(s)+'</li>' for s in reading['next_steps'])+'</ol>'
       '<p><a href="editorial_reading.json">Full läsning och exakta citat</a> · '
       '<a href="summary.json">Genomförande och token</a> · '
       '<a href="../priority_signal_audit_v1/audit.json">Prioriteternas väg till skrivaren</a> · '
       '<a href="../../../research/rich_personas/methods/PRIORITY_REFERENCE_RESULTS_2026-11-29.md">Resultat och begränsningar</a> · '
       '<a href="../gemma_integrated30_fresh12_budget_recovered/report.html">Den kompletta tolvpersoners körningen</a></p>')
assert html.count(marker)==1;html=html.replace(marker,marker+extra)
(RUN/'report.html').write_text(html)
print(json.dumps({'portraits':len(profiles),'html_sha256':hashlib.sha256(html.encode()).hexdigest(),'bytes':len(html.encode())}))
