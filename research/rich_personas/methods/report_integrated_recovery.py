"""Render exact recovered outputs with explicit recovery and pipeline decisions."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_report import load_run, render_report

RUN = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
data = load_run(RUN)
reading = data['editorial_reading']
html = render_report(data)
marker = '<h2>Vad ändras i produktionsflödet?</h2>'
assert html.count(marker) == 1
extra = ('<h3>Beslut efter återhämtningen · PoR v1.72</h3>'
    '<p>Personlighet och livsutfall samplas ur en kalibrerad gemensam fördelning. '
    'Redan tilldelade fakta ligger fast; nya utfall dras slumpmässigt ur sina villkorliga '
    'sannolikheter. Alla tio aspekter och individuell restvariation behålls. '
    'Sambandens källor, definitioner, osäkerhet och importerade antaganden sparas. '
    'Det innebär varken en deterministisk yrkesprofil eller en obligatorisk psykologisk '
    'förklaring till ett brott. Förekomst, omnämnande och berättarvikt granskas separat.</p>'
    '<p><strong>Genomfört i denna körning:</strong> två exakta basreferenser återställs '
    'utan ändrade sakuppgifter. Den uttryckliga budget-canonical-inställningen behåller '
    'fullt underlag för elva personer och väljer befintlig kanonisk presentation för '
    'Marias annars för stora skrivaranrop. Alla statistiska rader, livsanteckningar, '
    'familje- och arbetsuppgifter samt 8 192 möjliga utdata-token finns kvar. '
    'Valet loggas och rekonstrueras vid export. Detta är en kapacitetslösning; '
    'någon stilförbättring från den ändrade presentationen är inte visad.</p>'
    '<p>67 fokuserade tester passerar. 55 sparade svar återanvänds och ett nytt '
    'skrivaranrop använder 24 273 token. Alla tolv personer är kompletta. '
    'Utvecklingsexporten innehåller 132 fält, 24 listor och sex arbetsprofiler utan '
    'bortfall. De tidigare elva porträtten är oförändrade och de tidigare '
    'misslyckade körningarna ligger kvar. Inget produktionsrecept är godkänt.</p>'
    '<ol>' + ''.join('<li>' + escape(s) + '</li>' for s in reading['next_steps']) + '</ol>'
    '<p><a href="execution_audit.json">Körnings- och exportkontroll</a> · '
    '<a href="editorial_reading.json">Läsning och exakta textreferenser</a> · '
    '<a href="../../../research/rich_personas/methods/BASE_REFERENCE_RECOVERY_RESULTS_2026-11-29.md">Resultat och begränsningar</a> · '
    '<a href="development_export/personas.parquet">Utvecklingsexport</a></p>')
html = html.replace(marker, marker + extra)
hero = '<nav class="top-links" aria-label="Rapportavsnitt">'
notice = ('<div class="notice"><strong>Återhämtning av samma tolv utvecklingspersoner.</strong> '
          'Elva porträtt återanvänds exakt; Maria Wallins text är ny. Hela kohorten har '
          'exporterats, men språk, berättarvariation och kontinuitet är ännu inte godkända. '
          '<a href="#editorial-reading">Läs bedömningen</a>.</div>')
assert html.count(hero) == 1
html = html.replace(hero, notice + hero)
(RUN / 'report.html').write_text(html, encoding='utf-8')
print(json.dumps({'profiles':len(data['profiles']), 'html_sha256':hashlib.sha256(html.encode()).hexdigest(), 'bytes':len(html.encode())}))
