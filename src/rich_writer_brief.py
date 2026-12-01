"""Opt-in writer projection; no model call, selection draw or factual repair.

Source meanings, family/history, work and every eligible draft remain intact.
Only proven duplicate priority text and already-consumed selector diagnostics
leave the prompt. Full records/plans remain in the caller's archived sidecars.
Unknown source fields are copied verbatim; unfamiliar prompt roles or draft
fields fail closed rather than silently receiving an editorial interpretation.
"""
import copy
import json

from rich_context import PERIOD_SV

VERSION = "canonical-writer-brief-0.1"
READING_GUIDANCE = (
    "Grunduppgifterna i base och måttens exakta betydelse, personkrets, period och frekvens i "
    "statistiska_ramar har företräde framför tidigare modellreferat. Referenser i "
    "prioriterade_uppgifter pekar på dessa uppgifter; eventuell content behåller information "
    "som inte kan ersättas av referenserna. Prioriteringarna är oförändrade och är ingen disposition. "
    "Etablerade personer, relationer, åldrar, familjeförhållanden, större livshändelser och arbete "
    "ger kontinuitet åt den fiktiva personen. Att de ligger fast gör dem inte till uppmätt statistik. "
    "Modellens sammanfattande omdömen om personlighet, motiv och vanor är däremot förslag, "
    "även när de står i ett tidigare livsreferat. berattelsematerial är redigerbart stoff: "
    "behåll fasta förhållanden och källornas betydelse när du utvecklar eller ersätter vardagsdetaljer. "
    "Ett ankare gör inte hela den länkade formuleringen till ett källbelagt faktum. "
    "Även oprioriterat stoff finns kvar; valet av uppgifter och deras status har inte ändrats."
)

_REQUIRED = frozenset(("berattelsematerial", "prioriterade_uppgifter", "givna_forhallanden",
                       "statistiska_ramar", "writer_interface_version"))
_OPTIONAL = frozenset(("redaktionell_ingang",))
_LIFE_FIELDS = frozenset(("preferred_name", "pronouns", "current_activity", "family_accounting",
                          "household", "timeline", "major_attributes"))
_DETAIL_FIELDS = frozenset(("id", "text", "fields", "anchor_ids", "origin", "prioriterad",
                            "status", "significance", "entrypoint_candidate"))
_PRIORITY_FIELDS = frozenset(("id", "anchor_ids", "detail_ids", "content", "reason"))
_BASE_LABELS = {"marital_status": "Civilstånd", "education_level": "Utbildningsbakgrund",
                "occupation": "Yrke", "employment_status": "Sysselsättning",
                "background": "Registrerad bakgrund", "country_of_birth": "Födelseland"}


def _objects(value, label):
    if not isinstance(value, list) or any(not isinstance(v, dict) for v in value):
        raise ValueError(label + " must be a list of objects")
    return value


def _ids(value, label):
    if (not isinstance(value, list) or any(not isinstance(v, str) or not v for v in value)
            or len(value) != len(set(value))):
        raise ValueError(label + " must contain unique nonempty references")
    return value


def _unique(items, label):
    ids = [item.get("id") for item in items]
    _ids(ids, label)
    return dict(zip(ids, items))


def _human(value):
    return value if isinstance(value, str) else json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _priority_text(label, value, period=None, unit=None):
    text = label + ": " + _human(value)
    if period:
        text += "; måttets period: " + str(period)
    if unit:
        text += "; enhet: " + str(unit)
    return text


def _recoverable_text(item):
    """Exact string reconstructions only; never decide semantic equivalence.

    A precise scope clarification can differ from the old selector summary.
    Keep that summary unless it is literally reconstructable from this payload;
    the guidance gives source meanings precedence over any retained paraphrase.
    """
    variants = set()
    if "label_sv" in item:
        value = item.get("value_sv")
        if value is None:
            value = item["value"]
        variants.add(_priority_text(item["label_sv"], value,
                                    item["reference_period"], item["unit"]))
    statement = item.get("sv")
    if isinstance(statement, str):
        variants.add(statement)
        # Reverse only the literal formatting used by rich_context._statement.
        # Frequency and precise-scope rewrites do not match this reconstruction.
        body = statement[:-1] if statement.endswith(".") else statement
        period = PERIOD_SV.get(item["reference_period"])
        suffix = " (" + period + ")" if period else ""
        if suffix and body.endswith(suffix):
            body = body[:-len(suffix)]
        if ": " in body:
            label, value = body.split(": ", 1)
            variants.add(_priority_text(label, value, item["reference_period"], item["unit"]))
    return variants


def _redundant_priority(content, references, recoverable):
    if not references:
        return False  # A model-only priority must retain its actual content.
    lines = content.split("\n")
    if len(lines) != len(references):
        return False
    remaining = list(lines)
    for ref in references:
        matches = [line for line in remaining if line in recoverable.get(ref, set())]
        if len(matches) != 1:
            return False
        remaining.remove(matches[0])
    return not remaining


def build_brief(full_payload):
    """Return the canonical role projection without mutating the full payload.

    Statistical rows and their content/silent partition are unchanged. No draft
    is removed or reordered, including unselected fiction. Canonical work is
    unchanged. The source-bound caller must still validate plans and receipts;
    this function does not authenticate a self-contained payload's provenance.
    """
    if (not isinstance(full_payload, dict) or not _REQUIRED <= set(full_payload)
            or set(full_payload) - _REQUIRED - _OPTIONAL):
        raise ValueError("Unsupported full writer payload roles")
    given = full_payload["givna_forhallanden"]
    if (not isinstance(given, dict) or not {"base", "liv"} <= set(given)
            or set(given) - {"base", "liv", "etablerat_arbete"}
            or not isinstance(given["base"], dict) or not isinstance(given["liv"], dict)
            or set(given["liv"]) - _LIFE_FIELDS):
        raise ValueError("Unsupported fixed-life fields; review their role before projection")
    frame = full_payload["statistiska_ramar"]
    if not isinstance(frame, dict) or not {"innehall", "endast_kontroll", "shared_rules", "global_rules"} <= set(frame):
        raise ValueError("Missing source constraints or shared meaning rules")
    rows = _objects(frame["innehall"], "Source content") + _objects(frame["endast_kontroll"], "Silent constraints")
    facts = _unique(rows, "Source IDs")
    recoverable = {}
    for ident, item in facts.items():
        if not {"id", "value", "origin", "unit", "reference_period"} <= set(item):
            raise ValueError("Incomplete source meaning: " + ident)
        if not isinstance(item["reference_period"], str) or not isinstance(item["unit"], str):
            raise ValueError("Invalid source scope: " + ident)
        for rule in item.get("rule_ids", []):
            if rule not in frame["shared_rules"]:
                raise ValueError("Unknown shared meaning rule: " + str(rule))
        recoverable[ident] = _recoverable_text(item)
    base = given["base"]
    for key, label in _BASE_LABELS.items():
        if key in base:
            recoverable["base:" + key] = {_priority_text(label, base[key], unit="person")}
    details = _objects(full_payload["berattelsematerial"], "Story material")
    detail_by_id = _unique(details, "Detail IDs")
    priorities = _objects(full_payload["prioriterade_uppgifter"], "Priorities")
    _unique(priorities, "Priority IDs")
    known = set(facts) | {"base:" + key for key in base}
    detail_refs = set(detail_by_id) | {"d:" + ident for ident in detail_by_id}
    if known & detail_refs or len(detail_refs) != 2 * len(detail_by_id):
        raise ValueError("Ambiguous source/detail reference IDs")
    known.update(detail_refs)
    members = given["liv"].get("household", {}).get("members", [])
    member_ids = [m["id"] for m in members if isinstance(m, dict) and "id" in m]
    if len(member_ids) != len(set(member_ids)) or set(member_ids) & known:
        raise ValueError("Ambiguous household/context reference IDs")
    known.update(member_ids)
    work = given.get("etablerat_arbete")
    if (isinstance(work, dict) and work.get("status") == "validated"
            and isinstance(work.get("work"), dict) and work["work"].get("tasks")):
        if "established_work" in known:
            raise ValueError("Ambiguous established work reference ID")
        known.add("established_work")
    result = copy.deepcopy(full_payload)
    result["writer_brief_version"] = VERSION
    result["underlagets_roller"] = READING_GUIDANCE
    for priority in result["prioriterade_uppgifter"]:
        if set(priority) - _PRIORITY_FIELDS or not _PRIORITY_FIELDS <= set(priority):
            raise ValueError("Unsupported priority fields")
        refs = _ids(priority["anchor_ids"], "Priority anchors")
        linked_details = _ids(priority["detail_ids"], "Priority detail IDs")
        if set(refs) - known or set(linked_details) - set(detail_by_id):
            raise ValueError("Unknown priority reference")
        if not isinstance(priority["content"], str) or not isinstance(priority["reason"], str):
            raise ValueError("Invalid priority text")
        if _redundant_priority(priority["content"], refs, recoverable):
            priority.pop("content")
        priority.pop("reason")  # Draw/rarity explanation remains in the frozen plan.
    for detail in result["berattelsematerial"]:
        if (set(detail) - _DETAIL_FIELDS or not {"id", "text", "anchor_ids", "origin", "prioriterad", "status"} <= set(detail)
                or not isinstance(detail["text"], str) or not detail["text"].strip()
                or type(detail["prioriterad"]) is not bool
                or detail["status"] != "redigerbart fiktivt utkast"):
            raise ValueError("Unsupported story material fields/status")
        if set(_ids(detail["anchor_ids"], "Detail anchors")) - known:
            raise ValueError("Unknown detail reference")
        if "entrypoint_candidate" in detail and type(detail["entrypoint_candidate"]) is not bool:
            raise ValueError("Invalid entrypoint candidate flag")
        if "significance" in detail and detail["significance"] not in {"central", "supporting", "incidental", "unspecified"}:
            raise ValueError("Unknown narrative significance")
        for field in ("status", "entrypoint_candidate", "significance"):
            detail.pop(field, None)
    opening = result.get("redaktionell_ingang")
    if opening is not None:
        if not isinstance(opening, dict) or set(opening) - {"fält", "detalj_id", "stoff", "instruktion"}:
            raise ValueError("Unsupported entrypoint fields")
        if "detalj_id" in opening:
            selected = detail_by_id.get(opening["detalj_id"])
            if selected is None or opening.get("stoff") != selected["text"]:
                raise ValueError("Entrypoint does not match its existing complete detail")
            opening.pop("stoff")
        elif "stoff" in opening:
            raise ValueError("Entrypoint material lacks a detail reference")
    return result


def expand_statistics(brief):
    """Return the unchanged full statistical frame for export equality checks.

    Versioned even though this first brief deliberately keeps every scope beside
    its value. Do not let an unfamiliar compact encoding bypass factual checks.
    """
    if (not isinstance(brief, dict) or brief.get("writer_brief_version") != VERSION
            or not isinstance(brief.get("statistiska_ramar"), dict)):
        raise ValueError("Unsupported canonical statistical projection")
    return copy.deepcopy(brief["statistiska_ramar"])
