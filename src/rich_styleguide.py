"""Opt-in Swedish portrait writer, frozen from the user-valued v1 diagnostic.

The system prompt is embedded so production does not read mutable research files.
This projection edits no sampled facts or established family/history. All eligible
old detail drafts remain available; selection controls emphasis, not truth.
"""
import copy
import hashlib
import json

from rich_context import project_components
from rich_salience import _constraint_only_reason, prompt_selection, IDENTITY_RESPONSE_PLAN_VERSIONS
from rich_writer_interface import VERSION as WRITER_INTERFACE_VERSION

STYLE = "swedish-guide-v1"
VERSION = "swedish-styleguide-writer-1.0"
PAYLOAD_VERSION = "role-separated-writer-1.0"
MAX_TOKENS = 8192
TEMPERATURE = 0.7
PROMPT_SHA256 = "14b5407150c870be2730ecad7b686dda39e292abe7227de21263bd43d7e6e16b"

# Exact stripped writer_styleguide_sv_v1.txt used in gemma_styleguide_v1_8k.
SYSTEM = """STILGUIDE FÖR PERSONPORTRÄTT

Skriv ett fylligt, levande porträtt på ledig och precis svenska. Läsaren ska få
en bild av en person med ett eget liv. Saklighet och berättarlust får samsas.

Välj detaljer som säger något. Utveckla en handling, relation eller erfarenhet
när det hjälper läsaren att förstå personen. Visa vad personen faktiskt gör,
hur något går till eller vad som spelar roll i situationen. En väl vald detalj
kan bära mer än ett allmänt omdöme. Andra uppgifter kan sägas rakt och kort;
allt behöver inte göras till en scen.

Använd vanliga, konkreta ord och låt verb uttrycka handlingen. Gör det tydligt
vem som gör vad. Behåll nödvändiga yrkesord och förklara genom sammanhanget vad
arbetet innebär. Välj passiv form när den ger rätt fokus. Texten ska låta skriven
på svenska, med naturliga ordkombinationer, snarare än som ett registerutdrag.

Låt meningarna haka i varandra. Växla mellan kortare besked och längre meningar
som utvecklar ett samband. Rytmen ska följa tanken, inte ett mönster. Ge ett
innehåll utrymme innan du går vidare, och byt stycke när perspektivet ändras.
En tydlig berättelse får behålla en persons egenheter utan att förklara eller
snygga till allt.

Utgå från det prioriterade innehållet. Börja där det finns något att berätta om
just denna person. Fördela stoffet mellan de elva fälten så att varje del tillför
något. Återkommande relationer får utvecklas, men samma uppgift behöver inte
presenteras på nytt. Livets ton kommer från underlaget; fyllighet kräver varken
beröm, elände eller en sensmoral.

Beskriv personens liv, inte en inventering av sådant hen saknar eller inte gör.
Nej-svar om medlemskap, aktiviteter, spel, substanser och frånvaro av problem
ska stanna i underlaget, inte bli meningar i porträttet.
En ekonomisk begränsning eller en viktig bruten relation ska inte döljas bara
för att den uttrycks med en negation.

Fasta fakta och deras betydelse gäller genom hela texten. Inom det utrymme som
markerats för vardagsfiktion får du utveckla egna, förenliga detaljer och
förbättra svagt utkastmaterial. Tidigare modellformuleringar är inte stilförebilder.
Låt konkretionen ge personen liv utan att ändra de större omständigheterna.


UNDERLAGETS ROLLER
berattelsematerial är förslag på vardagsdetaljer, inte färdig text att bevara.
Du får utveckla, förena, ersätta och välja bort förslagen. Ett prioriterat ämne
kräver inte just det gamla utkastets handling. Använd etablerade yrkesbenämningar;
en bred arbetsbeskrivning är bättre än en påhittad titel.
givna_forhallanden anger grunduppgifter, familj och etablerad livshistoria.
prioriterade_uppgifter anger valda förhållanden att ge utrymme någonstans, särskilt
betydelsefull historia och ovanliga egenskaper. De är ingen disposition.
statistiska_ramar innehåller alla tilldelningar med betydelse och tidsperiod.
Delen endast_kontroll anger tysta begränsningar, inte berättelseämnen.

Utveckla vardagen med förenliga detaljer: ett samtal, en maträtt, ett handgrepp,
en liten reaktion. Ändra inte ålder, familj, barnantal, utbildning, arbete,
ursprung, identitet, religion, hälsotillstånd, ekonomi eller större livshändelser.
Behåll måttets personkrets, period och frekvens. Ett screeningutfall är ingen
fastställd diagnos. En högtidsrad kräver ingen uppfunnen familjetradition.
Källhänvisningar, registerord och kommentarer om saknade uppgifter hör till underlaget.

DISPOSITION OCH OMFÅNG
Låt personens eget innehåll bestämma ingången. Bakgrund och sammanhang har ingen
obligatorisk följd av uppväxt, religion och högtider. Porträtt ska inte referera
de tio andra fälten. Fylligheten ska komma från nytt innehåll, inte upprepning.
Sikta på omkring 600–850 ord totalt, med utrymme att avvika efter personens liv.
Det är ingen kvot. Alla elva fält ska ha åldersanpassat innehåll, med olika mycket
utrymme. Skriv ingen extra plan, analys, bedömning eller sammanfattning.

UTDATA
Svara endast med giltig JSON. Skriv alla elva fält som delar av samma porträtt,
med olika mycket utrymme efter innehållet och med hänsyn till personens ålder.
Varje fält ska ha minst åtta ord; det är en formatgräns, inte ett längdmål.
Listorna ska vara icke-tomma och innehålla konkreta kunskaper och intressen som
framgår av texterna. Skriv ingen extra plan, analys, bedömning eller sammanfattning.

{"texter":{"Porträtt":"text","Bakgrund och sammanhang":"text","Arbetsliv och vardag":"text","Kunskaper och färdigheter":"text","Intressen":"text","Planer och ambitioner":"text","Rörelse och idrott":"text","Konst och kultur":"text","Resor och utflykter":"text","Mat och måltider":"text","Hälsa och omsorg":"text"},"kunskaper":["konkret förmåga"],"intressen":["konkret intresse"]}"""


STYLE_V3 = "swedish-guide-v3"
STYLES = (STYLE, STYLE_V3)
VERSION_V3 = "swedish-styleguide-writer-1.1"
# A prompt-only development revision. Keep the user-valued v1 intact so the
# same fixed lives and role projection can be compared without input changes.
SYSTEM_V3 = SYSTEM.replace(
    "allt behöver inte göras till en scen.",
    """allt behöver inte göras till en scen.

Låt handlingen och samspelet bära beskrivningen. Efter en konkret detalj kan du
gå vidare utan att förklara vilken god egenskap, utveckling eller nytta den visar.
Värme, stolthet och personliga tolkningar får finnas kvar, men ge dem en förankring
i just den här personen. Beskriv också barn utförligt, med ord som passar deras
lekar, frågor och önskningar; undvik att bedöma dem som anställda eller redovisa
deras färdigheter som prestationer.""").replace(
    """Låt personens eget innehåll bestämma ingången. Bakgrund och sammanhang har ingen
obligatorisk följd av uppväxt, religion och högtider. Porträtt ska inte referera
de tio andra fälten. Fylligheten ska komma från nytt innehåll, inte upprepning.""",
    """Låt personens eget innehåll bestämma ingången. Bakgrund och sammanhang kan ta
avstamp i en relation, ett vägval eller något i det nuvarande livet och sedan
röra sig bakåt eller framåt i tiden. Välj en ingång som har substans i underlaget;
en inledning om födelse eller uppväxt är ett möjligt val, inte standard. Ge den
valda tråden utrymme utan att ordna resten som en checklista över uppväxt, religion
och högtider. Porträtt ska inte referera de tio andra fälten. Fylligheten ska komma
från nytt innehåll, inte upprepning.""")
PROMPT_V3_SHA256 = "6a7c5f98050666243a2421c2c592d79a03e6803137822d341745b634f50999d6"


def system_prompt(style=STYLE):
    if style == STYLE:
        return SYSTEM
    if style == STYLE_V3:
        return SYSTEM_V3
    raise ValueError("Unsupported writer style: " + str(style))


def contract(style=STYLE, *, integrated=False, brief="full"):
    """Return metadata bound to this exact prompt, projection and request budget."""
    if hashlib.sha256(SYSTEM.encode()).hexdigest() != PROMPT_SHA256:
        raise ValueError("Frozen Swedish style-guide prompt changed without a new version")
    system = system_prompt(style)
    prompt_hash = PROMPT_SHA256 if style == STYLE else PROMPT_V3_SHA256
    if hashlib.sha256(system.encode()).hexdigest() != prompt_hash:
        raise ValueError("Swedish style-guide prompt changed without a new version")
    if brief not in ("full", "canonical", "adjacent", "budget-canonical"):
        raise ValueError("Unsupported writer brief: " + str(brief))
    result = {"style": style, "version": VERSION if style == STYLE else VERSION_V3,
            "payload_version": "role-separated-writer-1.1" if integrated else PAYLOAD_VERSION,
            "prompt_sha256": prompt_hash, "max_tokens": MAX_TOKENS,
            "temperature": TEMPERATURE, "writer_interface": WRITER_INTERFACE_VERSION}
    if brief == "canonical":
        from rich_writer_brief import VERSION as BRIEF_VERSION
        result.update(payload_version="canonical-writer-brief-1.0", writer_brief=BRIEF_VERSION)
    elif brief == "adjacent":
        from rich_statistical_brief import VERSION as BRIEF_VERSION
        result.update(payload_version="adjacent-statistical-writer-0.1", writer_brief=BRIEF_VERSION)
    elif brief == "budget-canonical":
        from rich_writer_budget import VERSION as BRIEF_VERSION
        result.update(payload_version=BRIEF_VERSION, writer_brief=BRIEF_VERSION)
    return result


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def _check_plan(plan, kind):
    if not isinstance(plan, dict) or plan.get("kind") != kind:
        raise ValueError("Expected archived narrative " + kind + " plan")
    # prompt_selection checks the supported selector version without rerolling.
    prompt_selection(plan)
    candidates = plan.get("candidates")
    if not isinstance(candidates, list) or any(not isinstance(c, dict) for c in candidates):
        raise ValueError("Narrative candidates must be objects")
    ids = [c.get("id") for c in candidates]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Narrative candidate IDs must be unique")
    if any(type(c.get("selected")) is not bool for c in candidates):
        raise ValueError("Narrative selection flags must be boolean")
    if plan["selected"] != [c for c in candidates if c["selected"]]:
        raise ValueError("Narrative selected list disagrees with archived candidates")
    if any(c.get("narrative_exclusion_reason") for c in plan["selected"]):
        raise ValueError("Constraint-only material cannot be a narrative priority")


def build_payload(base, assignments, life, anchors, passages, *,
                  established_work=None, entrypoint=None, precise=False, scope_clarifications=False,
                  relationship_context=None):
    """Build the v1 roles from existing decisions, without sampling or mutation.

    Unlike the two-case diagnostic, there are no person-specific corrections and
    no major-attribute omissions. Existing prose in details is editable drafting
    material; its original origin, anchors and selection flag remain explicit.
    Non-detail life fields remain fixed, including model-origin family/history,
    except the explicitly opted-in relationship interpretation and household
    description projected alongside their separate source axes below.
    """
    from rich_pipeline import base_context  # Avoid an import cycle at module load.

    relationship_material = None
    if relationship_context is not None:
        from rich_relationships import build_context, validate_interpretation, writer_context
        errors = validate_interpretation(life, relationship_context, require_schema=True)
        if errors:
            raise ValueError("; ".join(errors))
        if _digest(relationship_context) != _digest(build_context(base, assignments)):
            raise ValueError("Relationship context differs from supplied source axes")
        relationship_material = writer_context(life, relationship_context)

    _check_plan(anchors, "anchors")
    _check_plan(passages, "passages")
    if (anchors.get("person_id") != passages.get("person_id") or
            anchors.get("variant_seed") != passages.get("variant_seed") or
            passages.get("anchor_plan_sha256") != _digest(anchors) or
            passages.get("anchors_rerolled") is not False):
        raise ValueError("Passage plan must retain the supplied anchor-plan lineage")
    details = life.get("details")
    if not isinstance(details, list) or any(not isinstance(d, dict) for d in details):
        raise ValueError("Life details must be objects")
    detail_ids = [d.get("id") for d in details]
    if any(not isinstance(i, str) or not i for i in detail_ids) or len(set(detail_ids)) != len(detail_ids):
        raise ValueError("Life detail IDs must be unique")
    passage_by_id = {c["id"]: c for c in passages["candidates"] if c["id"].startswith("detail:")}
    if set(passage_by_id) != {"detail:" + i for i in detail_ids}:
        raise ValueError("Passage plan must cover exactly the supplied life details")
    material = []
    for detail in details:
        candidate = passage_by_id["detail:" + detail["id"]]
        if candidate.get("detail_hash") != _digest(detail) or candidate.get("content") != detail.get("text"):
            raise ValueError("Passage plan is stale for detail: " + detail["id"])
        if candidate.get("narrative_exclusion_reason"):
            continue
        material.append({**copy.deepcopy(detail), "prioriterad": candidate["selected"],
                         "status": "redigerbart fiktivt utkast"})
    material.sort(key=lambda d: (not d["prioriterad"], d["id"]))
    constraints = project_components(assignments, base["grounded_dossier"]["population_reference_year"],
                                     precise=precise, scope_clarifications=scope_clarifications)
    items = constraints.pop("items")
    # Apply reviewed response semantics only to explicitly versioned new plans.
    # Reconstructing old writer payloads must keep their original partition.
    response_semantics = anchors["version"] in IDENTITY_RESPONSE_PLAN_VERSIONS
    by_id = {a["id"]: a for a in assignments} if response_semantics else {}
    def silent(item):
        return _constraint_only_reason(item["id"], item.get("value"), by_id.get(item["id"]))
    constraints["innehall"] = [i for i in items if not silent(i)]
    constraints["endast_kontroll"] = [i for i in items if silent(i)]
    silent_ids = {i["id"] for i in constraints["endast_kontroll"]}
    for candidate in anchors["selected"]:
        linked = candidate.get("anchor_ids", [])
        if linked and all(i in silent_ids for i in linked):
            raise ValueError("Absence-only facts cannot be a narrative priority")
    fixed = {k: copy.deepcopy(v) for k, v in life.items() if k != "details"}
    if relationship_material is not None:
        fixed["household"].pop("description", None)
        fixed.pop("relationship_interpretation")
    payload = {"berattelsematerial": material,
            "prioriterade_uppgifter": copy.deepcopy(prompt_selection(anchors)),
            "givna_forhallanden": {"base": base_context(base, precise=precise), "liv": fixed},
            "statistiska_ramar": constraints,
            "writer_interface_version": WRITER_INTERFACE_VERSION}
    if established_work is not None:
        payload["givna_forhallanden"]["etablerat_arbete"] = copy.deepcopy(established_work)
    if entrypoint is not None:
        from rich_material import prompt_entrypoint
        payload["redaktionell_ingang"] = prompt_entrypoint(entrypoint)
    if relationship_material is not None:
        payload["relationssammanhang"] = relationship_material
    return payload
