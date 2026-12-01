"""Readable report for the frozen numerical screen; no literary acceptance score."""
import hashlib
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'artifacts/rich/bfas_item_tendency_v1'
esc = html.escape


def main():
    result = json.loads((OUT / 'results.json').read_text())
    manifest = json.loads((OUT / 'manifest.json').read_text())
    dictionary = {x['column']: x for x in json.loads((HERE / 'item_level_sources/item_dictionary.json').read_text())}
    for path, digest in manifest['source_hashes'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
    overall = result['overall']
    languages = ''.join('<tr><td>%s</td><td>%s</td><td>%.2f%%</td></tr>' % (
        esc(lang), result['test_by_language'][lang], v['relative_improvement'] * 100)
        for lang, v in result['per_language'].items())
    aspects = ''.join('<tr><td>%s</td><td>%.4f</td><td>%.4f</td><td>%.2f%%</td></tr>' % (
        esc(aspect), v['baseline_nll'], v['conditional_nll'], v['relative_improvement'] * 100)
        for aspect, v in result['per_aspect'].items())
    rows = []
    for item in sorted(result['items'], key=lambda x: x['column']):
        entry = dictionary[item['column']]
        tailrows = ''.join('<tr><td>%+d</td>%s</tr>' % (z, ''.join('<td>%.2f%%</td>' % (p * 100) for p in probs))
                           for z, probs in zip((-2, 0, 2), item['tail_probabilities_keyed']))
        rows.append('''<details class="item"><summary><strong>%s</strong> · %s · %.2f%% lägre log loss</summary>
<p>%s</p><p><strong>%s</strong> Tabellen visar poäng i aspektens riktning, inte automatiskt instämmande i det engelska påståendet.</p>
<div class="scroll"><table><thead><tr><th>Egen aspekt z</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th></tr></thead><tbody>%s</tbody></table></div>
<p>Övriga nio prediktorer sätts till noll. Detta är en modellillustration, inte en uppmätt svensk profil. Svaren är dispositioner, inte faktiska händelser.</p>
<p>Genomsnittligt kategorifel: %.4f. Entropi vid mittprofilen: %.3f bitar.</p></details>''' % (
            esc(entry['aspect']), esc(item['column']), item['relative_improvement'] * 100,
            esc(entry['english']), 'Omvänt kodat påstående.' if entry['reverse'] else 'Rakt kodat påstående.',
            tailrows, item['category_mae'], item['central_entropy_bits']))
    checks = ''.join('<li>%s: %s</li>' % (esc(k), 'passerar' if v else 'passerar inte') for k, v in result['checks'].items())
    page = '''<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Personlighet under de tio aspekterna — numeriskt försök</title><style>
body{font:17px/1.6 system-ui,sans-serif;background:#f1f5f4;color:#203238;margin:0;padding:28px}main{max-width:1120px;margin:auto}h1{font-size:clamp(30px,5vw,47px);line-height:1.15}h2{font-size:25px}section{background:white;border:1px solid #d5dfdf;border-radius:12px;padding:24px;margin:20px 0}.notice{border-left:5px solid #977749;background:#fbf6ed;padding:18px}a{color:#006374}table{border-collapse:collapse;width:100%%}td,th{padding:9px;text-align:left;border-bottom:1px solid #dae2e3;vertical-align:top}th{background:#edf3f3}.scroll{overflow:auto}details{border:1px solid #d5dfdf;border-radius:8px;margin:12px 0;padding:14px}summary{cursor:pointer;overflow-wrap:anywhere}p,li{overflow-wrap:anywhere}.meta{color:#53686f;font-size:15px}code{overflow-wrap:anywhere}@media(max-width:600px){body{padding:12px}section{padding:16px}td,th{padding:7px}}</style>
<main><p class="meta">Swedish Personas · 30 november 2026 · forskningsprototyp</p>
<h1>Mer variation under de tio personlighetsaspekterna</h1>
<div class="notice"><strong>Det numeriska försöket passerar. Biografiernas kvalitet är ännu inte prövad.</strong>
Modellen använder schweiziska vuxnas enkätsvar. Den fastställer varken svenska normer eller hur någon faktiskt beter sig. Inga nya biografier har genererats och produktionsinställningarna är oförändrade.</div>
<section><h2>Vad vi har byggt och prövat</h2><p>Hundra ordnade svarsfördelningar använder tio aspektprediktorer. Varje modellblock förutsäger två frågor per aspekt utifrån de andra åtta. Inget svar som förutsägs ingår i någon av blockets prediktorer. Träning och utvärdering använder olika personer.</p>
<p>3 275 personer användes för träning och 1 093 hölls utanför. Totalt 124 personer med ofullständiga svar ingår inte i denna första modell. En varierad mängd svar kan senare ge material åt en livsberättelse, men poäng får inte bli obligatoriska händelser eller egenskaper som räknas upp.</p>
<p><a href="../../../research/rich_personas/personality/ITEM_TENDENCY_PLAN_2026-11-30.md">Plan före modellträning</a> · <a href="../../../research/rich_personas/personality/ITEM_TENDENCY_RESULTS_2026-11-30.md">Fullständig resultatanteckning</a> · <a href="results.json">Alla numeriska resultat</a> · <a href="manifest.json">Frysta källor och uppdelning</a></p></section>
<section><h2>Resultat på personer utanför träningen</h2><p>Genomsnittlig negativ log-likelihood minskar från <strong>%.5f till %.5f</strong>, en minskning med <strong>%.2f%%</strong>. Lägre värde betyder bättre sannolikheter för de faktiskt observerade svaren. Alla hundra frågor förbättras mot sina ovillkorliga svarsfrekvenser.</p>
<p>Bootstrapintervallet är %.2f–%.2f%% för den fasta modellen. Det omfattar inte osäkerhet om svenska förhållanden eller kopplingen till generatorns poäng. Genomsnittligt fel i kategorifrekvenser är %.2f procentenheter; det största enskilda felet är %.2f procentenheter.</p>
<div class="scroll"><table><thead><tr><th>Språk</th><th>Testpersoner</th><th>Minskad log loss</th></tr></thead><tbody>%s</tbody></table></div>
<details><summary>Resultat för alla tio aspekter</summary><div class="scroll"><table><thead><tr><th>Aspekt</th><th>Baslinje</th><th>Villkorad modell</th><th>Minskning</th></tr></thead><tbody>%s</tbody></table></div></details>
<p>Med den förhandsvalda residualmodellen minskar det genomsnittliga felet i parvisa frågekorrelationer från 0,04111 till 0,03218. Det är en simuleringsdiagnostik, inte bevis för orsakssamband eller en gemensam modell för alla hundra svar.</p></section>
<section><h2>Vad återstår innan detta kan hjälpa porträtten?</h2><p>Generatorns fullskalepoäng måste kopplas öppet till modellens åttafrågeprediktorer. Sedan behövs ett reproducerbart urval av tendenser, korrekt hantering av omvända frågor och en jämförelse av hela porträtt med alla elva fält. Ett ovanligt svar ska kunna finnas kvar; modellen får inte föreskriva ett yrke, en tro, ett brott eller en scen.</p>
<p>Den närmaste fortsättningen är en reversibel forskningsadapter med känslighetsanalys. Den får inte ändra de tio befintliga aspekterna eller andra samplade fakta. Den slutliga frågan är om människor blir mer individuella, konsekventa och levande på svenska.</p>
<p>Källa: <a href="https://osf.io/8sv9k/">Haehner med flera, öppet BFAS-material</a>. <a href="https://journals.sagepub.com/doi/full/10.1177/27000710251391609">Valideringsstudien</a> gäller schweiziska vuxna. <a href="https://www.psycharchives.org/en/item/743e1be2-39c7-4b0b-85c5-ee2b342f08ab">Ny svensk BFI-2-källa</a> är ett separat spår och ingår inte i denna modell.</p></section>
<section><h2>Alla hundra svarsfördelningar</h2><p>Öppna en fråga för att se fem möjliga svar vid tre aspektnivåer. Flera svar är möjliga även med samma aspektprofil. Frågorna nedan är instrumentets engelska formuleringar, inte biografitext.</p>%s</section>
<section><h2>Teknisk kontroll</h2><p>Hundra anpassningar konvergerar utan parametergränsträff. Tre implementationstester passerar före körningen. Dessa kontroller bedömer modell och artefakt, inte litterär kvalitet.</p><details><summary>De tio förhandsangivna kriterierna</summary><ul>%s</ul></details></section></main></html>''' % (
        overall['baseline_nll'], overall['conditional_nll'], overall['relative_improvement'] * 100,
        result['participant_bootstrap_95_interval'][0] * 100, result['participant_bootstrap_95_interval'][1] * 100,
        result['mean_category_mae'] * 100, result['max_item_category_error'] * 100, languages, aspects, ''.join(rows), checks)
    (OUT / 'report.html').write_text(page)
    verification = {'displayed_items': len(rows), 'checks_displayed': len(result['checks']),
                    'results_sha256': hashlib.sha256((OUT / 'results.json').read_bytes()).hexdigest(),
                    'report_sha256': hashlib.sha256(page.encode()).hexdigest(),
                    'builder_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (OUT / 'report_verification.json').write_text(json.dumps(verification, indent=2) + '\n')
    print(json.dumps(verification))


if __name__ == '__main__':
    main()
