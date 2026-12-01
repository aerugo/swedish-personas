"""Source-checked whole-portrait reading of the frozen 0.25 three-person run."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "artifacts/rich/gemma_origin25_fresh3"
ELIN = "a321403d67f7113a41a2eb6d3f02128c"
PETER = "c327feb7fcd1dd461af8f1099266084c"
THOMAS = "0a89fc13c7c42b355dfe117843e31abf"
FIELDS = ("persona", "cultural_background", "professional_persona", "skills_and_expertise",
          "hobbies_and_interests", "career_goals_and_ambitions", "sports_persona",
          "arts_persona", "travel_persona", "culinary_persona", "healthcare_persona")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(person, path, *, quote=None, value=None):
    file = "profiles/" + person + ".json"
    data = json.loads((RUN / file).read_text())
    actual = data
    for token in path.strip("/").split("/"):
        actual = actual[int(token)] if isinstance(actual, list) else actual[token]
    if quote is not None:
        assert isinstance(actual, str) and quote in actual, (file, path, quote)
        return {"file": file, "path": path, "quote": quote}
    assert actual == value, (file, path, value, actual)
    return {"file": file, "path": path, "value": value}


def main():
    profiles = {p["id"]: p for p in map(json.loads, (RUN / "profiles.jsonl").read_text().splitlines())}
    assert set(profiles) == {ELIN, PETER, THOMAS}
    assert json.loads((RUN / "failures.json").read_text()) == []
    for p in profiles.values():
        assert all(isinstance(p["texts"].get(field), str) and p["texts"][field].strip() for field in FIELDS)
        assert p["skills_and_expertise_list"] and p["hobbies_and_interests_list"]
    ci = {ident: {a["id"]: i for i, a in enumerate(p["selected_components"])}
          for ident, p in profiles.items()}
    di = {ident: {d["id"]: i for i, d in enumerate(p["life_record"]["details"])}
          for ident, p in profiles.items()}
    findings = [
        {"title": "Elins vardag har några konkreta trådar, men få relationer utvecklas",
         "description": "Biblioteksbesök, kamrater på torget och delade hushållssysslor med Amira ger ett igenkännbart ungdomsliv. Vännerna förblir anonyma, och de flesta handlingar återges som aktivitetsreferat. Skildringen är mindre personlig än Julia Abieds i den uppskattade v1-prosan.",
         "evidence": [ref(ELIN, "/texts/hobbies_and_interests", quote="biblioteket i Tingsryd"),
                      ref(ELIN, "/texts/travel_persona", quote="torget i Tingsryd"),
                      ref(ELIN, "/texts/professional_persona", quote="plocka ur diskmaskinen")]},
        {"title": "Elins ursprung blir en schablon om två kulturer",
         "description": "Grundfaktum är endast att Elin är född i Sverige med två utrikes födda föräldrar. Livsbyggaren uppfinner Farid och Layla och en ospecificerad 'ursprungskultur'; skribenten gör detta till två världar som lever sida vid sida. Det är möjlig fiktion, men varken land, religion eller sådan kulturell uppdelning är statistiskt tilldelad. Berättelsen bör hellre visa familjens faktiska vardag än förklara henne genom en tänkt kulturell kontrast.",
         "evidence": [ref(ELIN, "/base/background", value="inrikes född med två utrikes födda föräldrar"),
                      ref(ELIN, "/life_record/details/%d/text" % di[ELIN]["d01"], quote="föräldrarnas ursprungskultur"),
                      ref(ELIN, "/texts/cultural_background", quote="dessa två världar sida vid sida")]},
        {"title": "Elins negativa och generiska fält kommer från livsanteckningarna",
         "description": "Att hon inte deltar i föreningsidrott blir en egen idrottspassage och påståendet att hon drar sig för tävling. God självskattad hälsa blir att hon saknar hälsobegränsningar. Måltidsfältet fylls med en allmän kulturblandning utan måltid, person eller maträtt. Detta är inte ett fel som enbart ligger i slutskribenten: motsvarande frånvaro och kulturformel finns redan i livsunderlaget.",
         "evidence": [ref(ELIN, "/life_record/details/%d/text" % di[ELIN]["d18"], quote="inte aktiv i någon idrottsförening"),
                      ref(ELIN, "/texts/sports_persona", quote="drar sig för tävlingsidrott"),
                      ref(ELIN, "/texts/culinary_persona", quote="blandning av kulturer"),
                      ref(ELIN, "/texts/healthcare_persona", quote="utan några hälsobringande begränsningar")]},
        {"title": "Peter har användbara personliga detaljer men tappar ett barn",
         "description": "Brädspelen med vänner, båten och livet med Sanna ger substans. Det äldsta barnet Erik finns i hushållsunderlaget, men ingen av de elva texterna nämner honom vid namn; de yngre barnen blir också bara 'barnen'. Relationerna får därför mindre särskild form än de kunde ha fått utan fler statistiska komponenter.",
         "evidence": [ref(PETER, "/texts/hobbies_and_interests", quote="varje vecka samlas Peter och hans vänner"),
                      ref(PETER, "/texts/travel_persona", quote="ruffade motorbåt"),
                      ref(PETER, "/life_record/household/members/4/name", value="Erik")]},
        {"title": "Peters lagföring får ett färdigt moraliskt förlopp utan underlag",
         "description": "Tilldelningen är en bred modellerad registrerad lagföringshistorik, inte brottets art, tidpunkt eller hans nuvarande syn. Livsanteckningen placerar den i yngre år och ger honom en tyst relation till händelsen; sluttexten säger att han har accepterat den som en del av sig själv. Detta är tillåten fiktion i princip, men den färdiga försoningskurvan och den värderande inledningen är generisk. Användarens Fredrik-exempel visar att det ibland är bättre att lämna hans tolkning okänd.",
         "evidence": [ref(PETER, "/selected_components/%d/value" % ci[PETER]["crime_recorded_lagforing_history"], value="yes"),
                      ref(PETER, "/selected_components/%d/origin" % ci[PETER]["crime_recorded_lagforing_history"], value="model_prior_assignment"),
                      ref(PETER, "/life_record/details/%d/text" % di[PETER]["d17"], quote="betraktar som en del av sitt förflutna"),
                      ref(PETER, "/texts/persona", quote="accepterat som en del av den man han blivit")]},
        {"title": "Peters hälsa och vanor ges förklaringar som måtten inte fastställer",
         "description": "Svåra sömnbesvär är tilldelade och får synas. Däremot gör texten naturpromenader och hantverk till stressbehandling, säger att spel aldrig varit ett problem och att alkohol alltid hålls inom rimliga gränser. PGSI-noll gäller det senaste året; alkoholtilldelningen säger minst veckovis bruk under screeningtröskeln. Dessa stödjer inte livslånga eller moraliska omdömen.",
         "evidence": [ref(PETER, "/texts/healthcare_persona", quote="aldrig utvecklats till ett problem"),
                      ref(PETER, "/texts/culinary_persona", quote="alltid inom rimliga gränser"),
                      ref(PETER, "/texts/sports_persona", quote="ventil för att hantera stress"),
                      ref(PETER, "/selected_components/%d/value" % ci[PETER]["gambling_participation_and_risk"], value="gambling_score_zero"),
                      ref(PETER, "/selected_components/%d/value" % ci[PETER]["alcohol_use_and_screen"], value="weekly_below_screen")]},
        {"title": "Thomas har det starkaste arbetsstoffet i urvalet",
         "description": "Mötet med besökare, växeln och Outlook-bokningar följer den redan etablerade receptionsrollen. Barnen Elin och Hugo bor på annan adress och får namn i bakgrundsfältet. Det är konkret, sammanhängande material som bör bevaras när andra stilproblem rättas.",
         "evidence": [ref(THOMAS, "/texts/professional_persona", quote="telefonväxeln och bokningar i Outlook"),
                      ref(THOMAS, "/texts/cultural_background", quote="barnen Elin och Hugo"),
                      ref(THOMAS, "/work_record/work/workplace", value="Länsstyrelsen i Västerbotten")]},
        {"title": "Thomas veckovisa alkoholkategori blir en daglig dryckesritual",
         "description": "Komponenten anger alkohol minst en gång i veckan och under självrapporterad screeningtröskel. Livsanteckningen omtolkar detta till vin eller öl till middagen de flesta kvällar och gör det till en vana för avkoppling; sluttexten skärper det till ett dagligt glas. Det är en tydlig frekvens- och motivationsglidning som proveniensetiketter och schema inte upptäcker.",
         "evidence": [ref(THOMAS, "/selected_components/%d/value" % ci[THOMAS]["alcohol_use_and_screen"], value="weekly_below_screen"),
                      ref(THOMAS, "/life_record/details/%d/text" % di[THOMAS]["d07"], quote="de flesta kvällar"),
                      ref(THOMAS, "/texts/culinary_persona", quote="Det dagliga glaset vin eller öl")]},
        {"title": "Samma terapeutiska berättarröst återkommer i tre olika liv",
         "description": "Elin får 'lugn framtoning' och ett allmänt engagemang för andras livsvillkor; Peter finner stabilitet och använder naturen för stress; Thomas finner trygghet i rutiner och rensar tankarna i naturen. Personerna har olika tilldelningar, men språket gör dem alla till välanpassade personer som återhämtar sig. Det försvagar både den önskade variationen och det konkreta innehåll som finns i underlaget.",
         "evidence": [ref(ELIN, "/texts/persona", quote="lugn framtoning"),
                      ref(PETER, "/texts/persona", quote="rutiner och familjen utgör den trygga basen"),
                      ref(THOMAS, "/texts/persona", quote="fasta rutinerna utgör ett nödvändigt ramverk"),
                      ref(THOMAS, "/texts/sports_persona", quote="rensa tankarna")]},
        {"title": "0.25-rättelsen är spårbar men löser inte andra livsfel",
         "description": "Peter fick en ursprungskorrigering för den modellerade lagföringskomponenten i båda livsförsöken. Första försöket stoppades ändå av två oförenliga födelseåldrar för barnen; andra försöket blev giltigt. Elin krävde ett livsanrop, Thomas två på grund av fel hänvisning till civilstånd. Rättelsen räddar smala metadatafel utan att skriva om ett liv eller dölja de andra felen.",
         "evidence": [ref(PETER, "/life_record/major_attributes/2/origin", value="model_prior_assignment"),
                      ref(THOMAS, "/life_record/major_attributes/0/component_ids/0", value="base:marital_status")]},
    ]
    for ident, p in profiles.items():
        all_text = " ".join(p["texts"].values())
        if ident == PETER:
            assert "Erik" not in all_text
    reading = {
        "profiles_jsonl_sha256": sha(RUN / "profiles.jsonl"),
        "summary": "Recept 0.25 gav tre fullständiga elvafältsporträtt och en exporterbar utvecklingskohort. Den smala ursprungsrättelsen fungerade i Peters fall. Som litterär lösning når urvalet inte målet: arbetsdetaljer och några relationer finns, men alla tre porträtt får generiska lugn/trygghet/förklaringsbågar, flera nej-svar blir meningar, och ett veckomått för alkohol blir en daglig vana. Den uppskattade v1-prosans konkretion och personlighet är inte konsekvent bevarad.",
        "scope": "Manuell helhetsläsning av 33 textfält och sex listor hos tre nya utvecklingspersoner, med käll-, livs- och skrivjämförelse. Urvalet är för litet för populations- eller litterär acceptans; inga nya externa mänskliga läsare eller automatiska stilpoäng påstås.",
        "complete_people_read": [ELIN, PETER, THOMAS],
        "failed_people_reviewed": [], "complete_fields_read": 33, "lists_read": 6,
        "findings": findings,
        "source_sha256": {str(path.relative_to(RUN)): sha(path) for path in
            [RUN / "sampled.json", RUN / "manifest.json", RUN / "profiles.jsonl", RUN / "failures.json",
             *(RUN / "profiles" / (ident + ".json") for ident in (ELIN, PETER, THOMAS))]},
    }
    (RUN / "editorial_reading.json").write_text(json.dumps(reading, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"people": 3, "fields": 33, "lists": 6, "findings": len(findings),
                      "references": sum(len(f["evidence"]) for f in findings)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
