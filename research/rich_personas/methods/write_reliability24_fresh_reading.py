"""Save and verify a full-portrait editorial reading of frozen recipe 0.24 fresh3."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_reliability24_fresh3'
JENNY = 'e48a2cc6f4c1d5b9132e494fe39b6f14'
EMMA = 'bb5ca2fa9dc5aaedc7a68cdfeaf8d0d4'
CHRISTINA = '4a0f78ffe9f663070735f6108e3c4fde'
FIELDS = ('persona', 'cultural_background', 'professional_persona', 'skills_and_expertise',
          'hobbies_and_interests', 'career_goals_and_ambitions', 'sports_persona',
          'arts_persona', 'travel_persona', 'culinary_persona', 'healthcare_persona')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(file, path, quote=None, value=None):
    data = json.loads((RUN / file).read_text())
    actual = data
    for token in path.strip('/').split('/'):
        actual = actual[int(token)] if isinstance(actual, list) else actual[token]
    if quote is not None:
        assert isinstance(actual, str) and quote in actual, (file, path, quote)
        return {'file': file, 'path': path, 'quote': quote}
    assert actual == value, (file, path, value, actual)
    return {'file': file, 'path': path, 'value': value}


def main():
    profiles = {x['id']: x for x in map(json.loads, (RUN / 'profiles.jsonl').read_text().splitlines())}
    assert set(profiles) == {JENNY, EMMA}
    for person in profiles.values():
        assert all(person['texts'].get(k, '').strip() for k in FIELDS)
        assert person['skills_and_expertise_list'] and person['hobbies_and_interests_list']
    failures = json.loads((RUN / 'failures.json').read_text())
    assert len(failures) == 1 and failures[0]['id'] == CHRISTINA
    jp = 'profiles/' + JENNY + '.json'
    ep = 'profiles/' + EMMA + '.json'
    j = profiles[JENNY]
    ec = {c['id']: i for i, c in enumerate(profiles[EMMA]['selected_components'])}
    jc = {c['id']: i for i, c in enumerate(j['selected_components'])}
    jd = {d['id']: i for i, d in enumerate(j['life_record']['details'])}
    findings = [
        {'title': 'Jenny har stoff som håller ihop över fält',
         'description': 'Receptionens paket- och inköpsarbete, barnen Leo och Saga som bor på andra adresser, politiskt ideellt arbete och läsningen finns i den färdiga texten. Hon är mer specifik än en uppräkning av ålder och yrke. Detaljernas språk är ändå ofta generaliserande.',
         'evidence': [ref(jp, '/texts/professional_persona', 'inkommande post'),
                      ref(jp, '/texts/persona', 'Leo och Saga'),
                      ref(jp, '/texts/cultural_background', 'ideellt arbete inom en politisk organisation')]},
        {'title': 'Jennys öppning och yrkesbeskrivning värderar i stället för att visa',
         'description': 'Medvetenhet om begränsningar, kontroll över flödet och en trygg punkt är berättarens positiva tolkningar av rutinerna. Det konkreta arbetet finns, men dessa återkommande omdömen återför delar av den Pollyanna-ton som användaren vill bort från.',
         'evidence': [ref(jp, '/texts/persona', 'rör sig med en medvetenhet om sina begränsningar'),
                      ref(jp, '/texts/persona', 'tar hon kontroll över flödet'),
                      ref(jp, '/texts/professional_persona', 'en trygg punkt')]},
        {'title': 'Källår blir ett obelagt livsår för Jenny',
         'description': 'ULF-måttet om semester har en 2022-källa som transporterats till personans 2025-snapshot; den anger inte att just Jenny reste 2022. Livsanteckningen och sedan resefältet gör om källåret till en faktisk händelse. Det är ett innehållsfel som schema- och ursprungsvalideringen inte fångar.',
         'evidence': [ref(jp, '/selected_components/%d/reference_year' % jc['ulf_F556'], value=2022),
                      ref(jp, '/selected_components/%d/notes/0' % jc['ulf_F556'], 'Historical rate transported'),
                      ref(jp, '/life_record/details/%d/text' % jd['d28'], 'resa 2022'),
                      ref(jp, '/texts/travel_persona', 'under 2022')]},
        {'title': 'Jennys tobaksmening överskrider nulägesmåtten',
         'description': 'Texten säger att hon under lång tid avstått från tobak, snus och vejping. De tilldelade måtten gäller nuvarande bruk; de fastställer inte hela föregående tiden. Frånvaron behövde heller inte berättas.',
         'evidence': [ref(jp, '/texts/healthcare_persona', 'under lång tid avstått från tobak, snus och vejping'),
                      ref(jp, '/selected_components/%d/reference_period' % jc['smoking_current'], value='current self-report')]},
        {'title': 'Jennys sällsynta kombination redovisas utan automatisk utplåning',
         'description': 'Medlemskap i Svenska kyrkan och en modellerad muslimsk självbeskrivning samexisterar i underlaget. Texten nämner båda. Det kan vara ovanligt men är inte en motsägelse som en generisk redigerare får radera på namnet eller bostadsorten. Däremot blir meningen om komplex identitet en distanserad förklaring.',
         'evidence': [ref(jp, '/selected_components/%d/value' % jc['church_of_sweden_membership'], value='yes'),
                      ref(jp, '/selected_components/%d/value' % jc['personal_religious_affiliation'], value='muslim'),
                      ref(jp, '/texts/cultural_background', 'Hennes identitet är komplex')]},
        {'title': 'Emma har tydliga arbetsmoment men för lite eget liv',
         'description': 'Planday, temperaturloggar och menypriser ger användbar yrkeskonkretion. Utanför arbetet får musik, fotografi och boendeförening inga människor, platser eller handlingar som gör dem till hennes. Flera fält blir generiska sammanfattningar trots elva ifyllda rutor.',
         'evidence': [ref(ep, '/texts/professional_persona', 'veckoscheman för kockar och serveringspersonal i Planday'),
                      ref(ep, '/texts/hobbies_and_interests', 'fotografi och filmning'),
                      ref(ep, '/texts/arts_persona', 'korta dikter eller anteckningar i en dagbok')]},
        {'title': 'Emmas standardberättelse uppfinner orsak och ambition',
         'description': 'Inledningen binder hennes stress till chefskapet och gör musiken till ett sätt att hantera den. Dessa samband är inte givna av de separata självrapporterade måtten. Framtidsfältet fylls med personlig utveckling och vidgade perspektiv från ett deltagande i studiecirkel, utan något individuellt mål.',
         'evidence': [ref(ep, '/texts/persona', 'stress som följer med hennes roll som chef'),
                      ref(ep, '/texts/career_goals_and_ambitions', 'kontinuerlig personlig utveckling'),
                      ref(ep, '/selected_components/%d/reference_period' % ec['health_stress_severity'], value='current self-report')]},
        {'title': 'Emmas negativa inventering och listkontrakt',
         'description': 'Rese- och hälsotexterna redovisar avsaknad av semester och alkohol som om fälten måste fyllas. Intresselistan innehåller brädspel, men brädspel nämns inte i någon av de elva texterna. Detta bryter den avsedda kopplingen mellan listor och porträtt trots att aktiviteten finns i underlaget.',
         'evidence': [ref(ep, '/texts/travel_persona', 'inte gjort någon längre semesterresa'),
                      ref(ep, '/texts/healthcare_persona', 'har inte druckit alkohol'),
                      ref(ep, '/hobbies_and_interests_list/5', value='Brädspel')]},
        {'title': 'Emmas giftermål och ensamboende kräver mänskligt sammanhang',
         'description': 'Båda grunduppgifterna kan vara sanna. Texten säger dem bredvid varandra men etablerar ingen relation, adresshistoria eller anledning. Det lämnar en central del av hennes nuvarande liv otydlig; en förklaring kan vara fiktion men måste vara förenlig och spårbar.',
         'evidence': [ref(ep, '/base/marital_status', value='gift'),
                      ref(ep, '/texts/cultural_background', 'Hon är gift, men lever för närvarande i ett eget boende.')]},
        {'title': 'Christina stoppas av spröd formatreparation',
         'description': 'Första livssvaret gjorde modellerad religiös tillhörighet empirisk. Den nya kontrollen upptäckte det, men två reparationssvar var ogiltig JSON med samma Extra data-fel. Ingen färdig bio eller lista finns för Christina. Metadatakorrektion bör kunna göras snävt och spårbart utan att tvinga fram ett helt nytt livssvar.',
         'evidence': [ref('failures.json', '/0/id', value=CHRISTINA),
                      ref('stages/' + CHRISTINA + '/life.attempt1.json', '/receipt/usage/total_tokens', value=21373)]},
    ]
    reading = {
        'profiles_jsonl_sha256': sha(RUN / 'profiles.jsonl'),
        'summary': 'Tre nya personer samplades utan tidigare ID-överlapp. Två porträtt blev kompletta med alla elva fält och båda listorna; Christina fallerade i livsstegets JSON-reparation. Jenny och Emma visar att den föredragna v1-skribenten kan ge konkreta yrkesmoment, men den här körningen når inte målet för levande, individuell svensk prosa: berättaren förklarar ofta personens egenskaper, flera fält blir ämneslistor, och ett källår förväxlas med ett livsår.',
        'scope': 'Manuell helhetsläsning av 22 färdiga textfält och fyra listor hos två personer samt det felande livssteget hos den tredje. Utvecklingsurval, ingen oberoende svensk språkpanel eller populationsvalidering. Mekaniska kontroller och personbedömning redovisas var för sig.',
        'complete_people_read': [JENNY, EMMA], 'failed_people_reviewed': [CHRISTINA],
        'complete_fields_read': 22, 'lists_read': 4,
        'findings': findings,
        'source_sha256': {str(p.relative_to(RUN)): sha(p) for p in [RUN / 'sampled.json', RUN / 'profiles.jsonl', RUN / 'failures.json', RUN / 'profiles' / (JENNY + '.json'), RUN / 'profiles' / (EMMA + '.json'), RUN / 'stages' / CHRISTINA / 'life.attempt1.json']}
    }
    (RUN / 'editorial_reading.json').write_text(json.dumps(reading, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'people': 2, 'fields': 22, 'lists': 4, 'findings': len(findings), 'references': sum(len(f['evidence']) for f in findings)}))


if __name__ == '__main__':
    main()
