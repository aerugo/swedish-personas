"""Evidence-bound side-by-side report for the fixed-life priority comparison."""
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'artifacts/rich/gemma_reliability24_fresh3'
RUN = ROOT / 'artifacts/rich/gemma_low_pressure25_fixed2'
IDS = ('e48a2cc6f4c1d5b9132e494fe39b6f14', 'bb5ca2fa9dc5aaedc7a68cdfeaf8d0d4')
FIELDS = (('persona', 'Porträtt'), ('cultural_background', 'Bakgrund och sammanhang'),
          ('professional_persona', 'Arbetsliv och vardag'), ('skills_and_expertise', 'Kunskaper och färdigheter'),
          ('hobbies_and_interests', 'Intressen'), ('career_goals_and_ambitions', 'Planer och ambitioner'),
          ('sports_persona', 'Rörelse och idrott'), ('arts_persona', 'Konst och kultur'),
          ('travel_persona', 'Resor och utflykter'), ('culinary_persona', 'Mat och måltider'),
          ('healthcare_persona', 'Hälsa och omsorg'))
LISTS = (('skills_and_expertise_list', 'Kunskapslista'), ('hobbies_and_interests_list', 'Intresselista'))

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def e(value): return html.escape(str(value), quote=True)

def prose(value):
    return ''.join('<p>' + e(p) + '</p>' for p in value.split('\n\n') if p.strip())

def main():
    original = {ident: json.loads((BASE / 'profiles' / (ident + '.json')).read_text()) for ident in IDS}
    variant = {ident: json.loads((RUN / 'profiles' / (ident + '.json')).read_text()) for ident in IDS}
    inputs = {ident: json.loads((RUN / 'inputs' / (ident + '.json')).read_text()) for ident in IDS}
    for ident in IDS:
        assert len(original[ident]['texts']) == len(variant[ident]['texts']) == 11
        assert set(original[ident]['texts']) == set(variant[ident]['texts']) == {k for k, _ in FIELDS}
        for key, _ in LISTS:
            assert original[ident][key] and variant[ident][key]
        assert inputs[ident]['base_sha256'] == hashlib.sha256(json.dumps(original[ident]['base'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    assert 'Leo och Saga' in original[IDS[0]]['texts']['persona']
    assert 'Leo och Saga' not in ' '.join(variant[IDS[0]]['texts'].values())
    assert 'resa 2022' in original[IDS[0]]['life_record']['details'][27]['text'] or any('resa 2022' in x['text'] for x in original[IDS[0]]['life_record']['details'])
    findings = [
        {'person': 'Jenny', 'judgment': 'Originalet föredras', 'evidence': 'Varianten tappar Leo och Saga vid namn och deras gemensamma läsning. Den öppnar med generiska ord om balans och glädje, lägger till rutinmässiga nej-svar och gör fortfarande ett källår från 2022 till hennes egen semester.'},
        {'person': 'Emma', 'judgment': 'Originalet föredras', 'evidence': 'Varianten är längre och nämner brädspel och religion, men öppnar med generiska ord om balans och styrka. Den gör en ganska viktig tro till livskompass, härleder stress till arbetet och kallar alkoholfrihet senaste året en nykter livsstil. Giftermål och ensamboende saknar fortfarande mänskligt sammanhang.'},
    ]
    sections = []
    for ident in IDS:
        a,b,x = original[ident],variant[ident],inputs[ident]
        name = a['base']['name']
        sections.append('<section class="person" id="' + e(ident) + '"><h2>' + e(name) + '</h2><p class="stats">Priority facts ' + e(x['original_anchor_count']) + ' → ' + e(x['variant_anchor_count']) + '; priority passages ' + e(x['original_passage_count']) + ' → ' + e(x['variant_passage_count']) + '; words ' + e(sum(len(t.split()) for t in a['texts'].values())) + ' → ' + e(sum(len(t.split()) for t in b['texts'].values())) + '.</p>')
        for key,label in FIELDS:
            sections.append('<div class="field"><h3>' + e(label) + '</h3><div class="pair"><div><h4>Original 0.24</h4>' + prose(a['texts'][key]) + '</div><div><h4>Fewer priorities</h4>' + prose(b['texts'][key]) + '</div></div></div>')
        for key,label in LISTS:
            sections.append('<div class="field"><h3>' + e(label) + '</h3><div class="pair"><div><h4>Original 0.24</h4><ul>' + ''.join('<li>' + e(v) + '</li>' for v in a[key]) + '</ul></div><div><h4>Fewer priorities</h4><ul>' + ''.join('<li>' + e(v) + '</li>' for v in b[key]) + '</ul></div></div></div>')
        sections.append('</section>')
    page = '''<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Färre prioriteringar: Jenny och Emma</title><style>
:root{font-family:system-ui,sans-serif;color:#20312c;background:#f4f2ea}body{margin:0 auto;max-width:1480px;padding:3rem 2rem}h1,h2,h3{font-family:Georgia,serif}h1{font-size:clamp(2.4rem,6vw,4.7rem);line-height:1.06}h2{font-size:2.6rem}h3{font-size:1.5rem}p{line-height:1.65}a{color:#136955}.lead{max-width:920px;font-size:1.15rem}.notice{background:#fff4da;border-left:4px solid #aa7930;padding:1rem 1.4rem;margin:2rem 0}.person{margin:4rem 0}.stats{color:#53615a}.field{border-top:1px solid #c7cec8;padding:1.2rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:1.2rem}.pair>div{background:white;border-radius:10px;padding:1.1rem 1.4rem}.pair h4{margin:.1rem 0 1rem;color:#176453}.pair p{font-family:Georgia,serif;font-size:1.05rem}.pair ul{line-height:1.6}details{background:#fff;padding:1rem;margin:1rem 0}summary{cursor:pointer;font-weight:600}@media(max-width:760px){body{padding:1.1rem}.pair{grid-template-columns:1fr}.pair>div{padding:1rem}h1{font-size:2.5rem}}
</style><body><p>SWEDISH PERSONAS · KONTROLLERAT UTVECKLINGSFÖRSÖK</p><h1>Färre prioriteringar gör inte porträtten bättre</h1><p class="lead">Två färdiga personer skrevs om från exakt samma grundfakta, komponenter, livsunderlag och arbetsprofil, med samma Gemma v1-skribent. Endast det slumpstyrda urvalet av prioriterade uppgifter och passager ändrades. Alla fakta och utkast fanns kvar som underlag.</p><div class="notice"><strong>Beslut: inför inte den här urvalsändringen.</strong> Båda hela porträtten föredras i original. Färre prioriteringar bevarade inte personernas rikedom och löste inte källårsfelet. Detta är två kända utvecklingspersoner, inte ett nytt acceptanstest.</div><p><a href="#review">Läs bedömningen</a> · <a href="#''' + IDS[0] + '''">Jenny</a> · <a href="#''' + IDS[1] + '''">Emma</a></p><section id="review"><h2>Helhetsläsning</h2>''' + ''.join('<p><strong>' + e(f['person']) + ': ' + e(f['judgment']) + '.</strong> ' + e(f['evidence']) + '</p>' for f in findings) + '''<p>Fält och listor visas ordagrant nedan. Båda armarna har elva fält och två listor per person. Originalkörningen och dess källgranskning finns i <a href="../gemma_reliability24_fresh3/report.html">det fullständiga 0.24-rapporten</a>. Exakta indata, fördelningspolicy, anropskvitton och kontrollhashar finns i den här körningens filer.</p></section>''' + ''.join(sections) + '</body></html>'
    (RUN / 'comparison.html').write_text(page)
    record = {'decision':'reject_simple_priority_thinning', 'pairs':2,'fields_compared':22,'lists_compared':4,
              'judgments':findings, 'source_hashes': {str(p.relative_to(ROOT)):sha(p) for p in [BASE/'profiles.jsonl',RUN/'manifest.json',RUN/'execution_verification.json',RUN/'profiles'/(IDS[0]+'.json'),RUN/'profiles'/(IDS[1]+'.json'),RUN/'comparison.html']},
              'scope':'Manual full-portrait reading by Codex of two observed development people, not an independent Swedish panel or population check.'}
    (RUN/'comparison.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'report':str(RUN/'comparison.html'),'decision':record['decision'],'fields':22,'lists':4}))

if __name__=='__main__':main()
