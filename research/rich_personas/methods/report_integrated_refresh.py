"""Render unchanged fresh portraits with visible checkpoint-specific changes."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'src'))
from rich_report import load_run, render_report

RUN = ROOT/'artifacts/rich/gemma_integrated30_fresh12_scope2'
data = load_run(RUN)
reading = data['editorial_reading']
audit = json.loads((RUN/'execution_audit.json').read_text())
html = render_report(data)
marker = '<h2>Vad ändras i produktionsflödet?</h2>'
assert html.count(marker) == 1
extra = ('<h3>Beslut från detta försök</h3>'
    '<p>PoR v1.71. Personlighet och livsutfall samplas ur en kalibrerad gemensam fördelning. '
    'Redan tilldelade fakta behålls; nya utfall är slumpdragningar. Alla tio aspekter finns kvar, '
    'med uttrycklig instrumentkoppling och separat åldersproveniens. Den nya versionen ändrar '
    'proveniens, inte poängen. Ingen ny svensk aspektnorm eller personlighetseffekt för ett '
    'enskilt brott påstås.</p>'
    '<p>Den faktiska körningen gav 11 av 12 kompletta personer. Alla 55 skickade anrop har '
    'sparade svar; 910 959 token, inga väntande anrop. Ett ytterligare reparationsanrop '
    'stoppades före dispatch av kontextbudgeten. Hela kohortens export avvisades. '
    'Det är utvecklingsresultat, inte ett godkänt produktionsrecept.</p>'
    '<ol>'+''.join('<li>'+escape(s)+'</li>' for s in reading['next_steps'])+'</ol>'
    '<p><a href="execution_audit.json">Körnings- och exportkontroll</a> · '
    '<a href="editorial_reading.json">Läsning och exakta textreferenser</a> · '
    '<a href="../../../research/rich_personas/methods/INTEGRATED_REFRESH_RESULTS_2026-11-29.md">Resultat och begränsningar</a></p>')
html = html.replace(marker, marker+extra)
(RUN/'report.html').write_text(html, encoding='utf-8')
print(json.dumps({'profiles':len(data['profiles']), 'html_sha256':hashlib.sha256(html.encode()).hexdigest(), 'bytes':len(html.encode())}))
