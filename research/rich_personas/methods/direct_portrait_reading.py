"""Record the full-portrait editorial reading and bind quotations/source values."""
import hashlib
import json
from pathlib import Path
from direct_portrait_run import ROOT, ARMS, read, frozen
from rich_pipeline import digest, write_fixed_json

RUN = ROOT / 'artifacts/rich/gemma_direct_foundation_pair3_v1'
_, cases = frozen(RUN)
by_id = {c['id']:c for c in cases}
S, E, F = [c['id'] for c in cases]
profiles = {a:{p['id']:p for p in map(json.loads,(RUN/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in ARMS}
hashes = {a:hashlib.sha256((RUN/'arms'/a/'profiles.jsonl').read_bytes()).hexdigest() for a in ARMS}


def ref(person, arm, field, quote):
    assert quote in profiles[arm][person]['texts'][field]
    return {'id':person,'arm':arm,'field':field,'quote':quote}


findings = [
 {'title':'Ingen tydlig vinst för hela porträttet',
  'description':'Sofia blir mindre dramatiserad på några punkter men får få egna handlingar; Emelie förlorar vardaglig konkretisering; Fredrik får med sina tre barn men blir inte tydligare som individ. Noll av tre par når en tydlig helhetsvinst. Kontrollerna är också svaga och är inte accepterade förebilder.', 'references':[]},
 {'title':'Relationer får för lite att göra',
  'description':'Kandidatens måltider beskrivs som proteinvariation och samvaro. Kontrollens Emelie bakar med Leo och letar efter papper; sådana gamla förslag måste inte behållas, men här ersätts de inte med lika utvecklad ny vardag.',
  'references':[ref(S,'direct','culinary_persona','hon ser till att hushållet har en balanserad kost där man regelbundet varierar mellan olika proteinkällor.'),ref(E,'direct','culinary_persona','Emelie ser till att det finns en variation av protein i kosten.'),ref(E,'notes','culinary_persona','firar han och Leo Alla hjärtans dag med att baka tillsammans.')]},
 {'title':'Samma kulturinledning återkommer',
  'description':'Alla tre kandidater börjar kulturfältet med en variant av att kulturen tar sig många eller flera uttryck. Även kontrollerna använder liknande formuleringar. Att ta bort utkastet löser inte denna återkommande struktur.',
  'references':[ref(S,'direct','arts_persona','Kulturen tar sig många uttryck i Sofias liv.'),ref(E,'direct','arts_persona','Kulturen tar sig många uttryck i Emelies liv,'),ref(F,'direct','arts_persona','Kulturen tar sig flera uttryck i Fredriks liv.')]},
 {'title':'Beröm och psykologiska förklaringar finns kvar',
  'description':'Sofia får naturlig fingertoppskänsla från sin kulturella erfarenhet och Fredriks föräldrabakgrund får förklara hans förmåga att möta människor. Detta är berättarens tolkningar, inte uppmätta samband. Vanliga upplevelser får fortfarande ett återkommande nyttoskäl.',
  'references':[ref(S,'direct','skills_and_expertise','Hennes erfarenhet av att leva i olika kulturer har gett henne en naturlig fingertoppskänsla'),ref(F,'direct','cultural_background','Denna dubbla kulturella förankring har format hans syn på omvärlden och hans förmåga att möta människor')]},
 {'title':'Lokala faktavinster räcker inte',
  'description':'Sofias uttryckliga skolavbrott försvinner i kandidaten, men två års gymnasium preciserar fortfarande kategorin högst två år. Fredriks hälsa snävas i båda versionerna in till en mellankategori, fast källan inte väljer något av de återstående svaren.',
  'references':[ref(S,'notes','cultural_background','avbröt studierna innan hon hann ta examen'),ref(S,'direct','cultural_background','Hon har gått i gymnasiet i två år'),ref(F,'notes','healthcare_persona','Hans allmänna hälsa är på en medelnivå'),ref(F,'direct','healthcare_persona','beskriver Fredrik sitt tillstånd som någorlunda')]},
 {'title':'Historik blir fortfarande en färdig berättelse',
  'description':'Emelies lagföring ges i kontrollen ett moraliskt efterspel. Kandidaten uppfinner i stället en föregående period av instabilitet som orsak. Ålder och händelse finns i den fiktiva tidslinjen; dessa orsaker och följder gör det inte.',
  'references':[ref(E,'notes','cultural_background','format hans starka medvetenhet om rättvisa och moral'),ref(E,'direct','cultural_background','en period av instabilitet som ledde till en lagföring')]},
 {'title':'Negativa inventeringar och språkfel',
  'description':'Kandidaterna återger frånvaro av rökning och narkotika trots stilguiden. Tjugofemtalsåren och handfängslar är tydliga språkfel; kontrollen har också gymnasielärrare och den praktiska vardagsstödet. Inget av detta repareras efteråt i rapporten.',
  'references':[ref(E,'direct','healthcare_persona','Han röker inte och använder inte narkotika'),ref(E,'direct','cultural_background','under tjugofemtalsåren'),ref(F,'direct','professional_persona','där handfängslar och snabba beslut är vardag'),ref(E,'notes','professional_persona','gymnasielärrare'),ref(S,'notes','skills_and_expertise','den praktiska vardagsstödet')]}
]
reading = {'decision':'not_advanced','profile_hashes':hashes,
 'summary':'Att skriva direkt från grunden gav ingen tydlig förbättring av hela porträtten. Den prövade vägen går inte vidare som produktionsrecept.',
 'scope':'Codex har läst alla 66 textfält och tolv listor samt jämfört med de uppskattade Stig- och Julia-porträtten och Fredrik Sunell-exemplet. Samma agent utformar och bedömer försöket; personerna är kända utvecklingsfall. Läsningen är inte oberoende eller blind och de tre fallen skattar inte befolkningens fördelningar.',
 'cases':[{'id':S,'judgment':'mixed_no_clear_gain','reason':'Less explicit dropout fiction, but more generic summary, category language and little personal action.'},
          {'id':E,'judgment':'control_preferred_but_both_below_target','reason':'Control retains baking and misplaced papers; direct lacks adequate replacement particularity and adds instability-before-offence history.'},
          {'id':F,'judgment':'mixed_no_clear_gain','reason':'Direct retains three children and has some better current-status language; stereotyped work/family contrast, weak relationships and health narrowing persist.'}],
 'reference_comparison':'Preferred Julia has Saga at lunch, the high-five and a ball lost in bushes; Stig sends photographs and receives theatre tickets. These are specific reciprocal actions. Neither new arm reaches that degree of connected everyday detail consistently. Fredrik Sunell states a conviction without requiring a reform or coping story; both Emelie versions do otherwise.',
 'findings':findings}
write_fixed_json(RUN/'editorial_reading.json',reading)


def pointer(obj, path):
    for bit in path.split('/')[1:]:
        bit=bit.replace('~1','/').replace('~0','~')
        obj=obj[int(bit)] if isinstance(obj,list) else obj[bit]
    return obj


def source(person, path):
    value=pointer(by_id[person],path)
    return {'id':person,'case_pointer':path,'value':value,'sha256':digest(value)}


def component(person, ident):
    for section in ('innehall','endast_kontroll'):
        for i,item in enumerate(by_id[person]['payloads']['direct']['statistiska_ramar'][section]):
            if item['id']==ident:
                return source(person,'/payloads/direct/statistiska_ramar/'+section+'/'+str(i))
    raise KeyError(ident)


source_findings = [
 {'kind':'unsupported_history_and_category_narrowing','description':'Upper-secondary duration category is at most two years; neither dropout nor an exact two-year course is assigned.',
  'evidence':[source(S,'/source_profile/base/education_level')], 'references':findings[4]['references'][:2]},
 {'kind':'measurement_narrowing','description':'General health excludes good/very good without choosing fair/bad/very bad. Both writers choose a middle category.',
  'evidence':[component(F,'health_good_general_health')], 'references':findings[4]['references'][2:]},
 {'kind':'unsupported_personal_causal_history','description':'Recorded history and established fictional timeline do not establish preceding instability or a moral consequence. This is not evidence that those experiences are impossible.',
  'evidence':[component(E,'crime_recorded_lagforing_history'),source(E,'/source_profile/life_record/timeline/1')], 'references':findings[5]['references']},
 {'kind':'ordinary_invention_not_measured_diet','description':'Not reporting the affordability barrier does not establish a balanced or varied protein diet. Such compatible ordinary fiction is allowed; the concern here is generic survey-shaped food prose, not a forbidden invention.',
  'evidence':[component(S,'ulf_E216'),component(E,'ulf_E216')], 'references':findings[1]['references'][:2]},
 {'kind':'source_scope_drift_control','description':'Fredrik has reserve visits at least once but less than quarterly. Frequent running in those reserves is an unsupported frequency intensification. Ordinary exercise frequency is a separate measure.',
  'evidence':[component(F,'som_nature_reserve'),component(F,'som_exercise')],
  'references':[ref(F,'notes','sports_persona','ofta i Täbys naturreservat')]},
 {'kind':'supported_outcomes_not_contradictions','description':'Both Emelie and Fredrik have a week-long trip assigned; financial constraints do not make the candidate trips contradictory. Existing work material already contains the named tools and curricula; they are not necessarily new writer inventions.',
  'evidence':[component(E,'ulf_F556'),component(F,'ulf_F556'),source(E,'/source_profile/established_work/work/tools')], 'references':[]}
]
for finding in source_findings:
    for e in finding['evidence']:
        assert pointer(by_id[e['id']],e['case_pointer'])==e['value'] and digest(e['value'])==e['sha256']
write_fixed_json(RUN/'source_reading.json',{'cases_sha256':digest(cases),'profile_hashes':hashes,'findings':source_findings,
    'scope':'Selected source-bound checks after full editorial reading, not exhaustive semantic certification.'})
write_fixed_json(RUN/'reading_verification.json',{'cases_sha256':digest(cases),'profile_hashes':hashes,
    'editorial_quotes_checked':sum(len(f['references']) for f in findings),
    'source_values_checked':sum(len(f['evidence']) for f in source_findings),
    'complete_fields_read':66,'complete_lists_read':12,'source_findings':len(source_findings)})
print(json.dumps({'editorial_findings':len(findings),'source_findings':len(source_findings),'decision':reading['decision']}))
