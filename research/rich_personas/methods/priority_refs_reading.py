"""Complete, nonblind reading of the six selected-passage reference outputs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_priority_refs_pair3'
cases = json.loads((RUN / 'cases.json').read_text())
profiles = [json.loads((RUN / 'arms' / arm / 'profiles' / (c['id'] + '.json')).read_text())
            for c in cases for arm in ('control', 'passage_refs')]


def quote(name, arm, field, text):
    p = next(p for p in profiles if p['base']['name'] == name and p['experiment_arm'] == arm)
    assert text in p['texts'][field]
    return {'id': p['id'], 'name': name, 'arm': arm, 'path': 'texts.' + field, 'quote': text}


findings = [
    {'title': 'Maria får ett tydligare samspel, men ingen klar helhetsvinst.',
     'description': 'Kandidaten knyter Sagas avbrott och teckning till högläsningen. Kontrollen har också både läsning och gemensamt ritande, men kopplingen är mindre explicit. Den återgivna avbrottsnoten d06 är fortfarande oprioriterad; resultatet visar inte att en direkt referens till just den noten orsakade förbättringen. Båda förlorar den oprioriterade GitHub-tråden med Leo. Kandidaten undviker kontrollens överlevnadsretorik och skrivfelet ”fåt”, men blir tunnare i flera fält och fortsätter att förklara mycket genom stress och återhämtning. Samlad bedömning: blandad, med en användbar lokal förbättring.',
     'kind': 'editorial_judgment_and_selection_trace',
     'references': [quote('Maria Wallin', 'passage_refs', 'arts_persona', 'När Saga avbryter för att visa en teckning plockar Maria ibland fram sina egna pennor och ritar med.'),
                    quote('Maria Wallin', 'control', 'arts_persona', 'När Saga visar sina teckningar plockar Maria ibland fram sina egna pennor för att rita tillsammans.'),
                    quote('Maria Wallin', 'control', 'sports_persona', 'Motionen har blivit ett verktyg för överlevnad.')]},
    {'title': 'Adams kandidat återinför ett faktiskt släktskapsfel.',
     'description': 'Båda versionerna återger den prioriterade högläsningen för dottern Linns barn. Kontrollen säger morfar; kandidaten säger farfar i samma stycke som dottern. Underlaget anger Linn som hans enda registrerade barn, och just dessa barn är hennes. Detta är en motsägelse, inte en ovanlig men möjlig familj som ska sorteras bort. Kandidaten tillför också flera negativa uppgifter om resor och religion, samt generiska slutsatser om mening och lugn. Ingen helhetsvinst; materiell kontinuitetsförsämring.',
     'kind': 'factual_contradiction_and_editorial_regression',
     'references': [quote('Adam Halling', 'control', 'career_goals_and_ambitions', 'den viktiga rollen som morfar'),
                    quote('Adam Halling', 'passage_refs', 'cultural_background', 'Adam har blivit en närvarande farfar'),
                    quote('Adam Halling', 'passage_refs', 'healthcare_persona', 'Han har ingen religiös tro och är inte medlem i Svenska kyrkan, utan finner sin mening i relationer och konkreta intressen.')]},
    {'title': 'Lucas får en tydligare relation till Saga och mer vardagsfriktion.',
     'description': 'Kandidaten återger Sagas hjälp med skorna, hans beundran för hennes självständighet och deras sena högläsning. Konflikten om den blå legobiten och att Majas gråt är jobbig gör honom mindre entydigt hjälpsam. Den tappar samtidigt Majas rivna legobygge och behåller psykologiserande sammanfattningar. Sammantaget en klar relativ helhetsvinst i denna läsning, inte ett accepterat slutrecept. Legokonflikten d05 och Sagas högläsning d09 var oprioriterade och oförändrade; alla vinster kan inte beskrivas som återgivning av nytillkomna prioriteringar. Sjuåringen får inga vuxna personlighetsmått.',
     'kind': 'editorial_relative_gain_and_selection_trace',
     'references': [quote('Lucas Eriksson', 'passage_refs', 'professional_persona', 'Han ser upp till Saga, särskilt nu när hon har börjat gå själv till vissa aktiviteter'),
                    quote('Lucas Eriksson', 'passage_refs', 'hobbies_and_interests', 'konflikter om vem som ska ha den blåa biten'),
                    quote('Lucas Eriksson', 'passage_refs', 'arts_persona', 'de försöker hålla sig vakna lite längre än vad som är tillåtet'),
                    quote('Lucas Eriksson', 'passage_refs', 'healthcare_persona', 'trots att han själv kan tycka att hennes gråt är jobbig')]},
    {'title': 'Listor och språk är lästa tillsammans med alla elva fält.',
     'description': 'Lucas kontroll har listformen ”naturvandringar och stensamlade” och gör dinosaurieteckning till precision. Marias kandidat listar ljudböcker utan att nämna dem i sin löptext; de finns i underlaget, så detta är en list-/textavvikelse och inte ett påhittat intresse. Adams två versioner inleds med samma formulering om gränslandet mellan välplanerat och förfallet. Både statistiketiketten ”övrigt” i hans kontroll och delar av tystnadsramen finns redan i livsanteckningarna. Skilj sådant från nya skrivfel och från tillåten fiktiv utveckling.',
     'kind': 'list_language_and_upstream_scope',
     'references': [quote('Adam Halling', 'control', 'persona', 'det välplanerade och det förfallna'),
                    quote('Adam Halling', 'passage_refs', 'persona', 'det välplanerade och det förfallna'),
                    quote('Lucas Eriksson', 'control', 'skills_and_expertise', 'med precision rita dinosaurier')]},
]

(RUN / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
reading = {
    'summary': 'En klar relativ helhetsvinst av tre, en blandad jämförelse och en kontinuitetsförsämring. Prioritetsvyn förs inte vidare till produktion. Sex kompletta versioner och alla svagare resultat visas.',
    'scope': 'Icke-blind Codex-läsning av alla 66 fält och tolv listor mot oförändrade underlag, urvalsplaner och de föredragna Stig/Julia- och Fredrik-referenserna. Tre redan kända utvecklingspersoner, en dragning per villkor; ingen oberoende mänsklig bedömning eller populationsskattning.',
    'findings': findings,
    'per_person': {'Maria Wallin': 'Blandad helhet; tydligare läsning/avbrott men fortsatt återhämtningsram och tunnare fält.',
                   'Adam Halling': 'Försämring: högläsningen finns i båda, men kandidaten säger farfar om dotterns barn.',
                   'Lucas Eriksson': 'Klar relativ helhetsvinst: mer relation till Saga och vardagsfriktion, med kvarvarande abstraktioner.'},
    'next_steps': ['Behåll den nya referensvyn som inaktiv forskningskod. Gör inte alla livsnoter obligatoriska och öka inte urvalssannolikheter för att rädda försöket.',
                   'Behåll den gemensamma sannolikhetsmodellen, alla tio åldersmässigt tillämpliga aspekter och oförändrade källfakta. Starkare personlighetssamband ska inte användas som skrivteknik.',
                   'Pröva nästa mekanism mot en specifik återstående förlust med positiva kontrollfall och en förhandsbestämd helhetsgräns. Bevara det användbara samspelet utan ännu en allmän scen-, exempel- eller stilinstruktion.',
                   'Separera strukturell signalöverföring, narrativ inkludering, faktisk kontinuitet och litterär kvalitet. Full generator/export-integration och ett senare nytt fryst urval krävs före acceptans.'],
    'profiles_jsonl_sha256': hashlib.sha256((RUN / 'profiles.jsonl').read_bytes()).hexdigest(),
    'decision': {'advance_priority_view': False, 'recipe_accepted': False, 'production_active': False,
                 'all_completed_portraits_read': True, 'clear_whole_portrait_gains': 1,
                 'reason': 'Predeclared requirement of at least two clear gains and no material regression not met.'}}
(RUN / 'editorial_reading.json').write_text(json.dumps(reading, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'portraits_read': 6, 'fields_read': 66, 'lists_read': 12,
                  'quotes_checked': sum(len(f.get('references', [])) for f in findings)}))
