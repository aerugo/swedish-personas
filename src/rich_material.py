"""Optional concrete life notes and an auditable background opening choice.

The opening is sampled from model-marked material already in the person's life.
It does not assign traits, choose an emotional arc, or certify a note's meaning.
"""
import copy
import hashlib
import json

MATERIAL_VERSION = "rich-life-material-notes-0.1"
ENTRYPOINT_VERSION = "rich-background-entrypoint-0.1"
VERSION = MATERIAL_VERSION
TARGET_FIELD = "cultural_background"

_MATERIAL_PROMPT = """Bygg först ett förråd av konkreta livsanteckningar. Anteckningarna är råmaterial, inte färdiga minibiografier om olika livsområden och inte ett utkast till elva textfält. En anteckning ska ge skribenten en användbar uppgift att berätta vidare från. Skriv oftast en eller två meningar per anteckning. Några saker behöver bara en kort uppgift, andra behöver en sammanhängande följd av handlingar.

Som riktning kan ett utvecklat livsunderlag behöva omkring 20–35 distinkta anteckningar, men antalet är inte en kvot eller ett kvalitetsmått. Ett spädbarn eller en avgränsad vardag kan behöva färre; ett stillsamt vuxenliv kan ändå ha gott om konkret innehåll. Upprepa inte en sak i flera omskrivningar för att fylla ut. Stanna inom ungefär 600–1000 ord berättande råmaterial när det finns stoff för det. Fördela inte anteckningarna jämnt mellan ämnen. Välj själv vad just detta liv behöver och låt underlaget ge skribenten mer att välja ur än en sluttext kan rymma.

Utveckla några av personens egna trådar så att människor och handlingar hänger ihop över flera anteckningar. Den som kommer förbi har en relation till personen; något faktiskt görs under besöket. Den som kan något använder det till en uppgift. En sak kan leda vidare till en annan utan att mynna ut i en lärdom. Behåll också fristående små uppgifter. Skilj meningsfulla led i en handling från dekor: ett föremåls färg ersätter inte vad personen gör med det.

Exempel på hur flera små anteckningar kan höra ihop, inte innehåll att kopiera: hon hämtar sin bror efter hans kvällspass; de handlar på vägen hem; han skickar ibland inköpslistan först när hon redan har parkerat. En annan person kan ha ett helt annat och helt friktionsfritt förlopp. Alla behöver inte en scen, ett problem, en egenhet eller ett särskilt mål. Irritation och glädje får vara små och behöver ingen moralisk upplösning. Skriv inte att personen därför är empatisk, skicklig, balanserad eller trygg när själva handlingen redan säger något.

Använd vardagskunskap för förenliga konkreta detaljer och låt några val bli specifika nog att tillhöra personen. Ett namngivet djur, en faktisk rätt eller hur en vänskap fungerar kan ge mer än ytterligare en allmän formulering om ett intresse. Inget av detta är obligatoriska ämnen. Skapa inte nya diagnoser, familjehändelser eller identiteter bara för att få material; betydande tillägg följer fortfarande kraven på major_attributes och källornas begränsningar. Statistiska uppgifter och egna fiktiva val ska förbli åtskilda.

narrative_priorities anger vilka tilldelade drag som normalt ska få verkligt innehåll i underlaget. Behåll viktig historia och ovanliga tilldelade drag bland anteckningarna, men gör inte varje vanlig komponent till ett ämne. En utebliven aktivitet är inte en berättelse i sig. Låt positiva handlingar i en blandad anteckning stå på egna ben i stället för att förklara dem med att något annat saknas. Varken elände, lycka eller ett visst känsloläge ska finnas som obligatorisk ingrediens.

Varje details-post behåller id, text, anchor_ids, origin och significance. Den får dessutom ha entrypoint_candidate:true eller false. Markera några genuina öppningsmöjligheter för Bakgrund och sammanhang bland de konkreta anteckningar du redan har skapat. Det ska gå att börja där och förstå något om den här personens liv; det behöver inte börja med födelse eller uppväxt. En etablerad separation eller förlust kan vara lika lämplig som en vardaglig relation. Markeringen avser innehåll, inte positiv känsla. Markera inte rena negativa enkätsvar, källsammanfattningar, berättarbetyg eller instruktioner. Ingen särskild sorts ingång eller ett visst antal kandidater krävs. Saknas en lämplig kandidat får markeringen utelämnas.

En senare, slumpad ingång bestämmer bara var Bakgrund och sammanhang börjar. Den ersätter inte personens historia: utbildning, tidigare erfarenheter, viktiga relationer och valda ovanliga drag ska fortfarande kunna berättas på naturliga ställen i helheten. Ge varje anteckning tillräckligt sammanhang för att inte bli obegriplig om någon annan anteckning väljs bort. Använd anchor_ids till relaterade detalj-id där ett faktiskt beroende finns.
"""


def material_prompt():
    """Replacement for material-method paragraphs; keep source/family rules."""
    return _MATERIAL_PROMPT


def material_contract():
    """Version/hash receipt for this opt-in method, not a quality guarantee."""
    return {"version": MATERIAL_VERSION,
            "prompt_sha256": hashlib.sha256(material_prompt().encode("utf-8")).hexdigest(),
            "entrypoint_version": ENTRYPOINT_VERSION,
            "candidate_annotation": "entrypoint_candidate",
            "target_field": TARGET_FIELD}


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def validate_material_annotations(life):
    """Only validate optional annotation types; no count or prose-quality gate."""
    errors = []
    for index, detail in enumerate(life.get("details", [])):
        if (isinstance(detail, dict) and "entrypoint_candidate" in detail
                and not isinstance(detail["entrypoint_candidate"], bool)):
            errors.append("details[" + str(index) + "].entrypoint_candidate must be boolean when present")
    return errors


def choose_entrypoint(life, person_id, seed=0):
    """Choose from explicit fictional candidates, independent of demographics.

    Each ID receives a seeded hash priority, so input reordering or adding an
    ineligible note cannot change the choice. The exact life is separately
    fingerprinted for replay. A missing candidate is a logged no-choice.
    Marking an absence as affirmative fiction remains a model error; code does
    not pretend to classify free text, infer valence or certify the annotation.
    """
    if not isinstance(person_id, str) or not person_id.strip():
        raise ValueError("person_id must be a nonempty string")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer")
    if not isinstance(life, dict) or not isinstance(life.get("details", []), list):
        raise ValueError("life.details must be a list")
    errors = validate_material_annotations(life)
    if errors:
        raise ValueError("; ".join(errors))
    candidates, excluded, seen = [], [], set()
    for index, detail in enumerate(life.get("details", [])):
        if not isinstance(detail, dict):
            raise ValueError("details[" + str(index) + "] must be an object")
        ident = detail.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in seen:
            raise ValueError("Life detail IDs must be unique nonempty strings")
        seen.add(ident)
        if detail.get("entrypoint_candidate") is not True:
            excluded.append({"id": ident, "reason": "not_marked_as_candidate"})
        elif detail.get("origin") != "fictional_elaboration":
            excluded.append({"id": ident, "reason": "not_fictional_material"})
        elif not isinstance(detail.get("text"), str) or not detail["text"].strip():
            excluded.append({"id": ident, "reason": "empty_text"})
        else:
            candidates.append(detail)
    candidates.sort(key=lambda detail: detail["id"])
    scores = {detail["id"]: _digest(
        [ENTRYPOINT_VERSION, person_id, seed, "candidate", detail["id"]])
        for detail in candidates}
    chosen = min(candidates, key=lambda detail: (scores[detail["id"]], detail["id"])) if candidates else None
    selected = None if chosen is None else {
        "detail_id": chosen["id"], "text": chosen["text"],
        "anchor_ids": copy.deepcopy(chosen.get("anchor_ids", [])),
        "origin": chosen["origin"]}
    return {
        "version": ENTRYPOINT_VERSION, "person_id": person_id, "seed": seed,
        "target_field": TARGET_FIELD, "life_sha256": _digest(life),
        "candidate_ids": [detail["id"] for detail in candidates],
        "candidate_priorities_sha256": scores,
        "selected": selected,
        "status": "selected" if selected else "no_eligible_candidate",
        "excluded": sorted(excluded, key=lambda detail: detail["id"]),
        "policy": "Lowest seeded hash among explicitly marked fictional notes; no topic, sentiment, demographic or prevalence weights.",
    }


def prompt_entrypoint(plan):
    """Small Swedish writer projection; sampling/debug fields stay in receipts."""
    if plan.get("version") != ENTRYPOINT_VERSION or plan.get("target_field") != TARGET_FIELD:
        raise ValueError("Unsupported background entrypoint plan")
    chosen = plan.get("selected")
    if chosen is None:
        if plan.get("status") != "no_eligible_candidate":
            raise ValueError("Missing selected entrypoint")
        return {"fält": "Bakgrund och sammanhang",
                "instruktion": "Ingen särskild ingång är vald. Välj en naturlig början ur personens liv. Behåll viktig historia och relevanta relationer i helheten utan att rada upp alla grundfakta."}
    if (plan.get("status") != "selected" or not isinstance(chosen, dict)
            or chosen.get("detail_id") not in plan.get("candidate_ids", [])
            or not isinstance(chosen.get("text"), str) or not chosen["text"].strip()):
        raise ValueError("Invalid selected entrypoint")
    return {"fält": "Bakgrund och sammanhang", "detalj_id": chosen["detail_id"],
            "stoff": chosen["text"],
            "instruktion": "Börja Bakgrund och sammanhang i den valda anteckningens innehåll, med egen formulering. Utveckla därifrån relevant sammanhang och historia. Ingången ersätter inte viktiga erfarenheter, utbildning eller relationer; placera dem naturligt här eller i andra fält. Rada inte rutinmässigt upp födelseort, uppväxt, tro och hushåll. Hitta inte på samband för att knyta ihop allt."}
