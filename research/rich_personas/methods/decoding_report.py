"""Display the complete four-condition Gemma decoding experiment."""
import argparse
import json
from pathlib import Path
from material_position_report import render, esc

ARMS = ("control", "temperature_1", "thinking", "thinking_temperature_1")
LABELS = {"control": "A · Temperatur 0,7 · tänkläge av",
          "temperature_1": "B · Temperatur 1,0 · tänkläge av",
          "thinking": "C · Temperatur 0,7 · tänkläge på",
          "thinking_temperature_1": "D · Temperatur 1,0 · tänkläge på"}
PIPELINE = [
    '<section id="pipeline"><h2>Vad prövas i produktionskedjan?</h2>',
    '<p>Samma fyra liv skrivs med fyra inställningar. A och C jämför tänkläge vid temperatur 0,7; B och D gör samma jämförelse vid 1,0. A och B jämför temperatur utan tänkläge; C och D jämför temperatur med tänkläge. Stilguiden, hela personunderlaget, ordningen och formatet är identiska inom varje person.</p>',
    '<p>Den uttryckliga parametern chat_template_kwargs.enable_thinking används i båda lägena. Ett separat prov på samma endpoint visade redovisad resonemangsaktivitet när den sattes till true. Här mäts aktivitet, kostnad och sluttext på nytt. Modellen är nvidia/google/gemma-4-31b-it. Gränsen 8 192 utdata-tokens gäller även när modellen använder en del av utrymmet för resonemang.</p>',
    '<p>Det tillkommer ingen separat granskare, redigerare eller ny livsgenerering. Tänkläget kan ändå öka tokenåtgång och svarstid inom skrivarens enda anrop. Därför räcker inte bättre enskilda meningar: hela porträttets prosa, detaljrikedom, källtrogenhet och faktiska kostnad ska bedömas tillsammans. Modellens interna resonemang visas inte som biografitext.</p>',
    '<p>Det här är ett utvecklingsprov med tidigare använda personer, inte ett representativt stickprov. Historiska underlag är bevarade med sina kända begränsningar. En uppskattad formulering eller en variant som fungerar för en enda person räcker inte för ett nytt standardläge.</p>',
    '<p>Beslutet är att behålla den uppskattade v1-stilguiden. Nästa bredare kontroll ska pröva den samlade produktionskedjan på nya personer, med riktade rättningar av källbetydelser och motsägande livsuppgifter. Den behöver inte invänta ännu en bättre prompt. Vi ska fortfarande bevara värme, relationer och vardagsfiktion; detta försök motiverar varken mer obligatoriska ämnen eller en extra redigeringsrunda.</p>',
    '<p>Den bredare kedjan samplar en statistisk person, hushåll och källbundna livskomponenter. En kort trovärdighetsklassificering öppnar för dokumenterade ändringar bara vid lägsta betyget. Gemensam familj, historia och arbete ger kontinuitet, medan förenlig vardagsfiktion ger handlingsutrymme. Ett reproducerbart urval varierar berättelsens ämnen och prioriterar ovanliga förhållanden. Den svenska skribenten utvecklar sedan alla elva fält och två listor. Samplad egenskap, vald prioritet och faktisk återgivning behöver granskas var för sig.</p>',
    '<p><a href="../../../docs/RICH_PERSONAS_POR.md">Plan med krav och kvarstående arbete</a> · <a href="../gemma_explicit_mode_probe_v1/summary.json">Separat kontroll av tänkläget</a></p>'
]


def cost_table(run):
    path = Path(run) / "input_receipt_usage_audit.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())["by_arm"]
    out = ['<h3>Läsning av hela porträttet</h3><ul>',
           '<li><strong>Stig:</strong> C och D har små fördelar i handlingar och familjekontakt. Ingen förbättrar tydligt den ursprungliga uppskattade v1-texten.</li>',
           '<li><strong>Asha:</strong> ingen tydlig vinnare. Relationen till Leo och flera konkreta barndetaljer finns i alla fyra.</li>',
           '<li><strong>Caroline:</strong> en måttlig preferens för C:s inledning med barnen och katterna. Skillnaden är begränsad; D ändrar felaktigt flyttens tidpunkt.</li>',
           '<li><strong>Matilda:</strong> ingen tydlig helhetsvinst. Alla behåller användbart material men tillför ofta berömmande tolkningar. B återinför ett osäkert skolstadium.</li></ul>',
           '<h3>Uppmätt resursåtgång</h3><div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr>']
    out += ['<th style="text-align:left;padding:8px;border-bottom:1px solid #cad3c6">' + h + '</th>' for h in (
        'Inställning', 'Svar', 'Indata', 'Utdata', 'Varav resonemang', 'Summerade anropssekunder', 'Medianord')]
    out += ['</tr></thead><tbody>']
    for arm in ARMS:
        d = data[arm]
        values = [LABELS[arm], d['received_responses'], d['input_tokens'], d['output_tokens'],
                  d['reported_reasoning_tokens'], round(d['elapsed_seconds'], 1), d['median_text_words']]
        out += ['<tr>' + ''.join('<td style="padding:8px;border-bottom:1px solid #e0e5db">' + esc(v) + '</td>' for v in values) + '</tr>']
    out += ['</tbody></table></div><p class="meta">Utdata inkluderar redovisade resonemangs-tokens. Sekunderna är summan av anropens svarstider, inte förfluten körtid eller ett isolerat hastighetstest. Ord räknas över de elva sluttexterna; fler ord betyder inte automatiskt ett bättre porträtt.</p>']
    return ''.join(out)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    render(args.run, arms=ARMS, labels=LABELS,
           title="Gemmas inställningar · fyra liv, fyra versioner",
           heading="Kan Gemmas inställningar ge bättre svenska porträtt?",
           intro="Fyra personer, fyra versioner var. Alla elva textfält och båda listorna visas oförändrade. Vi varierar temperatur och uttryckligt tänkläge; samma liv och samma svenska stilguide ligger bakom varje persons fyra porträtt.",
           pipeline_html=PIPELINE, result_html=cost_table(args.run))
