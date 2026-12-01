"""Optional procedural material for activities already assigned to a persona.

This selects editorial exposure, not population traits or prevalence. A source
describes a possible procedure; doing that narrower activity remains fiction.
"""
import copy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "rich-everyday-practices-0.1"
INTERACTIONS_VERSION = "rich-everyday-practices-interactions-0.1"
LIBRARY_SCHEMA = "everyday-practice-library-pilot-0.1"
FROZEN_PATH = "inputs/practice_library.json"
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "research/rich_personas/everyday/practice_library_pilot.json"
SELECTION_POLICY = {"max_cards": 2, "no_card_probability": .25,
                    "exposed_card_count": "one_or_two_with_equal_editorial_weight",
                    "at_most_one_per_anchor": True,
                    "interpretation": "Editorial exposure only; not a population probability or activity assignment."}
FREQUENCIES = {"at_least_weekly", "monthly_less_than_weekly",
               "quarterly_less_than_monthly", "yearly_less_than_quarterly"}
ORIGINS = {"empirical_assignment", "derived", "model_prior_assignment", "model_plausibility_edit"}
SCOUT_PERIOD = "membership/affiliation; observation year unknown; published 2024"
CARD_ANCHORS = {
    "practice_wood_spoon_rough_shape": ["som_crafts"],
    "practice_textile_patch_running_stitch": ["som_crafts"],
    "practice_collective_litter_pick": ["volunteering_housing", "volunteering_leisure", "som_environment_membership"],
    "practice_second_hand_goods": ["volunteering_social"],
    "practice_book_discussion": ["som_book_reading", "som_study_circle"],
    "practice_observe_bird": ["som_outdoors", "som_nature_reserve"],
    "practice_scout_apple_cooking": ["scouts_membership_youth_prior"],
    "practice_picture_book_exchange": ["som_reading_to_child"],
}


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key in practice library: " + key)
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError("Non-JSON number in practice library: " + value)


def _parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_invalid_constant)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _validate_document(document):
    if (not isinstance(document, dict) or document.get("schema_version") != LIBRARY_SCHEMA or
            document.get("person_assignment") is not False or
            document.get("population_prevalence", "missing") is not None or
            document.get("selection_weights", "missing") is not None):
        raise ValueError("Unsupported practice library or population-assignment semantics")
    boundaries, cards = document.get("global_boundaries_sv"), document.get("cards")
    if not isinstance(boundaries, list) or not boundaries or not all(_text(x) for x in boundaries):
        raise ValueError("Missing practice-library boundaries")
    if not isinstance(cards, list) or len(cards) != len(CARD_ANCHORS):
        raise ValueError("Practice-library cards need a reviewed matcher")
    seen = set()
    for card in cards:
        if not isinstance(card, dict):
            raise ValueError("Practice card must be an object")
        ident = card.get("id")
        if ident not in CARD_ANCHORS or ident in seen:
            raise ValueError("Unreviewed or duplicate practice card")
        seen.add(ident)
        source, matching = card.get("source"), card.get("matching")
        if not isinstance(source, dict) or not isinstance(matching, dict):
            raise ValueError("Practice source and matching definitions are required")
        if matching.get("component_ids") != CARD_ANCHORS[ident]:
            raise ValueError("Practice anchor mapping differs from reviewed matcher")
        for value in (card.get("title_sv"), card.get("practice_paraphrase_sv"), card.get("not_established_sv"),
                      source.get("url"), source.get("title"), source.get("publisher"), source.get("locator"),
                      source.get("usable_scope_sv"), matching.get("required_context_sv")):
            if not _text(value):
                raise ValueError("Practice card lacks required source/procedure text")
        url = urlsplit(source["url"])
        if url.scheme != "https" or not url.netloc:
            raise ValueError("Practice source must be an HTTPS URL")
        constraints = matching.get("additional_constraints_sv")
        if not isinstance(constraints, list) or not all(_text(x) for x in constraints):
            raise ValueError("Practice constraints must be text entries")


@dataclass(frozen=True)
class PracticeLibrary:
    raw_bytes: bytes
    document: dict
    sha256: str


def _check_library(library):
    if not isinstance(library, PracticeLibrary):
        raise ValueError("Expected a loaded PracticeLibrary")
    if (hashlib.sha256(library.raw_bytes).hexdigest() != library.sha256 or
            _parse(library.raw_bytes) != library.document):
        raise ValueError("Practice library was modified after loading")
    _validate_document(library.document)


def load_library(path=None):
    raw = Path(path if path is not None else DEFAULT_PATH).read_bytes()
    document = _parse(raw)
    _validate_document(document)
    return PracticeLibrary(raw, document, hashlib.sha256(raw).hexdigest())


def _interaction(value):
    if (not isinstance(value, dict) or
            value.get("origin") != "fictional_possibility_not_source_observation" or
            not _text(value.get("text_sv"))):
        raise ValueError("Practice interaction must be explicitly fictional and contain text_sv")
    return value


def library_contract(library, interactions=False):
    if type(interactions) is not bool:
        raise ValueError("interactions must be a boolean")
    _check_library(library)
    if interactions:
        for card in library.document["cards"]:
            _interaction(card.get("optional_interaction"))
    return {"version": INTERACTIONS_VERSION if interactions else VERSION, "library_schema_version": LIBRARY_SCHEMA,
            "library_sha256": library.sha256, "library_path": FROZEN_PATH,
            "card_count": len(library.document["cards"]),
            "selection_policy": copy.deepcopy(SELECTION_POLICY)}


def freeze_library(output, library, interactions=False):
    contract = library_contract(library, interactions=interactions)
    target = Path(output) / FROZEN_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open("xb") as handle:
            handle.write(library.raw_bytes)
    except FileExistsError:
        if target.read_bytes() != library.raw_bytes:
            raise ValueError("Frozen practice library differs; refusing overwrite")
    return contract


def load_frozen_library(run, contract):
    if not isinstance(contract, dict) or contract.get("library_path") != FROZEN_PATH:
        raise ValueError("Unsupported frozen practice-library path")
    if contract.get("version") not in (VERSION, INTERACTIONS_VERSION):
        raise ValueError("Unsupported frozen practice-library version")
    library = load_library(Path(run) / FROZEN_PATH)
    if library_contract(library, interactions=contract["version"] == INTERACTIONS_VERSION) != contract:
        raise ValueError("Frozen practice library hash/contract mismatch")
    return library


def _positive(assignment):
    if (not assignment or assignment.get("enabled") is False or assignment.get("unit") != "person" or
            assignment.get("origin") not in ORIGINS):
        return False
    ident, value = assignment["id"], assignment.get("value")
    if ident == "scouts_membership_youth_prior":
        return value == "yes" and assignment.get("reference_period") == SCOUT_PERIOD
    if ident.startswith("volunteering_"):
        return value == "yes" and assignment.get("reference_period") == "past 12 months"
    return isinstance(value, str) and value in FREQUENCIES and assignment.get("reference_period") == "past 12 months"


def _existing_small_child(base):
    # Pre-life population base currently has no such members. An explicit
    # already-established household may supply one; never infer children from
    # reading-to-a-child or from a child-count category.
    household = base.get("household")
    members = household.get("members", []) if isinstance(household, dict) else []
    if not isinstance(members, list):
        return None
    children = [m for m in members if isinstance(m, dict) and _text(m.get("id")) and m["id"] != "self" and
                type(m.get("age")) is int and 0 <= m["age"] <= 3 and
                (m.get("registered_own_child") is True or m.get("household_child_position") is True)]
    if not children:
        return None
    child = min(children, key=lambda m: m["id"])
    return {"id": child["id"], "age": child["age"], "origin": "already_established_household_member"}


def _eligible(card, base, assignments):
    ident, age = card["id"], base.get("age")
    if type(age) is not int or age < 0:
        return [], None, "persona_age_unknown"
    if ident == "practice_scout_apple_cooking":
        if not 8 <= age <= 12 or base.get("age_is_lower_bound") is True:
            return [], None, "outside_reviewed_scout_activity_ages_8_12"
    elif age < 16:
        return [], None, "outside_reviewed_activity_population_age_16_plus"
    matches = [assignments[i] for i in CARD_ANCHORS[ident] if _positive(assignments.get(i))]
    if ident == "practice_collective_litter_pick":
        # Environmental membership alone is not an observed activity.
        matches = [a for a in matches if a["id"].startswith("volunteering_")]
    if ident == "practice_book_discussion" and not _positive(assignments.get("som_book_reading")):
        return [], None, "book_reading_not_positive_study_circle_topic_unestablished"
    if ident in {"practice_collective_litter_pick", "practice_second_hand_goods"}:
        overall = assignments.get("volunteering")
        if overall is not None and overall.get("value") == "no":
            return [], None, "overall_volunteering_absence_conflicts_with_activity"
    if not matches:
        return [], None, "no_positive_reviewed_activity_anchor"
    context = None
    if ident == "practice_picture_book_exchange":
        context = _existing_small_child(base)
        if context is None:
            return [], None, "existing_child_age_0_3_not_established"
    return sorted(matches, key=lambda a: a["id"]), context, None


def _draw(person_id, seed, purpose):
    sha = _digest([VERSION, person_id, seed, purpose])
    return sha, int(sha[:13], 16) / float(16 ** 13)


def _card_projection(card, matches, context, interactions=False):
    observed = []
    for a in matches:
        record = {k: copy.deepcopy(a[k]) for k in
                  ("id", "value", "value_sv", "origin", "unit", "reference_period", "reference_year") if k in a}
        record["assignment_sha256"] = _digest(a)
        observed.append(record)
    result = {"id": card["id"], "title_sv": card["title_sv"],
              "card_sha256": _digest(card), "matched_observations": observed,
              "procedure_sv": card["practice_paraphrase_sv"],
              "source": {k: card["source"][k] for k in ("title", "url", "publisher")},
              "origin": "fictional_possibility_not_person_assignment",
              "fictional_choice_sv": "Den smalare praktiken är en valfri fiktiv möjlighet, inte en ny tilldelad egenskap. "
                  "Använd bara om den passar personens redan etablerade liv och behåll ankarets frekvens och period.",
              "constraints_sv": [card["matching"]["required_context_sv"],
                                 *card["matching"]["additional_constraints_sv"], card["not_established_sv"]]}
    if context is not None:
        result["existing_context"] = copy.deepcopy(context)
    if interactions:
        result["optional_interaction"] = copy.deepcopy(_interaction(card.get("optional_interaction")))
    return result


def choose_practices(base, selected, person_id, seed, library, interactions=False):
    """Log optional material exposure; selected is the full component list."""
    contract = library_contract(library, interactions=interactions)
    if not isinstance(base, dict) or not isinstance(selected, list):
        raise ValueError("base must be an object and selected a component list")
    if not _text(person_id) or type(seed) is not int:
        raise ValueError("person_id must be nonempty and seed an integer")
    assignments = {}
    for a in selected:
        if not isinstance(a, dict) or not _text(a.get("id")) or a["id"] in assignments:
            raise ValueError("Selected components need unique nonempty IDs")
        assignments[a["id"]] = a
    eligible, excluded, priorities = [], [], {}
    for card in sorted(library.document["cards"], key=lambda c: c["id"]):
        matches, context, reason = _eligible(card, base, assignments)
        if reason:
            excluded.append({"id": card["id"], "reason": reason})
            continue
        eligible.append(_card_projection(card, matches, context, interactions=interactions))
        priorities[card["id"]] = _draw(person_id, seed, "card:" + card["id"])[0]
    exposure_hash, exposure = _draw(person_id, seed, "exposure")
    count_hash, count_draw = _draw(person_id, seed, "count")
    requested = 1 if count_draw < .5 else 2
    chosen, used = [], set()
    if eligible and exposure >= SELECTION_POLICY["no_card_probability"]:
        for card in sorted(eligible, key=lambda c: (priorities[c["id"]], c["id"])):
            anchors = {a["id"] for a in card["matched_observations"]}
            if used & anchors:
                excluded.append({"id": card["id"], "reason": "shared_anchor_cap"})
            elif len(chosen) >= requested:
                excluded.append({"id": card["id"], "reason": "seeded_card_count_cap"})
            else:
                chosen.append(card)
                used.update(anchors)
    status = "selected" if chosen else "seeded_no_card" if eligible else "no_eligible_card"
    return {"version": contract["version"], "person_id": person_id, "seed": seed,
            "library_contract": contract, "base_sha256": _digest(base),
            "selected_components_sha256": _digest(sorted(selected, key=lambda a: a["id"])),
            "status": status, "eligible_card_ids": [c["id"] for c in eligible],
            "candidate_priorities_sha256": priorities,
            "exposure": {"draw": exposure, "sha256": exposure_hash,
                         "no_card_probability": SELECTION_POLICY["no_card_probability"]},
            "requested_card_count": requested, "card_count_draw_sha256": count_hash,
            "selected": chosen, "excluded": sorted(excluded, key=lambda c: c["id"])}


def prompt_practices(plan):
    """Project optional procedures, plus explicitly opted-in fictional interactions."""
    if not isinstance(plan, dict) or plan.get("version") not in (VERSION, INTERACTIONS_VERSION):
        raise ValueError("Unsupported practice plan")
    interactions = plan["version"] == INTERACTIONS_VERSION
    cards = plan.get("selected")
    if not isinstance(cards, list) or len(cards) > 2 or plan.get("status") not in {
            "selected", "seeded_no_card", "no_eligible_card"}:
        raise ValueError("Invalid practice selection")
    if (plan["status"] == "selected") != bool(cards):
        raise ValueError("Practice status/selection mismatch")
    result = {"version": plan["version"],
              "instruction_sv": "Valfritt praktiskt råmaterial för redan tilldelade aktiviteter. Källorna beskriver "
                  "hur något kan göras, inte vad personen gör. Välj bort allt som inte passar; även samtliga kort får "
                  "lämnas oanvända. Ett valt konkret moment är fictional_elaboration, aldrig en ny statistisk tilldelning. "
                  "I livsanteckningarnas anchor_ids används endast de matchade komponenternas id, aldrig kortens practice_-id. "
                  "Ändra inte aktivitetens frekvens eller tidsperiod, skapa inte nya barn eller föreningsmedlemskap och "
                  "överför inte källans ort eller organisation till personen. Ingen scen, konflikt, lärdom, återhämtning "
                  "eller beröm krävs. Skriv med egna ord utifrån personens liv.", "cards": []}
    if interactions and cards:
        result["instruction_sv"] += (
            " optional_interaction är ett fiktivt förslag, inte en källobservation. Använd, anpassa eller ignorera det "
            "med personer som redan finns eller passar i livsanteckningarna. Ingen ny relation, scen eller uppskattande "
            "reaktion behöver skapas; den konkreta detaljen är fortsatt fictional_elaboration.")
    for card in cards:
        if card.get("id") not in plan.get("eligible_card_ids", []) or card.get("origin") != "fictional_possibility_not_person_assignment":
            raise ValueError("Practice card is not an eligible fictional possibility")
        # The legacy mode never forwards interactions, even when injected into
        # a plan. The opt-in mode retains the separately labelled fiction.
        projected = {k: copy.deepcopy(card[k]) for k in
            ("id", "title_sv", "matched_observations", "procedure_sv", "source", "origin",
             "fictional_choice_sv", "constraints_sv", "existing_context") if k in card}
        if interactions:
            projected["optional_interaction"] = copy.deepcopy(_interaction(card.get("optional_interaction")))
        result["cards"].append(projected)
    return result
