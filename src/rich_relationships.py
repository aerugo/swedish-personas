"""Keep self-description, legal status and register pairing on separate axes.

This opt-in extension validates explicit fictional links, not the semantics of
free prose. It never samples a relationship, rewrites a source, or infers a
breakup. Old life records and non-applicable cases need no new fields.
"""
import copy

VERSION = "rich-relationship-context-0.1"
SELF_DESCRIPTION_ID = "young_adult_relationship_status"
REGISTER_ID = "household_person_position"
SELF_STATES = frozenset(("single", "one_relationship",
                         "multiple_parallel_relationships", "other"))
PAIR_ROLES = frozenset(("Bsamm", "Bgift"))
INTERPRETATIONS = frozenset(("unresolved", "nonromantic", "romantic"))


def _assignment_axis(assignment):
    return {"assigned": assignment is not None,
            "value": copy.deepcopy(assignment.get("value")) if assignment is not None else None,
            "provenance": copy.deepcopy(assignment)}


def _applicable(axes):
    described = axes["self_described_relationship"]
    registered = axes["registered_household_position"]
    value = registered["value"]
    return (described["assigned"] is True and isinstance(described["value"], str)
            and described["value"] in SELF_STATES and registered["assigned"] is True
            and isinstance(value, dict) and isinstance(value.get("position"), str)
            and value["position"] in PAIR_ROLES)


def build_context(base, assignments):
    """Copy the three source axes without modifying or completing any values."""
    if not isinstance(base, dict) or not isinstance(assignments, list):
        raise ValueError("Relationship context needs a base object and assignment list")
    by_id = {}
    for item in assignments:
        if not isinstance(item, dict):
            raise ValueError("Relationship assignments must be objects")
        ident = item.get("id")
        if ident in (SELF_DESCRIPTION_ID, REGISTER_ID):
            if ident in by_id:
                raise ValueError("Duplicate relationship source: " + ident)
            by_id[ident] = item
    dossier = base.get("grounded_dossier", {})
    if not isinstance(dossier, dict):
        dossier = {}
    facts = dossier.get("facts", [])
    # Preserve the raw joint demographic evidence; do not identify source facts
    # by a natural-language phrase or assume that f003 always means civil status.
    demographic_facts = [copy.deepcopy(f) for f in facts if isinstance(f, dict)
                         and isinstance(f.get("provenance"), dict)
                         and f["provenance"].get("attribute") == "demographic_joint"] if isinstance(facts, list) else []
    legal = {"assigned": "marital_status" in base,
             "value": copy.deepcopy(base.get("marital_status")),
             "provenance": {"path": "base.marital_status",
                            "population_reference_year": dossier.get("population_reference_year"),
                            "demographic_joint_facts": demographic_facts}}
    axes = {"legal_marital_status": legal,
            "self_described_relationship": _assignment_axis(by_id.get(SELF_DESCRIPTION_ID)),
            "registered_household_position": _assignment_axis(by_id.get(REGISTER_ID))}
    return {"version": VERSION, "applicable": _applicable(axes), "axes": axes}


def _check_context(context):
    if not isinstance(context, dict) or context.get("version") != VERSION:
        raise ValueError("Unsupported relationship context version")
    axes = context.get("axes")
    names = {"legal_marital_status", "self_described_relationship", "registered_household_position"}
    if not isinstance(axes, dict) or set(axes) != names:
        raise ValueError("Relationship context must retain all three axes")
    for axis in axes.values():
        if (not isinstance(axis, dict) or not isinstance(axis.get("assigned"), bool)
                or "value" not in axis or "provenance" not in axis):
            raise ValueError("Malformed relationship axis")
    if not isinstance(context.get("applicable"), bool) or context["applicable"] != _applicable(axes):
        raise ValueError("Relationship applicability differs from source axes")


def prompt_context(context):
    """Compact observed values and measurement provenance; no probabilities."""
    _check_context(context)
    if not context["applicable"]:
        return None
    axes = {}
    for name, axis in context["axes"].items():
        projected = {"assigned": axis["assigned"], "value": copy.deepcopy(axis["value"])}
        provenance = axis["provenance"]
        if name == "legal_marital_status":
            projected["source_path"] = provenance["path"]
            projected["population_reference_year"] = provenance["population_reference_year"]
        elif isinstance(provenance, dict):
            for key in ("id", "origin", "unit", "source_ids", "reference_period", "reference_year"):
                if key in provenance:
                    projected[key] = copy.deepcopy(provenance[key])
        axes[name] = projected
    return {"version": VERSION, "axes": axes}


def life_prompt(context):
    _check_context(context)
    if not context["applicable"]:
        return ""
    return """Relationsuppgifter har tre skilda betydelser i relationship_context: juridiskt civilstånd, personens egen aktuella relationsbeskrivning och registrerad hushållsställning. Behåll alla tre; registerklassificering bestämmer inte självbeskrivningen eller relationens romantiska karaktär.
Lägg till relationship_interpretation:{"member_id":"r1","interpretation":"unresolved","context":""}. member_id ska hänvisa till en annan, sammanboende person i household.members som ingår i det registerklassificerade paret. Just den personens relation ska vara exakt "medboende"; ange eventuell romantisk relation endast i relationship_interpretation. Övriga anhörigas relationer ändras inte.
interpretation är unresolved, nonromantic eller romantic. unresolved och tom context är ett fullgott val: ingen förklaring, separation eller historia behöver uppfinnas. nonromantic gäller romantisk karaktär och upphäver inte ett juridiskt äktenskap eller registerklassning. Om romantic kombineras med självbeskrivningen single eller other krävs en kort fiktiv context som behåller självbeskrivningen och tydliggör att uppgifterna beskriver olika saker. Varken en viss tolkning eller en ovanlig livshistoria är obligatorisk. Kontexten är fiktiv elaboration, inte ett nytt statistiskt fynd. Kopiera inte in ändrade källaxlar i relationship_interpretation.
household.description och detaljer är berättelseutkast; de får inte använda registerparet som ensam grund för att fastslå en kärleksrelation. Beskriv vardag och gemensamt boende fritt inom den valda tolkningen, utan att behöva nämna register eller enkät i den färdiga biografin.
"""


def validate_interpretation(life, context, require_schema=True):
    """Return explicit linkage errors; deliberately do not parse prose claims."""
    _check_context(context)
    if not isinstance(life, dict):
        return ["Life must be an object for relationship interpretation"]
    present = "relationship_interpretation" in life
    if not context["applicable"]:
        return (["relationship_interpretation is not applicable to these source axes"]
                if present else [])
    if not present:
        return ["relationship_interpretation is required"] if require_schema else []
    interpretation = life["relationship_interpretation"]
    if (not isinstance(interpretation, dict)
            or set(interpretation) != {"member_id", "interpretation", "context"}):
        return ["relationship_interpretation must contain exactly member_id, interpretation, context"]
    errors = []
    kind = interpretation["interpretation"]
    if not isinstance(kind, str) or kind not in INTERPRETATIONS:
        errors.append("relationship_interpretation.interpretation is unsupported")
    explanation = interpretation["context"]
    if not isinstance(explanation, str):
        errors.append("relationship_interpretation.context must be a string")
    elif (kind == "romantic" and context["axes"]["self_described_relationship"]["value"] in ("single", "other")
          and not explanation.strip()):
        errors.append("Romantic interpretation with single/other needs explicit fictional context preserving the self-description")
    member_id = interpretation["member_id"]
    if not isinstance(member_id, str) or not member_id.strip() or member_id == "self":
        errors.append("relationship_interpretation.member_id must identify another household member")
        return errors
    household = life.get("household")
    members = household.get("members") if isinstance(household, dict) else None
    if not isinstance(members, list):
        return errors + ["household.members must be a list for relationship interpretation"]
    matches = [m for m in members if isinstance(m, dict) and m.get("id") == member_id]
    if len(matches) != 1:
        return errors + ["relationship_interpretation.member_id must match exactly one household member"]
    member = matches[0]
    if member.get("co_resident") is not True:
        errors.append("Register-paired member must be co_resident=true")
    if member.get("relation") != "medboende":
        errors.append("Register-paired member relation must be 'medboende'; romantic character belongs in relationship_interpretation")
    return errors


def writer_context(life, context):
    """Expose the interpretation beside observed axes, without upgrading drafts.

The caller must move household.description out of its fixed-life projection.
No life field is changed here. Other family/history facts retain their status.
"""
    _check_context(context)
    if not context["applicable"]:
        return None
    errors = validate_interpretation(life, context)
    if errors:
        raise ValueError("; ".join(errors))
    household = life["household"]
    result = {**prompt_context(context),
              "interpretation": copy.deepcopy(life["relationship_interpretation"]),
              "interpretation_origin": "fictional_elaboration",
              "instruction_sv": (
                  "Behåll skillnaden mellan juridiskt civilstånd, självbeskrivning och registerparet. "
                  "Den länkade personens medboenderoll innebär inte automatiskt en kärleksrelation. "
                  "Följ den uttryckliga tolkningen utan att skriva om självbeskrivningen. "
                  "unresolved fastslår varken romantik eller frånvaro av romantik; nonromantic upphäver inte äktenskap. "
                  "Hushållsbeskrivningen nedan är ett redigerbart utkast och överordnar inte dessa uppgifter. "
                  "Ingen registerförklaring eller relationshistoria måste berättas.")}
    if "description" in household:
        result["editable_household_description"] = {
            "text": copy.deepcopy(household["description"]), "status": "redigerbart fiktivt utkast"}
    return result
