"""Preserve the prior complete reading and add the one newly generated portrait."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_scope2'
RUN = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
reading = json.loads((OLD / 'editorial_reading.json').read_text())
profiles = [json.loads(s) for s in (RUN / 'profiles.jsonl').read_text().splitlines()]
maria = next(p for p in profiles if p['base']['name'] == 'Maria Wallin')


def quote(field, text):
    assert text in maria['texts'][field]
    return {'id': maria['id'], 'name': 'Maria Wallin', 'path': 'texts.' + field, 'quote': text}


reading['summary'] = 'Alla tolv personer är nu kompletta och hela kohorten har exporterats för utveckling. Elva porträtt återanvänds oförändrade; endast Maria Wallins sluttext är ny. Den tekniska återhämtningen är verifierad, men återkommande förklarande prosa, förlorade samspel och tidigare kontinuitetsfel gör att receptet fortfarande inte är godkänt.'
reading['scope'] = 'Samma tolv utvecklingspersoner som i föregående rapport, inte ett nytt oberoende urval. Tidigare icke-blinda Codex-läsning av elva hela porträtt behålls efter exakt textjämförelse. Maria Wallins elva fält och två listor har nu lästs mot hennes 25 oförändrade livsanteckningar och de föredragna Stig/Julia- och Fredrik-exemplen. Totalt 132 fält och 24 listor. Ingen oberoende mänsklig acceptans eller populationsskattning; inget extra modellbaserat kvalitetsbedömningsanrop.'
reading['findings'][0] = {
    'title': 'Tolv kompletta porträtt genom avgränsad återhämtning.',
    'description': 'Två basreferenser flyttas från redan explicita reason-värden till tomma component_ids; inga sakuppgifter eller livsanteckningar ändras. Ett nytt, uttryckligt budgetval behåller fullt skrivarunderlag för elva personer och använder befintlig kanonisk presentation för Maria. 55 svar återanvänds, ett nytt skrivaranrop skickas. Hela utvecklingskohorten exporteras med sex arbetsprofiler, utan bortfall. Det är teknisk verifiering, inte stilacceptans.',
    'kind': 'verified_execution_and_export'}
reading['findings'].append({
    'title': 'Marias konkreta relationer finns kvar, men samspelet blir tunnare.',
    'description': 'Buster vid fötterna, Leos intresse för GitHub och Sagas teckningar överlever. Anteckningarna d05–d06 beskriver däremot hur Saga avbryter kvällens högläsning för att visa sin teckning och Maria tar fram pennor. Sluttexten sprider detta till ett allmänt engagemang i barnens läsning och ett kort påstående om uppmuntran. Det är en förlust av ett användbart samspel, inte en sakmotsägelse eller ett krav att varje anteckning ska tas med.',
    'kind': 'editorial_judgment_and_material_trace',
    'references': [quote('career_goals_and_ambitions', 'visa sonen Leo grunderna i GitHub'),
                   quote('arts_persona', 'hon uppmuntrar dottern Sagas tecknande genom att ibland plocka fram egna pennor')]})
reading['findings'].append({
    'title': 'Marias berättelse får samma stress- och balansram som flera andra.',
    'description': 'Öppningen ställer precision i koden mot inre oro. Läsning, motion, kör, virkning, vin och mobilspel får återkommande funktioner som flykt, ventil eller återhämtning. Mycket av ramen finns redan i livsanteckningarna och förstärks i sluttexten; det kan inte tillskrivas det kompakta underlaget utan en jämförelse. Bakgrunden följer åter uppväxt–utbildning–tro–boende. ”besitter en djup teknisk kompetens” är ett bedömande berättaruttryck. Uppgifter om frånvaro av gudstro ges också plats. Problemet är återkommande vikt och form, inte att stress eller oro saknar stöd hos denna person.',
    'kind': 'editorial_judgment',
    'references': [quote('persona', 'precisionen i koden kontrasterar mot en inre, ofta rastlös oro'),
                   quote('sports_persona', 'en nödvändig ventil'),
                   quote('skills_and_expertise', 'besitter en djup teknisk kompetens')]})
reading['per_person']['Maria Wallin'] = 'Backendarbete, ekonomiska begränsningar, Buster, Leo och Saga bildar en möjlig vardag. GitHub och teckningarna är användbara detaljer. Kvällsläsningens samspel försvagas, bakgrunden blir schematisk och många fält förklaras som stresshantering. Tolv-personers återhämtning är klar; helhetens skrivkvalitet är inte accepterad.'
reading['next_steps'] = [
    'Behåll den kalibrerade gemensamma fördelningen, alla tio aspekter och separata kontroller av statistisk respektive litterär kvalitet. Ändra inte sambandsstyrkan för att få mer dramatiska personer.',
    'Behåll de tidigare misslyckade körningarna och de två uttryckliga återhämtningsreglerna. Den lyckade exporten ger inte stöd för bred automatisk semantisk reparation eller större kontext än den verifierade.',
    'Spåra nu familjerollen, tidsavståndet, fackförklaringen och förlusten av Sagas lässamspel genom källuppgift, livsanteckning och sluttext. Skilj exakta fel från tillåten fiktion och redaktionell bedömning.',
    'Utgå från den tidigaste punkt där ett fel eller en onödig förklaring införs. Testa en avgränsad ändring mot både fel och fungerande ovanliga fall; inför inte ämnesrutor, scenkvoter eller en rutinmässig kritik-/omskrivningsloop.',
    'Behåll den föredragna svenska skrivguiden och utrymmet för levande detaljer. Efter en påvisad förbättring krävs ett nytt fryst urval för slutacceptans; de här tolv personerna är nu utvecklingsmaterial.',
]
reading['profiles_jsonl_sha256'] = hashlib.sha256((RUN / 'profiles.jsonl').read_bytes()).hexdigest()
reading['decision'] = {'recipe_accepted': False, 'production_active': False,
    'all_completed_portraits_read': True, 'whole_cohort_development_export_succeeded': True,
    'fresh_independent_cohort': False, 'prior_eleven_readings_retained_after_exact_comparison': True}
for finding in reading['findings']:
    for ref in finding.get('references', []):
        p = next(p for p in profiles if p['id'] == ref['id'])
        assert ref['quote'] in p['texts'][ref['path'].split('.', 1)[1]]
(RUN / 'editorial_reading.json').write_text(json.dumps(reading, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'portraits_covered':len(reading['per_person']), 'new_portraits_read':1,
                  'quotes_checked':sum(len(f.get('references', [])) for f in reading['findings'])}))
