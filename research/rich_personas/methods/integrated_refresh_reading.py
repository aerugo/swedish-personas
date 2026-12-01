"""Nonblind Codex reading of the complete fresh development cohort outputs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_scope2'
PROFILES = [json.loads(s) for s in (RUN / 'profiles.jsonl').read_text().splitlines()]
BY_NAME = {p['base']['name']: p for p in PROFILES}


def quote(name, field, text):
    p = BY_NAME[name]
    assert text in p['texts'][field]
    return {'id': p['id'], 'name': name, 'path': 'texts.' + field, 'quote': text}


findings = [
    {'title': 'Elva hela porträtt, ett misslyckat fall.',
     'description': 'Alla tolv slumpade personer behålls i försöket. Elva får elva fält och två listor. Maria Wallins livsunderlag saknar giltiga basreferenser för ursprung och utbildning; reparationsanropet stoppas före dispatch av kontextbudgeten. Hela kohortens export avvisas därför. Ingen person ersätts eller tas bort för att få exporten att passera.',
     'kind': 'execution_failure'},
    {'title': 'Lucas visar användbar vardagsrikedom utan påtvingad olycka.',
     'description': 'Maja hinner före till soffan, Leo grälar om Lego och Saga hjälper till med gympapåsen. Namngivna relationer och små viljor överlever genom flera fält. Vissa formuleringar är fortfarande överdrivet bedömande, men detta är ett konkret positivt exempel nära den föredragna Julia-textens riktning. Det bevisar inte att barn alltid blir bättre eller att frånvaron av vuxna personlighetspoäng orsakar resultatet.',
     'kind': 'editorial_judgment', 'references': [quote('Lucas Eriksson', 'persona', 'behålla sin egen plats i soffan när den tvååriga Maja hinner före'), quote('Lucas Eriksson', 'hobbies_and_interests', 'hetsiga diskussioner om vem som ska få använda just den blåa Lego-biten')]},
    {'title': 'Gemensamma berättarvanor kvarstår trots olika aspektprofiler.',
     'description': 'Åtta av elva texter använder ”besitter”, fyra använder ”precision”, sex ett ord med stammen ”balans” och fem ett ord med stammen ”återhämt”. Det är diagnostik på detta utvecklingsurval, inte populationsskattningar eller automatiska underkännanden. Läsningen visar också återkommande berättarförklaringar om trygghet, mening och motvikter. Ingen träslöjd identifieras av den avgränsade ordsökningen.',
     'kind': 'editorial_judgment_and_lexical_diagnostic', 'references': [quote('Andreas Strand', 'persona', 'under ytan finns en reflekterande människa som söker ordning och mening'), quote('Christer Nilsson', 'persona', 'Han rör sig med en lugn trygghet')]},
    {'title': 'Aspekter finns kvar i data men genomslaget i text är inte visat.',
     'description': 'Alla färdiga personers fem domäner och tio aspekter är oförändrade. Christers separata skiss beskriver dominans och starka känsloreaktioner, medan porträttet framhäver lugn trygghet. Ingen person måste visa alla aspekter och enstaka lugna handlingar är förenliga med reaktivitet. Exemplet visar ändå varför numerisk spridning och litterär variation behöver granskas var för sig.',
     'kind': 'downstream_personality_fidelity_question'},
    {'title': 'Ovanliga uppgifter bevaras men kan få för stor förklarande roll.',
     'description': 'Arvids och Katarinas lagföringar finns med. Marias utsatthet blir både en tyst börda och ett mål om återvunnen trygghet. Sådana konsekvenser är fiktiva tillägg, inte resultat från prevalenskällan. De kan fungera i enskilda liv, men får inte bli standardslutledningen när ett brett mått är positivt. Detta är en fråga om berättarvikt, inte ett skäl att ta bort de ovanliga tilldelningarna.',
     'kind': 'editorial_judgment', 'references': [quote('Maria Nilsson', 'persona', 'Det är en tyst tyngd som hon bär med sig'), quote('Katarina Olsson', 'persona', 'erfarenheten har lämnat ett avtryck i hur hon ser på auktoriteter och system')]},
    {'title': 'Förklaringen om Olivias fackmedlemskap uppstår redan i livsunderlaget.',
     'description': 'Två tilldelade uppgifter är medlemskap och ideellt arbete. Anteckning d09 binder dem med ”genom sin ideella verksamhet eller ett kortare extrajobb”; sluttexten väljer ideellt arbete som orsak. Källorna stöder inte denna orsak. Det är inte bevis för att medlemskapet är omöjligt, men materialet är inte en färdig, etablerad förklaring. Även språk om klinisk ångest går längre än det underliggande självrapporterade besvärsmåttet.',
     'kind': 'unsupported_explanation_and_measurement_scope', 'references': [quote('Olivia Söderlund', 'professional_persona', 'ett arbete som även lett till att hon blivit fackligt ansluten'), quote('Olivia Söderlund', 'healthcare_persona', 'klinisk ångest')]},
    {'title': 'Familjeroll och tidslinje ändras i slutskrivningen.',
     'description': 'Adams fullständiga barnredovisning innehåller dottern Linn; d03 berättar om högläsning för Linns barn. Sluttexten kallar honom farfar och tappar själva högläsningen. Christer är 62 och flyttar enligt tidslinjen vid 53, men sluttexten säger ”trevton år sedan”. Flytt som ung vuxen och totalt sju år i Sverige kräver dessutom en etablerad förklaring om flera bosättningsperioder; ingen sådan ges. Den senare kombinationen är en olöst berättelse, inte i sig logiskt omöjlig.',
     'kind': 'continuity_errors_and_unresolved_chronology', 'references': [quote('Adam Halling', 'career_goals_and_ambitions', 'fortsätta vara en närvarande farfar'), quote('Christer Nilsson', 'cultural_background', 'För trevton år sedan')]},
    {'title': 'Klarspråk och frånvarouppgifter behöver fortsatt arbete.',
     'description': 'Tydliga fel är ”basalat arbete”, ”vyror” och ”allmäl hälsa”. Flera texter inventerar också sådant personen inte gör eller saknar, exempelvis kyrkobesök, narkotika och partimedlemskap. Ingen av dessa brister löses av starkare statistiska samband. De ursprungliga modelltexterna är oförändrade i rapporten.',
     'kind': 'language_errors_and_editorial_judgment', 'references': [quote('Andreas Strand', 'skills_and_expertise', 'kökets basalat arbete'), quote('Katarina Olsson', 'career_goals_and_ambitions', 'vidga hans vyror'), quote('Katarina Olsson', 'healthcare_persona', 'god allmäl hälsa')]},
]

per_person = {
    'Andreas Strand': 'Arbetsuppgifter, familjespel, högläsning och politiskt intresse finns kvar. Återkommande metodik/stresshantering, språkfel och abstrakt beröm drar ned helheten.',
    'Gun Nilsson': 'Änkeskap och ett nytt förhållande med Sven får plats. Misse på fåtöljen är konkret; akademisk skärpa och balans beskrivs däremot mest med berättaromdömen.',
    'Olivia Söderlund': 'Syskonansvar, studier och engagemang bildar en vardag. Fackförklaringen och kliniskt språk saknar stöd; återhämtning blir en upprepad motivering.',
    'Arvid Lindén': 'Arbete, lagföring, tro och ekonomiska begränsningar syns. En stökig ungdom, impulser och återhämtning gör den ovanliga kombinationen till ett sammanhållet problemnarrativ.',
    'Maria Nilsson': 'Lars, Johanna, sänkta sovrumstemperaturer och arbetet ger användbara detaljer. Utsattheten görs till en dramatisk och återkommande förklaring.',
    'Per Eriksson': 'Skilsmässa, ny familj och kortbedrägeri har konkret innehåll. Många påståenden om metodik och reflektion; familjens boende/åldrar behöver mer sammanhållen redovisning.',
    'Christer Nilsson': 'Margareta, spelkonsolen och praktiskt föreningsarbete är användbara. Lugn standardkaraktär, felaktigt tidsavstånd och oetablerad migrationskronologi återstår.',
    'Adam Halling': 'Båtarna, brädspel och Linn är specifika trådar. Sluttexten byter morfarsrelation till farfar, tappar högläsningen och fyller på med återkommande trygghetsförklaringar.',
    'Lucas Eriksson': 'Starkast positivt vardagsexempel i denna läsning: relationer och små friktioner lever genom flera fält. Även här finns generiska omdömen och vaga formuleringar om moderns hemland.',
    'Gunilla Swidan': 'Tekniskt arbete, politiskt engagemang och ekonomiska begränsningar finns. Precision och återhämtning dominerar berättarrösten; narkotikabruk får ett obestyrkt lugnande tillägg om opåverkad vardag.',
    'Katarina Olsson': 'Gift men ensamstående förälder får ett möjligt fiktivt sammanhang. Son, vuxen dotter, lagföring och fabriksarbete överlever; tyst styrka, precision, trygghet och flera språkfel kvarstår.',
}
assert set(per_person) == set(BY_NAME)
reading = {
    'summary': '11 av 12 personer blev kompletta. Rika vardagsdetaljer finns, särskilt hos Lucas, men försöket godkänner inte receptet: ett tekniskt bortfall, upprepad berättarstil, betydelseglidningar och konkreta kontinuitetsfel återstår.',
    'scope': 'Icke-blind Codex-läsning av samtliga 121 färdiga textfält och 22 listor mot de sparade Stig/Julia-texterna och Fredrik Sunell-exemplet. Dessa nya personer är nu utvecklingsmaterial. Ingen oberoende mänsklig granskning, matchad effektstudie eller representativ populationsskattning hävdas. Inget extra modellbaserat kvalitetsbedömningsanrop kördes.',
    'findings': findings, 'per_person': per_person,
    'next_steps': [
        'Behåll den kalibrerade gemensamma modellen och alla tio aspekter. Sambandsstyrka ska inte ändras för att göra texten mer märkbar.',
        'Utred en begränsad strukturell reparation för felaktiga referenser som ryms inom kontexten, bevarar alla faktavärden och befintliga livsanteckningar och fortfarande valideras. Återanvänd sparat material; kör inte om eller ersätt den misslyckade personen i denna kohort.',
        'Spåra ett litet antal konkreta familje-, tidslinje- och förklaringsfel genom livsunderlag och sluttext innan nästa ändring. Behåll Lucas fungerande relationer som positivt utvecklingsexempel; gör dem inte till en obligatorisk scenmall.',
        'Skilj fortsatt på förekomst, sannolikhet att nämna och berättarvikt. Statistiska samband ska inte kräva förklarande biografier eller radera ovanliga personer.',
        'Hela kohorten måste vara redovisad och exporterbar före färsk slutacceptans. Inget produktionspåslag eller ny rutinmässig kritik-/omskrivningsloop följer av detta resultat.',
    ],
    'profiles_jsonl_sha256': hashlib.sha256((RUN/'profiles.jsonl').read_bytes()).hexdigest(),
    'decision': {'recipe_accepted': False, 'production_active': False, 'all_completed_portraits_read': True, 'failed_people_retained': True},
}
(RUN/'editorial_reading.json').write_text(json.dumps(reading, ensure_ascii=False, indent=2)+'\n')
print(json.dumps({'people_read':len(per_person),'findings':len(findings),'quotes_checked':sum(len(f.get('references',[])) for f in findings)}))
