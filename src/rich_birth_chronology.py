"""Opt-in arithmetic for bare birth events in provisional fictional material.

Current ages take precedence over a redundant numeric timeline age. This does
not estimate fertility, invent dates or revise any sampled family assignment.
Richer/ambiguous statements remain for the existing validator and review.
"""
from collections import Counter
import copy
import math

from rich_origin_repair import repair_origin_labels

VERSION = "bare-birth-age-derivation-0.1"
ORDINAL_POLICY = "ordinal-bare-birth-age-derivation-0.1"
VALIDATION_POLICY = "context-references-timeline-origin-birth-0.5"


def _age(value):
    return type(value) is int and value >= 0


def derive_birth_ages(life, base):
    result, changes = copy.deepcopy(life), []
    if (not isinstance(result, dict) or not isinstance(base, dict) or
            not _age(base.get("age")) or base.get("age_is_lower_bound") is not False):
        return result, changes
    household = result.get("household")
    members = household.get("members") if isinstance(household, dict) else None
    timeline = result.get("timeline")
    if not isinstance(members, list) or not isinstance(timeline, list):
        return result, changes
    ids = [m.get("id") for m in members if isinstance(m, dict)]
    if any(not isinstance(i, str) for i in ids) or len(ids) != len(set(ids)):
        return result, changes
    people = {m["id"]: m for m in members if isinstance(m, dict)}
    links = [e["family_event"] for e in timeline if isinstance(e, dict)
             and isinstance(e.get("family_event"), dict)]
    births = Counter(link["person_id"] for link in links if link.get("type") == "birth"
                     and isinstance(link.get("person_id"), str))
    for index, event in enumerate(timeline):
        if not isinstance(event, dict) or set(event) != {"age", "event", "family_event"}:
            continue
        link = event["family_event"]
        if (not isinstance(link, dict) or set(link) != {"type", "person_id"} or
                link.get("type") != "birth" or not isinstance(link.get("person_id"), str)):
            continue
        ident = link["person_id"]
        member = people.get(ident)
        if (ident == "self" or births[ident] != 1 or member is None or
                not _age(member.get("age")) or member.get("age_is_lower_bound", False) is not False):
            continue
        name, statement, old = member.get("name"), event["event"], event["age"]
        if (not isinstance(name, str) or not name.strip() or not isinstance(statement, str) or
                isinstance(old, bool) or not isinstance(old, (int, float)) or
                not math.isfinite(old) or not 0 <= old <= base["age"]):
            continue
        normalize = lambda text: " ".join(text.casefold().strip().rstrip('.').split())
        bare = {normalize(prefix + name + " " + verb)
                for prefix in ("", "Sonen ", "Dottern ", "Barnet ")
                for verb in ("föds", "föddes")}
        recognition_policy = VERSION
        # A bare ordinal label is also unambiguous when its explicit person link
        # agrees with the complete, age-ordered register of own children. Reject
        # ties, unknown ages, incomplete registers and mismatched ordinal links.
        children = [m for m in members if isinstance(m, dict) and m.get("registered_own_child") is True]
        accounting = result.get("family_accounting")
        complete = isinstance(accounting, dict) and accounting.get("own_children_complete") is True
        if (complete and children and all(_age(m.get("age")) for m in children)
                and len({m["age"] for m in children}) == len(children)):
            ordered = sorted(children, key=lambda m: m["age"], reverse=True)
            ordinals = ("Första", "Andra", "Tredje", "Fjärde")
            for position, child in enumerate(ordered[:len(ordinals)]):
                ordinal_statements = {normalize(ordinals[position] + " barnet " + verb)
                                      for verb in ("föds", "föddes")}
                if child["id"] == ident and normalize(statement) in ordinal_statements:
                    bare |= ordinal_statements
                    recognition_policy = ORDINAL_POLICY
        derived = base["age"] - member["age"]
        if normalize(statement) not in bare or not 0 <= derived <= base["age"] or abs(old-derived) <= 1:
            continue
        event["age"] = derived
        changes.append({"policy": recognition_policy, "path": "timeline[%d].age" % index,
                        "person_id": ident, "before": old, "after": derived,
                        "basis": {"focal_current_age": base["age"], "relative_current_age": member["age"]},
                        "origin": "derived_from_provisional_fictional_ages",
                        "precision": "Age difference; exact birthdays are unknown. No new population evidence."})
    return result, changes


def normalize_life(life, base, assignments):
    result, origins = repair_origin_labels(life, assignments, base=base)
    result, births = derive_birth_ages(result, base)
    return result, origins + births
