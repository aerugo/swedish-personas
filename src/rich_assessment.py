"""Evidence-located model assessment, distinct from deterministic validation.

Checking a quotation and its location prevents fabricated evidence; it does not
establish that the model's interpretation is right. Preserve every assessment for
adjudication, including false positives and missed defects.
"""
import json
import re
from pathlib import Path

DIMENSIONS = {"richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing"}
CATEGORIES = {"contradiction", "measurement_scope", "provenance", "thinness", "genericity", "language", "emotional_framing"}

PERMISSIONS = """Detta är syntetiska människor, inte dokumentation om verkliga personer.
Vardagsfiktion är uttryckligen tillåten: surfplatta, maträtter, boksmak, små inköp,
släktbesök, sparade fickpengar, vanor och detaljer om arbetssätt behöver ingen egen
statistisk källa. Granska om de passar livet. Ett null-värde för nuvarande yrke
förbjuder inte ett konkret tidigare yrke hos en pensionär. En modellbedömd större
uppgift som står i major_attributes är redovisad fiktion, inte automatiskt ett fel.
Notera osäkerheten separat utan att kräva att porträttet blir en registerparafras.
En ovanlig kombination kan fungera; normalisera inte alla människor.

Ett anchor_id är ett sammanhang eller ett villkor, inte ett påstående att källan
har uppmätt varje ord i detaljen. När origin är fictional_elaboration får en
förenlig detalj vara mer specifik än mätningen: veckoläsning kan bli flera böcker
i månaden, och någon som har råd med dator får ha köpt en dator. Detta är
uttryckligen tillåten fiktion, inte ett mätfel. Ett köp är inte ett empiriskt
belagt köpbeteende, men biografin behöver inte avstå från att nämna det.
En historisk händelse utesluter inte en liknande händelse under det senaste året.
Om en gammal händelse felaktigt märks som derived ur en årsfråga, rätta dess
ursprungsmärkning eller ankare; kräv inte att själva händelsen flyttas i tiden.
Ett socialt högtidsfirande är förenligt med icke-tro utan en särskild ursäktande
förklaring. Högtidens namn påstår inte att personen har en religiös övertygelse.
Om barn eller barnbarn redan förekommer i details men saknas i major_attributes,
föreslå att det befintliga modellantagandet registreras där. Familjen behöver
inte skrivas bort för att livsunderlagets logg är ofullständig.
Fiktiva personliga skäl och upplevelser är också tillåtna: att avstå alkohol för
sömnens skull eller känna stöd från sin partner kräver ingen kausal svensk
populationsstudie. Läs den länkade livsdetaljen innan du säger att skälet är nytt.
Att sluttexten återger sitt interna livsunderlag är avsikten, inte upprepning för
läsaren. Bedöm upprepning mellan de elva synliga texterna. Presens 'röker inte'
betyder inte 'har aldrig rökt'. Skapa inte en sådan livstidsuppgift i granskningen.

Jämför den exakta innebörden. En båttur visar inte båtägande. Kyrkomedlemskap är
inte tro, och personens medlemskap gäller inte automatiskt hela familjen. Veckovis
filmvisning kan kombineras med svensk film en gång i månaden. 'Inga böcker lästa'
kan kombineras med ljudböcker. Att ofta lyssna kräver inte täta biblioteksbesök.
Subjektivt lätt att få ekonomin att gå ihop kan samexistera med att avstå en viss
utgift. Sådana skillnader är inte i sig hårda motsägelser. Däremot är att ändra en
angiven frekvens, personkrets eller tidsperiod utan redovisning ett verkligt fel.
Läs detaljerna i hela livsunderlaget innan du kallar en uppgift nytillkommen.
"""

ISSUE_SCHEMA = """Varje fel ska ha formen
{"severity":"major|minor", "category":"contradiction|measurement_scope|provenance|thinness|genericity|language|emotional_framing",
"path":"JSON-pointer till ett textvärde, exempelvis /texts/persona eller /life_record/details/3/text",
"quote":"ett exakt sammanhängande citat ur just detta värde, utan egna ellipser",
"component_ids":["berörda komponent-id om några"], "life_detail_ids":["berörda d-id om några"],
"reason":"vad som faktiskt är fel", "suggestion":"minsta användbara ändring"}.
Skriv inte korrekta förhållanden som fel. Hänvisa inte till påhittade citat eller
ersätt citatet med en sammanfattning. Tom fellista är tillåten.
"""

LIFE_AUDIT_SYSTEM = """Granska ett delat livsunderlag före biografiskrivningen.
Kontrollera verkliga motsägelser, mätdefinitioner och proveniens mot base och
components. Var särskilt noga med barn/hushåll, kronologi, frekvenser, tro/medlemskap,
ursprung, hälsa och vad en källa faktiskt mäter. Komponenter behöver inte nämnas.
Titta också efter en lista av fristående enkätresultat där personen saknar konkret
liv, relationer eller vardag. Uppfinn inte fel för att fylla ett protokoll.
""" + PERMISSIONS + ISSUE_SCHEMA + """
Svara enbart med JSON:
{"issues":[], "authorized_fiction_examples":["d-id för väl fungerande vardagsfiktion"],
"uncertain_major_attributes":[{"attribute":"namn från major_attributes", "reason":"vilket antagande återstår"}],
"summary":"kort omdöme om livsunderlaget"}.
"""

REVIEW_SYSTEM = """Bedöm alla elva fält som ett sammanhängande svenskt personporträtt.
Läs hela porträttet och dess livsunderlag. Det ska vara rikt, konkret och individuellt,
med relationer och vardag som hänger ihop. Bedöm substans och idiom, inte bara längd.
Undvik både generisk välvilja och krav på elände eller en oväntad detalj i varje liv.
Vanliga intressen kan bli individuella genom konkreta sammanhang och relationer.
Skolbarn behöver skolliv i professional_persona, inte en påhittad affärsverksamhet.
Flagga upprepade förklaringar av samma ekonomiska brist, tomma hyllningar,
amerikaniserat självhjälpsspråk, konstlade sensmoraler och verkliga språkfel.
""" + PERMISSIONS + ISSUE_SCHEMA + """
Jämför uttryckligen med references: style_examples visar saklighet, konkretion och
svensk ton, inte befolkningsfrekvenser eller en föreskriven livshistoria. Den äldre
v3-biografin är en jämförelse för bredd och substans, inte ett ideal för ton. Den får
själv ha fel. Kräv inte samma detaljer i det nya porträttet och kopiera inte text.
Skala 1–5: 1 misslyckat, 3 användbart men tunt/generiskt, 4 rikt och trovärdigt med
mindre brister, 5 specifikt sammanhängande individuellt liv med naturligt språk.

new_major_attributes gäller ENDAST större egenskaper som tillkommit i den slutliga
texten utan stöd i livsunderlaget eller base/components. Vanliga detaljer hör inte
dit. Kontrollera household, timeline, major_attributes OCH details först.
JSON:
{"scores":{"richness":1,"individuality":1,"continuity":1,"plausibility":1,"swedish":1,"emotional_framing":1},
"issues":[],
"new_major_attributes":[{"attribute":"namn", "path":"/texts/fältnamn", "quote":"exakt citat",
"life_detail_ids_checked":["relevanta detaljer som faktiskt jämförts"], "reason":"varför detta är en stor nytillkommen egenskap"}],
"style_reference_comparison":{"reference_ids":["referens-id"], "reason":"konkret jämförelse av ton och detaljrikedom"},
"v3_substance_comparison":{"reference_id":"id", "verdict":"less|comparable|more|mixed", "reason":"konkret jämförelse"},
"summary":"samlat omdöme"}. Skriv endast JSON.
"""


def pointer_value(document, pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ValueError("Expected an absolute JSON pointer")
    value = document
    for part in pointer[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def quoted_at(document, path, quote):
    try:
        value = pointer_value(document, path)
    except (ValueError, KeyError, IndexError, TypeError):
        return False
    normal = lambda s: re.sub(r"\s+", " ", s).strip()
    return isinstance(value, str) and isinstance(quote, str) and bool(normal(quote)) and normal(quote) in normal(value)


def quotation_error(document, item, label):
    """Give repair concrete evidence without accepting invented quotations.

    Life details are arrays, so an off-by-one index is common. Return exact
    matching paths or the actual text at the submitted path, not a vague repeat
    of the schema. The reviewer must still supply a valid corrected assessment.
    """
    matches = []

    def walk(value, path):
        if isinstance(value, str):
            if quoted_at(document, path, item.get("quote")):
                matches.append(path)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, path + "/" + str(index))
        elif isinstance(value, dict):
            for key, child in value.items():
                walk(child, path + "/" + str(key).replace("~", "~0").replace("/", "~1"))

    # Evidence locations belong to the portrait/life, never the prompt notes or
    # a source definition which happens to contain the same words.
    for key in ("texts", "life_record"):
        if key in document:
            walk(document[key], "/" + key)
    prefix = label + " quote must occur verbatim at its path; "
    if matches:
        return prefix + "this exact quotation occurs at " + json.dumps(matches, ensure_ascii=False)
    try:
        actual = pointer_value(document, item.get("path"))
    except (ValueError, KeyError, IndexError, TypeError):
        actual = "[path does not exist]"
    return prefix + "quotation not found in the portrait/life. Actual value at submitted path: " + json.dumps(actual, ensure_ascii=False)[:1800]


def validate_assessment(result, document, references=None, life_only=False):
    errors = []
    component_ids = {a["id"] for a in document.get("components", {}).get("items", [])}
    component_ids |= {"base:" + k for k in document.get("base", {})}
    detail_ids = {a["id"] for a in document.get("life_record", {}).get("details", [])}
    if not isinstance(result.get("issues"), list):
        return ["issues must be an array"]
    for n, issue in enumerate(result["issues"]):
        if not isinstance(issue, dict):
            errors.append(f"issues[{n}] must be an object")
            continue
        if issue.get("severity") not in {"major", "minor"} or issue.get("category") not in CATEGORIES:
            errors.append(f"issues[{n}] needs valid severity/category")
        if not quoted_at(document, issue.get("path"), issue.get("quote")):
            errors.append(quotation_error(document, issue, f"issues[{n}]"))
        for key, allowed in (("component_ids", component_ids), ("life_detail_ids", detail_ids)):
            if not isinstance(issue.get(key), list) or not set(issue[key]) <= allowed:
                errors.append(f"issues[{n}] has invalid {key}")
        if not issue.get("reason") or not issue.get("suggestion"):
            errors.append(f"issues[{n}] needs a reason and suggestion")
    if life_only:
        if not isinstance(result.get("authorized_fiction_examples"), list) or not set(result.get("authorized_fiction_examples", [])) <= detail_ids:
            errors.append("authorized_fiction_examples must name existing detail ids")
        if not isinstance(result.get("uncertain_major_attributes"), list):
            errors.append("uncertain_major_attributes must be an array")
        return errors
    scores = result.get("scores", {})
    if not isinstance(scores, dict) or set(scores) != DIMENSIONS or any(type(v) is not int or not 1 <= v <= 5 for v in scores.values()):
        errors.append("Invalid six-dimension rating")
    if not isinstance(result.get("new_major_attributes"), list):
        errors.append("new_major_attributes must be an array")
    else:
        for n, item in enumerate(result["new_major_attributes"]):
            if not isinstance(item, dict) or not str(item.get("path", "")).startswith("/texts/") or not quoted_at(document, item.get("path"), item.get("quote")):
                errors.append(f"new_major_attributes[{n}] requires an exact quotation from final texts")
            if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip() for k in ("attribute", "reason")):
                errors.append(f"new_major_attributes[{n}] needs an attribute name and a reason why it is major, new and unsupported")
            if not isinstance(item, dict) or not isinstance(item.get("life_detail_ids_checked"), list) or not set(item["life_detail_ids_checked"]) <= detail_ids:
                errors.append(f"new_major_attributes[{n}] requires existing life detail ids checked, or an empty list")
    if references is not None:
        comparison = result.get("style_reference_comparison", {})
        if not isinstance(comparison, dict):
            comparison = {}
        ids = comparison.get("reference_ids", [])
        allowed = {x["id"] for x in references["style_examples"]}
        if not isinstance(ids, list) or not ids or not set(ids) <= allowed or not comparison.get("reason"):
            errors.append("Compare the actual supplied style references by id")
        comparison = result.get("v3_substance_comparison", {})
        if not isinstance(comparison, dict):
            comparison = {}
        if comparison.get("reference_id") != references["v3_example"]["id"] or comparison.get("verdict") not in {"less", "comparable", "more", "mixed"} or not comparison.get("reason"):
            errors.append("Compare substance with the actual supplied v3 reference")
    return errors


def reference_pack(root, age):
    """Use the pre-inference frozen set; deterministic age matching is textual only."""
    folder = Path(root) / "artifacts/rich/baseline_v1"
    styles = json.loads((folder / "style_targets.json").read_text())
    records = styles["references"]
    examples = [{"id": p["id"], "texts": {k: v for k, v in p["texts"].items()
                                           if k in {"persona", "professional_persona", "culinary_persona"}}}
                for p in records]
    v3 = json.loads((folder / "v3_reference_subset.json").read_text())
    if isinstance(v3, dict):
        v3 = v3.get("profiles", v3.get("records", []))
    index, closest = min(enumerate(v3), key=lambda item: abs(item[1].get("age", 40) - age))
    from grounded_population import FIELDS
    comparison = {"id": f"v3_frozen_{index:02d}", "age": closest["age"],
                  "texts": {k: closest[k] for k in FIELDS}}
    return {"style_examples": examples, "v3_example": comparison,
            "note": "Frozen authored style references and a matched v3 browsing example. Neither is a population target."}
