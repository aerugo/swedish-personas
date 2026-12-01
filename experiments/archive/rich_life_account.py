"""Experimental fixed-core notes/account contracts; no production mode or calls.

Both arms receive exactly the same life input. Their output material differs,
while the source-backed and established fictional core is attached in code.
Validation checks typed records and linked family arithmetic, not prose truth,
source coverage or literary quality. The account is never ranked into passages
or put in the writer's fixed-fact ledger.
"""
import copy
import hashlib
import json

from rich_context import project_components
from rich_material import material_prompt, prompt_entrypoint, validate_material_annotations
from rich_pipeline import LIFE_SCHEMA_VERSION, base_context, validate_life
from rich_salience import passage_selection, prompt_selection
from experiments.archive.rich_salience_v03 import passage_selection as archived_passage_selection
import rich_styleguide as styleguide
from rich_material_references import CORE_KEYS

VERSION = "fixed-core-life-material-0.1"
ARMS = ("notes", "account")
_ATTRIBUTE_KEYS = {"attribute", "value", "origin", "component_ids", "reason"}

_COMMON_SYSTEM = """Du bygger ett rikt livsunderlag för en fiktiv person i samtida Sverige. Indata är base, components, narrative_priorities, fixed_core och eventuellt established_work. Läs dem som en helhet. Uppgifterna beskriver en syntetisk person, inte observationer av en verklig individ. Använd din kunskap om svenska vardagsliv för att ge de tilldelade förutsättningarna ett mänskligt sammanhang.

base och components är fasta. Följ uppgifternas betydelser, personkrets, tidsperioder och frekvensgränser även när du inte berättar ut dem. Grunduppgifternas health_observations gäller också. Luckor får fyllas med förenlig fiktion. Namn, bostadsområde och ursprung avgör inte identitet, tro eller beteende. Behåll ovanliga men möjliga kombinationer. Motiv och känslor är egna fiktiva val, inte följder som bevisas av ett medlemskap eller mätvärde.

fixed_core innehåller redan etablerade namn, pronomen, sysselsättning, familj, tidslinje och betydande uppgifter med ursprung. Dessa delar kopplas till ditt svar av programmet: skriv inte ut eller ersätt dem. Bevara de etablerade personernas relationer, åldrar och boende. Skilj egna registrerade barn från barn i hushållet, även sociala barn och huvudpersonen själv. Ett barn som flyttar in föds inte då; födelse, adoption och socialt föräldraskap är olika händelser. En okänd uppgift betyder inte noll. Tidslinjens ålder är huvudpersonens ålder vid händelsen. Ålder 0 är ett spädbarn, inte okänd ålder. En ny vardagsdetalj får utveckla en relation men inte ändra dessa förhållanden.

Om established_work.status är validated är titel, arbetsplats och arbetsuppgifternas betydelser fasta modellval. Utveckla människor, erfarenheter och handgrepp runt detta arbete utan att byta yrke eller arbetsområde. Arbetsfördelningen är fiktion, inte uppmätta frekvenser. Låt bara de arbetsdetaljer som hjälper porträttet få utrymme; materialet ska också rymma livet utanför arbetet. Kopiera inte hela arbetsschemat. För andra statusvärden ska ingen detaljerad aktuell arbetsprofil uppfinnas för att dölja luckan; använd kända grunduppgifter.

narrative_priorities anger valda tilldelningar att normalt ge verkligt innehåll. Betydelsefull historia och ovanliga tilldelade drag ska inte försvinna bland vanliga aktivitetsuppgifter. Urvalet är ingen disposition och ingen beställning av sorg, framgång eller en viss personlighet. Vanliga förhållanden kan få olika tyngd. Alla komponenter behöver inte berättas ut. Varken elände, lycka, en scen, en egenhet eller ett problem är obligatoriska ingredienser. Värme och små reaktioner får finnas utan en lärdom eller ett berättarbetyg.

Nya betydande familjeuppgifter, identiteter, religion, diagnoser, ekonomiska förhållanden, brott eller livshändelser ska redovisas separat i major_attribute_additions med origin model_prior_assignment och en tydlig reason. De får inte ersätta eller motsäga fixed_core, base, components eller established_work. Använd faktiska komponent- eller base:-id när de ger sammanhang; dessa id bevisar inte den nya modelluppgiften. Ett nytt antagande kan ha tom component_ids. Kopiera inte befintliga uppgifter till additions och logga inte varje vanlig handling. Listan får vara tom. Att ange ursprung gör inte ett motsägande tillägg giltigt.

Materialet ska handla om personens liv, inte innehålla instruktioner till nästa skribent. Svara endast med giltig JSON enligt armens struktur nedan."""

_ACCOUNT_METHOD = """Skriv life_account_sv som ett sammanhängande livsunderlag i tredje person om hur den här personens liv fungerar. Ge människor, handlingar och erfarenheter plats att utvecklas när de hör ihop; annat får stå för sig. Du får hitta på förenliga vardagsdetaljer, samtal, motiv och reaktioner. De fasta förhållandena gäller även när du inte berättar ut dem. Skriv med naturliga stycken, utan ämnesrubriker eller en genomgång av alla komponenter. Underlaget ska ge en senare skribent användbart stoff, men är inte elva färdiga fält och inte en sammanfattning av en separat lista. Låt sammanhanget bära texten utan att göra varje handling till ett omdöme om personen.

Omkring 600–1000 ord är en riktning när det finns stoff, inte en kvot eller en kvalitetsgräns. Låt omfattningen följa just detta liv. Generera inga parallella anteckningar, fältfördelningar, ankare per mening eller betydelsemarkeringar. Redovisa bara betydande nya modelluppgifter separat efter texten.

{"life_account_sv":"sammanhängande livsunderlag med naturliga stycken","major_attribute_additions":[{"attribute":"kort namn","value":"ny förenlig uppgift","origin":"model_prior_assignment","component_ids":[],"reason":"uttryckligt modellantagande"}]}"""

_NOTES_CONTRACT = """details har unika id. significance anger betydelsen i just detta liv: central, supporting eller incidental; inga fasta andelar gäller. anchor_ids hänvisar till befintliga komponenter, base:-id, andra nya detaljer eller etablerade household.members-id; established_work är ett möjligt ankare när en validerad arbetsprofil finns. Hänvisa aldrig till detaljen själv. En rent härledd anteckning får origin derived endast om hela innehållet följer av minst ett giltigt ankare. När du tillför människor, omständigheter, motiv eller handlingar används fictional_elaboration, även när du också utvecklar förankrade fakta. Ankaren anger då sammanhang, inte statistiskt belägg för hela handlingen.

{"details":[{"id":"d01","text":"konkret sakuppgift eller sammanhängande handling","anchor_ids":[],"origin":"fictional_elaboration|derived","significance":"central|supporting|incidental","entrypoint_candidate":false}],"major_attribute_additions":[{"attribute":"kort namn","value":"ny förenlig uppgift","origin":"model_prior_assignment","component_ids":[],"reason":"uttryckligt modellantagande"}]}"""


def _arm(arm):
    if arm not in ARMS:
        raise ValueError("Unsupported life-material arm: " + str(arm))


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _core_errors(core):
    if not isinstance(core, dict):
        return ["fixed core must be an object"]
    errors = []
    if set(core) != set(CORE_KEYS):
        errors.append("fixed core must contain exactly " + ", ".join(CORE_KEYS))
    if not isinstance(core.get("timeline"), list):
        errors.append("fixed core timeline must be a list")
    household = core.get("household")
    if not isinstance(household, dict) or not isinstance(household.get("members"), list):
        errors.append("fixed core household.members must be a list")
    if not isinstance(core.get("major_attributes"), list):
        errors.append("fixed core major_attributes must be a list")
    else:
        for index, item in enumerate(core["major_attributes"]):
            if not isinstance(item, dict):
                errors.append("fixed core major_attributes[" + str(index) + "] must be an object")
            elif (not isinstance(item.get("component_ids"), list)
                  or not all(isinstance(i, str) for i in item["component_ids"])):
                errors.append("fixed core major_attributes component_ids must be a list of strings")
    try:
        _json(core)
    except (TypeError, ValueError):
        errors.append("fixed core must contain finite JSON values")
    return errors


def _result_errors(result, core, arm):
    errors = _core_errors(core)
    if not isinstance(result, dict):
        return errors + ["life result must be an object"]
    material_key = "details" if arm == "notes" else "life_account_sv"
    if set(result) != {material_key, "major_attribute_additions"}:
        errors.append("life result must contain exactly " + material_key +
                      " and major_attribute_additions; fixed-core overrides are not allowed")
    if arm == "account":
        if not isinstance(result.get(material_key), str) or not result[material_key].strip():
            errors.append("life_account_sv must be a nonempty string")
    elif not isinstance(result.get(material_key), list):
        errors.append("details must be a list")
    additions = result.get("major_attribute_additions")
    if not isinstance(additions, list):
        return errors + ["major_attribute_additions must be a list"]
    # This is an identifier collision check, not a semantic paraphrase detector.
    reserved = {key.casefold() for key in CORE_KEYS}
    if isinstance(core, dict) and isinstance(core.get("major_attributes"), list):
        reserved.update(str(a.get("attribute", "")).strip().casefold()
                        for a in core["major_attributes"] if isinstance(a, dict))
    seen = set()
    for index, item in enumerate(additions):
        path = "major_attribute_additions[" + str(index) + "]"
        if not isinstance(item, dict) or set(item) != _ATTRIBUTE_KEYS:
            errors.append(path + " must contain attribute, value, origin, component_ids and reason")
            continue
        if not isinstance(item["attribute"], str) or not item["attribute"].strip():
            errors.append(path + ".attribute must be a nonempty string")
        else:
            ident = item["attribute"].strip().casefold()
            if ident in reserved or ident in seen:
                errors.append(path + " must not replace or duplicate an existing core attribute")
            seen.add(ident)
        if item["origin"] != "model_prior_assignment":
            errors.append(path + ".origin must be model_prior_assignment")
        if not isinstance(item["reason"], str) or not item["reason"].strip():
            errors.append(path + ".reason must explain the model assumption")
        if (not isinstance(item["component_ids"], list)
                or not all(isinstance(i, str) and i.strip() for i in item["component_ids"])):
            errors.append(path + ".component_ids must be a list of IDs")
    try:
        _json(result)
    except (TypeError, ValueError):
        errors.append("life result must contain finite JSON values")
    return errors


def life_system(arm, *, references=False):
    """Common source/family/work rules; only material/output contract differs."""
    _arm(arm)
    method = material_prompt() + "\n\n" + _NOTES_CONTRACT if arm == "notes" else _ACCOUNT_METHOD
    system = _COMMON_SYSTEM + "\n\n" + method
    if references:
        if arm != 'notes': raise ValueError('Reference catalog applies to notes only')
        from rich_material_references import INSTRUCTION
        system += '\n\n' + INSTRUCTION
    return system


def life_payload(row, assignments, anchors, core, established_work=None, *, references=False):
    """One arm-independent user payload. No old drafts or final prose enter it."""
    errors = validate_result({"life_account_sv": "Tekniskt strukturprov.",
                              "major_attribute_additions": []},
                             row, assignments, core, "account", established_work)
    if errors:
        raise ValueError("; ".join(errors))
    styleguide._check_plan(anchors, "anchors")
    if anchors.get("person_id") != row["id"]:
        raise ValueError("Anchor plan must belong to this person")
    payload = {
        "base": base_context(row["base"], precise=True),
        "components": project_components(assignments,
            row["base"]["grounded_dossier"]["population_reference_year"], precise=True),
        "narrative_priorities": copy.deepcopy(prompt_selection(anchors)),
        "fixed_core": copy.deepcopy(core),
        "life_schema_version": LIFE_SCHEMA_VERSION,
        "material_contract_version": VERSION,
    }
    if established_work is not None:
        payload["established_work"] = copy.deepcopy(established_work)
    if references:
        from rich_material_references import catalog, prompt_catalog
        payload['reference_catalog'] = prompt_catalog(catalog(row['base'], assignments, core, established_work))
    return payload


def assemble_life(core, result, arm):
    """Attach fixed core in code; never accept model-authored replacements."""
    _arm(arm)
    errors = _result_errors(result, core, arm)
    if errors:
        raise ValueError("; ".join(errors))
    life = copy.deepcopy(core)
    life["major_attributes"].extend(copy.deepcopy(result["major_attribute_additions"]))
    key = "details" if arm == "notes" else "life_account_sv"
    life[key] = copy.deepcopy(result[key])
    return life


def validate_result(result, row, assignments, core, arm, established_work=None, *, references=False):
    """Typed output/core and production family checks, never a prose judge.

    The account uses a private dummy detail only to reach the existing record
    validator. It is not returned, selected, or counted as empirical coverage.
    """
    _arm(arm)
    if references and arm != 'notes':
        return ['Reference catalog applies to notes only']
    errors = _result_errors(result, core, arm)
    if errors:
        return errors
    base_ids = set(base_context(row["base"], precise=True))
    input_ids = base_ids | {"base:" + k for k in base_ids} | {a["id"] for a in assignments}
    for item in result["major_attribute_additions"]:
        if item["attribute"].strip().casefold() in {i.casefold() for i in input_ids}:
            errors.append("major_attribute_additions must not replace an input attribute ID")
    life = assemble_life(core, result, arm)
    if arm == "account":
        life.pop("life_account_sv")
        used = input_ids | {m.get("id") for m in core.get("household", {}).get("members", [])
                            if isinstance(m, dict) and isinstance(m.get("id"), str)}
        dummy_id = "__account_structure_check__"
        while dummy_id in used:
            dummy_id += "_"
        life["details"] = [{"id": dummy_id, "text": "Tillfällig teknisk post för strukturkontroll.",
                            "origin": "fictional_elaboration", "anchor_ids": []}]
    try:
        errors.extend(validate_life(life, row, assignments, schema_version=LIFE_SCHEMA_VERSION,
                                    context_references=True, established_work=established_work,
                                    fixed_context=core if references else None))
    except (TypeError, KeyError, ValueError, AttributeError) as exc:
        # Malformed received records should be terminal validation failures,
        # not unhandled exceptions or an excuse to repair the source core.
        errors.append("malformed life record: " + type(exc).__name__)
    if arm == "notes":
        errors.extend(validate_material_annotations(life))
    return errors


def _archived_entrypoint(plan, person_id):
    if plan.get("person_id") != person_id:
        raise ValueError("Archived entrypoint must belong to this person")
    projected = prompt_entrypoint(plan)
    old_id = projected.pop("detalj_id", None)
    projected["arkiverat_ursprung"] = {
        "kind": "shared_archived_editorial_input",
        "plan_sha256": _digest(plan), "source_life_sha256": plan.get("life_sha256"),
        "source_detail_id": old_id,
        "meaning": "Ingången kommer från tidigare material; dess id hänvisar inte till en ny anteckning eller till en del av livsberättelsen.",
    }
    return projected


def writer_payload(row, assignments, life, anchors, arm, narrative_seed=0,
                   established_work=None, entrypoint=None):
    """Full v1 fact roles plus notes or one whole editable account.

    The caller uses rich_styleguide.SYSTEM unchanged and its existing eleven-
    field output normalizer/validator. This adapter is development-only.
    """
    _arm(arm)
    if not isinstance(life, dict):
        raise ValueError("life must be an object")
    material_key = "details" if arm == "notes" else "life_account_sv"
    if set(life) != set(CORE_KEYS) | {material_key}:
        raise ValueError("Assembled life has unexpected fields for arm " + arm)
    fixed = {k: copy.deepcopy(life[k]) for k in CORE_KEYS}
    errors = validate_result({material_key: life[material_key], "major_attribute_additions": []},
                             row, assignments, fixed, arm, established_work)
    if errors:
        raise ValueError("; ".join(errors))
    if (type(narrative_seed) is not int or anchors.get("person_id") != row["id"]
            or anchors.get("variant_seed") != narrative_seed):
        raise ValueError("Writer must retain this person's archived anchor seed")
    if arm == "notes":
        # New notes in this historical experiment must use their frozen anchor
        # policy, never relabel old anchors or apply current selection rules.
        select_passages = archived_passage_selection if anchors.get("version") == "rich-narrative-salience-0.3" else passage_selection
        passages = select_passages(row["id"], life, anchors, variant_seed=narrative_seed)
        payload = styleguide.build_payload(row["base"], assignments, life, anchors, passages,
                                           established_work=established_work, precise=True)
    else:
        # Empty scaffolding is private to the existing roles projection. It is
        # not a selector run or a claim that priorities appear in the account.
        empty_plan = {"version": anchors["version"], "kind": "passages",
                      "person_id": row["id"], "variant_seed": narrative_seed,
                      "anchor_plan_sha256": _digest(anchors), "anchors_rerolled": False,
                      "candidates": [], "selected": []}
        payload = styleguide.build_payload(row["base"], assignments,
                    {**fixed, "details": []}, anchors, empty_plan,
                    established_work=established_work, precise=True)
        payload["berattelsematerial"] = [{
            "text": life["life_account_sv"], "origin": "fictional_elaboration",
            "status": "redigerbart sammanhängande livsunderlag",
            "material_kind": "whole_life_account",
        }]
        passages = {"version": VERSION, "kind": "whole_account", "person_id": row["id"],
                    "variant_seed": narrative_seed, "anchor_plan_sha256": _digest(anchors),
                    "anchors_rerolled": False, "passage_selection_applied": False,
                    "material_sha256": hashlib.sha256(life["life_account_sv"].encode("utf-8")).hexdigest(),
                    "priority_coverage": "not_assessed", "prose_consistency": "not_assessed"}
    if entrypoint is not None:
        payload["redaktionell_ingang"] = _archived_entrypoint(entrypoint, row["id"])
    return payload, passages
