"""Explicit family counts and linked-event arithmetic, without prose inference.

This is a consistency check on fictional elaborations, not a fertility model.
It neither invents relatives nor changes sampled components. Legacy life records
can be read unchanged; new generation must explicitly require the extension.
"""
import math

VERSION = "rich-family-0.1"
TIMELINE_SHAPE_POLICY = "timeline-prose-event-0.1"
TIMELINE_PROMPT_VERSION = "explicit-family-timeline-0.1"
EVENT_TYPES = frozenset(("birth", "adoption", "became_social_parent",
                         "joined_household", "left_household"))
OWN_COUNTS = {"zero": (0, 0), "one": (1, 1), "two": (2, 2),
              "three": (3, 3), "four_or_more": (4, None)}
RESIDENT_COUNTS = {"UB": (0, 0), "M1B": (1, 1), "M2B": (2, 2),
                   "M3+B": (3, None)}

FAMILY_PROMPT = """Familjeräkning och tid (internt underlag, inte en mall för biotexten):
Lägg till family_accounting: {"version":"rich-family-0.1","own_children_complete":true,"resident_children_complete":true}.
Använd household.members som enda personregister för relevanta anhöriga, även barn som inte bor där. Varje post har name, relation, age, co_resident samt id (stabilt och unikt), registered_own_child och household_child_position. De två sista är true/false, eller null när klassningen är okänd. id="self" avser huvudpersonen; ta med self när personen har barnställning i hushållet. Self är aldrig sitt eget barn.
registered_own_child räknar komponentens egna registrerade barn hittills, även utflyttade eller avlidna. Likställ inte styvbarn/socialt föräldraskap med detta registermått; adoptionsomfattningen i källan är ofullständigt klarlagd. household_child_position räknar boende personer i barnställning, även vuxna och huvudpersonen själv, inte alla egna barn.
Vid exakt samplat antal (egna zero/one/two/three; boende UB/M1B/M2B) ska respektive complete vara true och alla dessa personer finnas i registret med känd klassning. Vid four_or_more eller M3+B får listan vara ofullständig med complete=false; gör inte plusgruppen till ett exakt antal. Registrera ändå alla barn/anhöriga som används i berättelsen. Utan samplat antal är okänt inte noll.
Välj förenliga nuvarande heltalsåldrar för levande fiktiva barn. age=null får användas för avlidna eller anhöriga vars ålder inte är fastställd; använd inte null för att slippa samordna ett barns ålder. Ålder vid dödsfallet är inte nuvarande ålder.
När timeline anger en anhörigs födelse, adoption, sociala föräldraskap eller in-/utflyttning, lägg till family_event:{"type":"birth","person_id":"r1"} på händelsen. Tillåtna type: birth, adoption, became_social_parent, joined_household, left_household. person_id måste finnas i members. birth avser den personens födelse, inte när föräldraskap började. Händelsens age är huvudpersonens ålder då. Samordna födelseålder med nuvarande åldersskillnad (högst ett års avrundningsskillnad); adoption och inflyttning kan ske senare. Inga generella gränser för föräldraålder eller åldersskillnader införs. Biotexten får välja vilka relationer som berättas men ska behålla deras åldrar och sammanhang.
"""

# Keep FAMILY_PROMPT unchanged so historical requests remain reconstructable.
TIMELINE_EXAMPLE_JSON = ('{"timeline":[{"age":30,"event":"Barnet föds.",'
                         '"family_event":{"type":"birth","person_id":"r1"}},'
                         '{"age":32,"event":"Flyttar till en annan bostad."}]}')
TIMELINE_PROMPT = """Timeline-format: timeline är en lista av objekt. Varje event är en icke-tom sträng med händelsen i vanlig prosa. family_event är ett separat fält på samma nivå som age och event, aldrig ett objekt inuti event. En händelse utan familjekoppling kan sakna family_event eller ha family_event:null; en tom timeline är tillåten.
Formatillustration för en 40-årig huvudperson och ett tioårigt barn med id r1 i household.members:
""" + TIMELINE_EXAMPLE_JSON + """
Exemplet visar endast strukturen. Lägg inte till dessa personer eller händelser om de inte hör till det aktuella livet; behåll de familjehändelser som faktiskt berättas och länka dem till rätt person.
"""


def family_prompt(*, explicit_timeline=False):
    """Return the archived prompt unless the new example is explicitly requested."""
    return FAMILY_PROMPT + ("\n" + TIMELINE_PROMPT if explicit_timeline else "")


def _number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _current_age(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _timeline_shape_errors(life):
    timeline = life.get("timeline")
    if not isinstance(timeline, list):
        return ["timeline must be a list"]
    errors = []
    for index, item in enumerate(timeline):
        path = "timeline[" + str(index) + "]"
        if not isinstance(item, dict):
            errors.append(path + " must be an object")
            continue
        event = item.get("event")
        if not isinstance(event, str) or not event.strip():
            message = path + ".event must be a nonempty prose string"
            if isinstance(event, dict):
                message += ("; structured family links belong in " + path
                            + ".family_event, alongside event")
            errors.append(message)
    return errors


def _evaluate(life, base, assignments, require_schema, require_timeline_shape=False):
    diagnostics = {"version": VERSION, "status": "not_checked", "errors": [],
                   "linked_events": 0, "checkable_linked_events": 0,
                   "uncheckable_linked_events": 0, "uncheckable_events": [],
                   "counts": {}}
    errors = diagnostics["errors"]
    if require_timeline_shape:
        diagnostics["timeline_shape_policy"] = TIMELINE_SHAPE_POLICY
        errors.extend(_timeline_shape_errors(life))
    accounting = life.get("family_accounting")
    if "family_accounting" not in life:
        if require_schema:
            errors.append("family_accounting is required for this life schema")
            diagnostics["status"] = "invalid"
        else:
            diagnostics["status"] = "invalid" if errors else "legacy_not_checked"
        return diagnostics
    if not isinstance(accounting, dict) or accounting.get("version") != VERSION:
        errors.append("family_accounting.version must be " + VERSION)
        diagnostics["status"] = "invalid"
        return diagnostics
    for key in ("own_children_complete", "resident_children_complete"):
        if not isinstance(accounting.get(key), bool):
            errors.append("family_accounting." + key + " must be boolean")

    household = life.get("household", {})
    members = household.get("members") if isinstance(household, dict) else None
    if not isinstance(members, list):
        errors.append("household.members must be a list for family accounting")
        members = []
    people = {}
    for index, member in enumerate(members):
        path = "household.members[" + str(index) + "]"
        if not isinstance(member, dict):
            errors.append(path + " must be an object")
            continue
        ident = member.get("id")
        if not isinstance(ident, str) or not ident.strip():
            errors.append(path + ".id must be a nonempty string")
        elif ident in people:
            errors.append(path + ".id duplicates " + ident)
        else:
            people[ident] = member
        if "age" not in member or (member["age"] is not None and not _current_age(member["age"])):
            errors.append(path + ".age must be a nonnegative integer or null")
        if not isinstance(member.get("co_resident"), bool):
            errors.append(path + ".co_resident must be boolean")
        for key in ("registered_own_child", "household_child_position"):
            if key not in member or (member[key] is not None and not isinstance(member[key], bool)):
                errors.append(path + "." + key + " must be boolean or null")
        if member.get("household_child_position") is True and member.get("co_resident") is not True:
            errors.append(path + ": a current household child position must be co_resident")
        if ident == "self":
            if member.get("registered_own_child") is not False:
                errors.append(path + ": self must have registered_own_child=false")
            if member.get("co_resident") is not True:
                errors.append(path + ": self must be co_resident")
            if member.get("age") != base.get("age"):
                errors.append(path + ": self age must equal base.age")

    by_id = {a.get("id"): a for a in assignments if isinstance(a, dict)
             and isinstance(a.get("id"), str)}
    position = by_id.get("household_person_position", {}).get("value", {})
    role = position.get("position") if isinstance(position, dict) else None
    if role == "BBarn":
        if people.get("self", {}).get("household_child_position") is not True:
            errors.append("Focal child position requires self in members with household_child_position=true")
    elif role is not None and people.get("self", {}).get("household_child_position") is True:
        errors.append("Self household_child_position conflicts with sampled household person position")

    for key, ident, states, flag, complete_key, unit in (
        ("own_children", "registered_own_child_count_group", OWN_COUNTS,
         "registered_own_child", "own_children_complete", "person"),
        ("resident_children", "household_resident_child_count_group", RESIDENT_COUNTS,
         "household_child_position", "resident_children_complete", "person_in_household"),
    ):
        complete = accounting.get(complete_key) is True
        relevant = [p for p in people.values()
                    if key == "own_children" or p.get("co_resident") is True]
        count = sum(p.get(flag) is True for p in relevant)
        unknown = sum(p.get(flag) is None for p in relevant)
        info = {"enumerated": count, "unknown_classification": unknown,
                "complete": complete, "sampled_state": None,
                "minimum": None, "maximum": None}
        diagnostics["counts"][key] = info
        if complete and unknown:
            missing = [str(p.get("id", "?")) for p in relevant if p.get(flag) is None]
            errors.append(complete_key + "=true requires known " + flag + " for relevant members"
                          + "; null/missing at member ids: " + ", ".join(missing)
                          + ". Set true or false from each member's stated relation to the focal person;"
                          + " false means known not to belong to this child category."
                          + " Keep null only for genuinely unknown classification, with completeness=false"
                          + " where the sampled count permits it. Do not change sampled counts.")
        assignment = by_id.get(ident)
        if assignment is None:
            continue
        state = assignment.get("value")
        info["sampled_state"] = state
        if key == "resident_children" and state == "SAKNAS":
            continue  # Missing in the source is not zero.
        if not isinstance(state, str) or state not in states:
            errors.append(ident + " has an unsupported count state")
            continue
        if assignment.get("unit", unit) != unit:
            errors.append(ident + " has an unsupported count unit")
            continue
        minimum, maximum = states[state]
        info.update(minimum=minimum, maximum=maximum)
        if maximum is not None:
            if not complete:
                errors.append(complete_key + " must be true for exact sampled count " + state)
            if count > maximum or (complete and count != maximum):
                errors.append(key + ": enumerated " + str(count) + " differs from exact sampled count " + str(maximum))
        elif complete and count < minimum:
            errors.append(key + ": complete enumeration is below sampled minimum " + str(minimum))

    focal_age = base.get("age")
    focal_age_known = _current_age(focal_age)
    if not focal_age_known:
        errors.append("base.age must be a nonnegative integer for family accounting")
    timeline = life.get("timeline", [])
    if not isinstance(timeline, list):
        if not require_timeline_shape:
            errors.append("timeline must be a list for family accounting")
        timeline = []
    births = {}
    for index, event in enumerate(timeline):
        # An optional null link records no structured relationship, just like
        # omission. Do not turn it into a failed or checked chronology event.
        if not isinstance(event, dict) or event.get("family_event") is None:
            continue
        link = event["family_event"]
        diagnostics["linked_events"] += 1
        path = "timeline[" + str(index) + "].family_event"
        reason = None
        if not isinstance(link, dict):
            errors.append(path + " must be an object")
            reason = "invalid_family_event"
            link = {}
        kind, ident = link.get("type"), link.get("person_id")
        valid_type = isinstance(kind, str) and kind in EVENT_TYPES
        if not valid_type:
            errors.append(path + ".type is unsupported")
            reason = reason or "invalid_event_type"
        relative = people.get(ident) if isinstance(ident, str) else None
        if relative is None:
            errors.append(path + ".person_id must reference an existing member")
            reason = reason or "missing_member"
        event_age = event.get("age")
        if (not _number(event_age) or event_age < 0 or
                (focal_age_known and event_age > focal_age)):
            errors.append("timeline[" + str(index) + "].age must lie within the focal lifespan")
            reason = reason or "invalid_event_age"
        if not focal_age_known:
            reason = reason or "unknown_focal_age"
        elif base.get("age_is_lower_bound") is True:
            reason = reason or "focal_age_is_lower_bound"
        if relative is not None and not _current_age(relative.get("age")):
            reason = reason or "relative_age_not_established"
        if reason:
            diagnostics["uncheckable_linked_events"] += 1
            diagnostics["uncheckable_events"].append({"timeline_index": index,
                "person_id": ident, "reason": reason})
            continue
        diagnostics["checkable_linked_events"] += 1
        implied_birth = focal_age - relative["age"]
        if kind == "birth":
            if ident == "self" and event_age != 0:
                errors.append(path + ": self birth must occur at age zero")
            elif abs(event_age - implied_birth) > 1:
                errors.append(path + ": birth age conflicts with current ages (allowing one year for birthdays)")
            if ident in births and births[ident] != event_age:
                errors.append(path + ": conflicting birth-event ages for the same person")
            births[ident] = event_age
        elif event_age < implied_birth - 1:
            errors.append(path + ": event occurs before the linked person was born")
    diagnostics["status"] = "invalid" if errors else "checked"
    return diagnostics


def validate_family(life, base, assignments, *, require_schema=False,
                    require_timeline_shape=False):
    """Return errors; do not parse prose, repair data, or resample components."""
    return _evaluate(life, base, assignments, require_schema,
                     require_timeline_shape)["errors"]


def family_diagnostics(life, base, assignments, *, require_schema=False,
                       require_timeline_shape=False):
    """Report coverage separately from success: checkable does not mean passed.

    Unknown ages and censored focal ages leave linked arithmetic uncheckable.
    Unlinked events and claims in free prose are outside this validator's scope.
    The opt-in shape policy checks container/string types, not prose meaning.
    """
    return _evaluate(life, base, assignments, require_schema,
                     require_timeline_shape)
