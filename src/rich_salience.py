"""Auditable narrative emphasis, independent of demographic sampling.

Only reviewed component semantics receive a rarity bonus. Unknown probability,
negative survey responses, exact joint cells and object inventories never acquire
one by accident. The complete assignments remain the writer's constraints; this
module selects emphasis, not people, facts, diagnoses or emotional arcs.
"""
import copy
import hashlib
import json
import math

VERSION = "rich-narrative-salience-0.4"
SUPPORTED_PLAN_VERSIONS = frozenset(("rich-narrative-salience-0.2", "rich-narrative-salience-0.3", VERSION))
IDENTITY_RESPONSE_PLAN_VERSIONS = frozenset(("rich-narrative-salience-0.4",))
# A policy revision must not reroll unrelated positive priorities. Keep the
# established deterministic streams; receipts separately identify the new policy.
DRAW_VERSION = "rich-narrative-salience-0.1"
POLICY = {
    "version": VERSION,
    "draw_stream_version": DRAW_VERSION,
    "common_probability": 0.40,
    "rarity_increment": 0.55,
    "rarity_scale": 0.16,
    "negative_probability": 0.0,
    "person_jitter": 0.025,
    "candidate_jitter": 0.015,
    "maximum_probability": 0.96,
    "passage_probabilities": {"central": 0.90, "supporting": 0.62,
                              "incidental": 0.20, "unspecified": 0.52},
    "overload_warning_count": 30,
    "meaning": "Editorial inclusion probabilities, not population statistics or achieved prose retention.",
    "rarity_rule": "q = .40 + .55 * exp(-(p/.16)^2), then salience floor and bounded hash jitter",
    "unknown_rule": "No rarity bonus; ordinary salience remains possible.",
    "absence_rule": "Explicit absence and missing states remain constraints, never narration priorities.",
    "identity_response_rule": "Reviewed SRHR uncertainty and declining categorisation are substantive self-descriptions, "
        "not missing data. Their existing source frequencies inform ordinary stochastic emphasis; no required passage or inferred identity.",
    "passage_absence_rule": "Derived or unknown-provenance passages linked only to constraint-only anchors remain excluded. "
        "Explicit fictional_elaboration remains ordinary editable material; negative anchors confer no rarity bonus or narrative priority.",
}

FREQUENCY_IDS = frozenset("som_" + s for s in (
    "library museum art_exhibition restaurant_bar_pub sports_event ancient_monument historic_site "
    "nature_reserve archive theatre dance_performance pop_rock_concert cinema classical_opera "
    "book_reading audiobook reading_to_child film documentary tv_series music_listening "
    "streamed_concert crafts drawing_painting diary_poetry photography_filming dancing instrument "
    "choir theatre_larp study_circle digital_games board_games friends_socialising political_discussion "
    "outdoors exercise swedish_film").split())
FREQUENCIES = ("at_least_weekly", "monthly_less_than_weekly", "quarterly_less_than_monthly",
               "yearly_less_than_quarterly", "none_in_year")
MEMBERSHIP_IDS = frozenset("som_" + s for s in (
    "sports_outdoors_membership environment_membership culture_membership union_membership "
    "political_party_member political_interest").split())
HOLIDAY_IDS = frozenset("som_holiday_" + s for s in (
    "midsummer eurovision valentines school_ending national_day halloween advent_church may_day ramadan_end").split())
VOLUNTEER_IDS = frozenset(["volunteering"] + ["volunteering_" + s for s in (
    "sport housing leisure interest_union movement_political culture social religious cooperative").split()])
RESOURCE_IDS = frozenset("ulf_" + s for s in (
    "E212 E213 E214 E215 E216 E217 E218 E219 E220 E222 E223 E224 E640").split())
IDENTITY_STATES = {
    "sexual_orientation_self_description": ("heterosexual", "homosexual", "bisexual", "pansexual",
        "asexual", "declines_categorisation", "uncertain"),
    "gender_identity_self_description": ("woman", "man", "nonbinary", "declines_categorisation", "uncertain"),
    "young_adult_relationship_status": ("single", "one_relationship", "multiple_parallel_relationships", "other"),
}
HEALTH_STATES = {
    **{i: ("below_threshold", "lower_severity", "higher_severity") for i in (
        "health_sleep_severity", "health_anxiety_severity", "health_stress_severity")},
    **{i: ("meets_measure", "does_not_meet_measure") for i in (
        "health_depression_doctor_history", "health_good_general_health", "health_good_mental_wellbeing")},
    "health_disability_status": ("no_self_reported_disability", "disability_not_classified_reduced", "disability_reduced_capacity"),
    "crime_person_victimization": ("reported_victimization", "no_reported_victimization"),
    **{i: ("daily", "occasional", "not_current") for i in ("smoking_current", "snus_current", "vaping_current")},
    "alcohol_use_and_screen": ("no_use", "less_weekly_below_screen", "less_weekly_screen_positive",
                                "weekly_below_screen", "weekly_screen_positive"),
    "drug_use_and_screen": ("no_reported_use", "use_below_screen", "use_screen_positive"),
    "gambling_participation_and_risk": ("no_gambling", "gambling_score_zero", "pgsi_1_2", "pgsi_3_7", "pgsi_8_plus"),
}
ABSENCE_STATES = frozenset(("no", "not_reported_yes", "none", "none_in_year", "no_use", "no_reported_use",
    "no_gambling", "not_current", "below_threshold", "does_not_meet_measure", "no_self_reported_disability",
    "no_reported_victimization", "other_nonparticipation", "not_at_all", "not_very"))
MISSING_STATES = frozenset(("unknown", "missing", "not_stated", "uncertain", "declines_categorisation",
    "remaining_states_not_extracted", "SAKNAS", "uppgift om utbildningsnivå saknas"))
# FHM SRHR2024 tables 2-3 distinguish these responses from item nonresponse.
# Keep the exception source/measure scoped: "uncertain" elsewhere can be missing.
IDENTITY_RESPONSE_IDS = frozenset(("sexual_orientation_self_description", "gender_identity_self_description"))
ALIASES = {"base:civil_status": "base:marital_status", "civil_status": "base:marital_status",
           "base:education": "base:education_level"}


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _hash(value):
    return hashlib.sha256(_json(value).encode("utf-8")).hexdigest()


def _draw(person, seed, stream, ident):
    # An explicit stream/key, never Python's process-randomized hash or global RNG.
    h = _hash([DRAW_VERSION, str(person), seed, stream, ident])
    return int(h[:13], 16) / float(16 ** 13)


def _alias(ident):
    return ALIASES.get(ident, ident)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _vector(value, states, percent=False):
    if not isinstance(value, dict) or set(value) != set(states):
        return None
    scale = 100.0 if percent else 1.0
    if any(not _number(v) or not 0 <= v <= scale for v in value.values()):
        return None
    # Printed percentages can sum to 99 or 101. Do not silently normalize them.
    tolerance = 1.01 if percent else 1e-6
    if abs(sum(value.values()) - scale) > tolerance:
        return None
    return {k: v / scale for k, v in value.items()}


def _unknown(reason, a=None):
    a = a or {}
    return {"probability": None, "basis": "unknown", "event": None, "reason": reason,
            "source_ids": sorted(a.get("source_ids", [])), "unit": a.get("unit"),
            "reference_period": a.get("reference_period"),
            "population": copy.deepcopy(a.get("eligible_population")),
            "evidence_status": a.get("origin", "unknown")}


def _identity_response(a):
    return bool(a and a.get("id") in IDENTITY_RESPONSE_IDS
                and a.get("value") in ("uncertain", "declines_categorisation")
                and a.get("source_ids") == ["fhm_srhr2024"]
                and a.get("unit") == "person"
                and a.get("reference_period") == "current self-report"
                and a.get("reference_year") == "2024–2025")


def _measure(a, vector, event_states, basis, event, field):
    if vector is None or not a.get("source_ids"):
        return _unknown("Missing/invalid reviewed probability vector or source trace", a)
    p = sum(vector[k] for k in event_states)
    # A zero or impossible event on an assigned record is not infinite rarity.
    if not 0 < p <= 1:
        return _unknown("Assigned event has zero/invalid mass; do not reward inconsistency", a)
    d = a.get("distribution", {})
    return {"probability": p, "basis": basis, "event": event, "event_states": list(event_states),
            "field": field, "source_ids": sorted(a.get("source_ids", [])), "unit": a.get("unit"),
            "reference_period": a.get("reference_period"), "reference_year": a.get("reference_year"),
            "population": copy.deepcopy(a.get("eligible_population")),
            "conditioning": copy.deepcopy(d.get("conditioning", a.get("conditioning", {}))),
            "evidence_status": a.get("origin", "unknown"),
            "uncertainty": "Source uncertainty/rounding retained in assignments; no CI is not zero uncertainty.",
            "reason": "Explicit semantic adapter; this is not a complete-person joint probability"}


def _rarity(a):
    """A narrow allowlist. New families/periods need an explicit reviewed adapter."""
    ident, value = a["id"], a.get("value")
    d = a.get("distribution") or {}
    unit, period = a.get("unit"), a.get("reference_period")
    if unit != "person":
        return _unknown("No reviewed person-prevalence conversion for this unit", a)
    if not isinstance(value, str):
        return _unknown("Composite value: no exact-conjunction rarity bonus", a)
    if value in ABSENCE_STATES or value in MISSING_STATES and not _identity_response(a):
        return _unknown("Absence/nonresponse receives no automatic rarity bonus", a)
    if ident == "religious_service_attendance_frequency":
        states = ("at_least_monthly", "some_but_less_than_monthly", "none_in_year")
        if (period == "past 12 months" and a.get("source_ids") == ["som_religious_practice_2025"]
                and a.get("reference_year") == 2025 and value in states):
            return _measure(a, _vector(d.get("raw_percent"), states, True), [value],
                            "source_eligible_marginal", ident + ":" + value, "raw_percent")
        return _unknown("Unreviewed attendance source or period", a)
    if ident == "child_registered_family_type":
        from rich_child_family import SOURCE_ID, SOURCE_YEAR, PERIOD, MEASUREMENT_SEMANTICS_VERSION, STATES
        if (period != PERIOD or value not in STATES or a.get("source_ids") != [SOURCE_ID] or
                a.get("reference_year") != SOURCE_YEAR or
                a.get("measurement_semantics_version") != MEASUREMENT_SEMANTICS_VERSION):
            return _unknown("Unreviewed child-family measure/source/period", a)
        result = _measure(a, _vector(d.get("empirical_probabilities"), STATES), [value],
            "source_home_living_child_age_sex_background", value, "empirical_probabilities")
        result["limitation"] = ("Published child-level family counts within age, registered sex and background. "
            "This is not a whole-population rate or the modeled household-compatible draw probability; "
            "it does not describe custody or actual residence.")
        return result
    if ident == "child_selfrated_general_health":
        from rich_child_health import SOURCE_ID, SOURCE_YEAR, MEASUREMENT_SEMANTICS_VERSION, STATES
        if (period != "current self-report" or value not in STATES or
                a.get("source_ids") != [SOURCE_ID] or a.get("reference_year") != SOURCE_YEAR or
                a.get("measurement_semantics_version") != MEASUREMENT_SEMANTICS_VERSION):
            return _unknown("Unreviewed child-health measure/source/period", a)
        result = _measure(a, _vector(d.get("probabilities"), STATES), [value],
            "school_survey_age_category_with_transport_assumptions", value, "probabilities")
        result["limitation"] = ("Rounded 2021/22 school-survey rates by age and self-reported girl/boy; "
            "transport to current register children is modeled. This is neither a diagnosis nor a validated national current rate.")
        return result
    if (ident == "scouts_membership_youth_prior" and value == "yes" and
            period == "membership/affiliation; observation year unknown; published 2024" and
            a.get("origin") == "model_prior_assignment" and
            a.get("source_ids") == ["scouts_strategy_2024"] and
            a.get("eligible_population") == {"country": "Sweden", "minimum_age": 8, "maximum_age": 25}):
        result = _measure(a, _vector(d.get("probabilities"), ("yes", "no")), ["yes"],
                          "evidence_informed_approximate_model_prior", "scout_membership_affiliation", "probabilities")
        result["uncertainty"] = ("Nominal rounded prior from 'just under 2.5%' in a 2024 publication; "
                                 "observation year unknown. No empirical confidence interval or joint dependence is established.")
        result["model_prior"] = copy.deepcopy(d.get("model_prior", {}))
        return result
    if ident in FREQUENCY_IDS and period == "past 12 months" and value in FREQUENCIES:
        v = _vector(d.get("raw_percent"), FREQUENCIES, True)
        return _measure(a, v, FREQUENCIES[:-1], "source_eligible_marginal", "any_activity_in_reference_year", "raw_percent")
    binary = (ident in MEMBERSHIP_IDS and period == "current" or
              ident in HOLIDAY_IDS | VOLUNTEER_IDS and period == "past 12 months" or
              ident == "som_demonstration" and period == "past 12 months" or
              ident in RESOURCE_IDS and period == ("past 12 months" if ident == "ulf_E212" else "current circumstances or affordability") or
              ident == "ulf_F556" and period == "past 12 months" or
              ident == "belief_in_god" and period == "current belief" or
              ident == "church_of_sweden_membership" and period == "year-end 2025")
    if binary and value == "yes":
        # raw_percent precedes the sampler's age/latent/parent draw for these IDs.
        return _measure(a, _vector(d.get("raw_percent"), ("yes", "no"), True), ["yes"],
                        "source_eligible_marginal", ident, "raw_percent")
    if ident in ("trans_experience_self_report", "intersex_variation_self_report", "weekly_prayer", "monthly_religious_attendance"):
        expected = "current self-report" if ident in ("trans_experience_self_report", "intersex_variation_self_report") else "past 12 months"
        if period == expected and value == "yes":
            basis = "source_sex_conditional" if d.get("conditioning", {}).get("registered_sex") else "source_eligible_marginal"
            return _measure(a, _vector(d.get("raw_percent"), ("yes", "not_reported_yes"), True), ["yes"], basis, ident, "raw_percent")
    if ident in IDENTITY_STATES and period == "current self-report" and value in IDENTITY_STATES[ident] and value != "other":
        basis = "source_sex_conditional" if d.get("conditioning", {}).get("registered_sex") else "source_eligible_marginal"
        return _measure(a, _vector(d.get("raw_percent"), IDENTITY_STATES[ident], True), [value], basis, value, "raw_percent")
    if ident in HEALTH_STATES and value in HEALTH_STATES[ident]:
        expected = ("past two weeks" if ident == "health_good_mental_wellbeing" else
                    "calendar year 2025" if ident == "crime_person_victimization" else
                    "past 12 months" if ident in ("health_depression_doctor_history", "alcohol_use_and_screen", "drug_use_and_screen", "gambling_participation_and_risk") else "current self-report")
        if period != expected:
            return _unknown("Unreviewed measurement period", a)
        states = HEALTH_STATES[ident]
        event_states, event = [value], value
        if ident == "alcohol_use_and_screen":
            event_states = [s for s in states if s.endswith("screen_positive")] if value.endswith("screen_positive") else [s for s in states if s != "no_use"]
            event = "screen_positive" if value.endswith("screen_positive") else "any_past_year_use"
        elif ident == "drug_use_and_screen" and value == "use_below_screen":
            event_states, event = list(states[1:]), "any_past_year_use"
        elif ident == "gambling_participation_and_risk":
            event_states = list(states[1:]) if value == "gambling_score_zero" else list(states[states.index(value):])
            event = "any_past_year_gambling" if value == "gambling_score_zero" else "at_least_" + value
        elif ident == "health_disability_status":
            event_states, event = list(states[1:]), "any_self_reported_disability"
        elif ident in ("smoking_current", "snus_current", "vaping_current"):
            event_states, event = list(states[:2]), "any_current_use"
        v = _vector(d.get("raw_percent"), states, True)
        return _measure(a, v, event_states, "source_conditional_or_derived_partition", event, "raw_percent")
    if ident in ("parental_loss_by_age18", "parental_loss_by_current_age") and value in ("mother_only", "father_only", "both"):
        window = a.get("event_age_window")
        if not isinstance(window, list) or len(window) != 2 or window[0] != 0 or not _number(window[1]) or not 0 <= window[1] <= 21:
            return _unknown("Parental-loss age window is unavailable/unreviewed", a)
        states = ("none", "mother_only", "father_only", "both")
        return _measure(a, _vector(d.get("probabilities"), states), states[1:],
                        "model_prior_any_parent_loss", "any_parent_loss_in_explicit_window", "probabilities")
    if ident in ("crime_recorded_lagforing_history", "crime_recorded_fraud_history") and value == "yes":
        if not str(period).startswith("recorded decisions from age 15 through age "):
            return _unknown("Unreviewed registered-history window", a)
        # In the child/fraud record probabilities is conditional on any history.
        return _measure(a, _vector(d.get("empirical_probabilities"), ("yes", "no")), ["yes"],
                        "source_cohort_cumulative_with_transport_assumptions", ident, "empirical_probabilities")
    if ident == "personal_religious_affiliation" and period == "2024":
        states = ("christian", "muslim", "jewish", "buddhist", "hindu", "other", "unaffiliated", "not_stated")
        if value in states and value not in ("other", "unaffiliated", "not_stated"):
            # Existing sampler receipts do not identify whether importance was
            # already supplied. Never call this a national or measured marginal.
            result = _measure(a, _vector(d.get("probabilities"), states), [value],
                              "model_assignment_distribution_conditioning_unresolved", value, "probabilities")
            result["limitation"] = ("Swedish-language adult model prior, possibly conditional on pre-existing "
                                    "religious importance; current receipts do not distinguish those paths. "
                                    "Rounded-zero minority cells are model priors, not observed rates.")
            return result
    return _unknown("No reviewed semantic prevalence adapter for this ID/state/period", a)


def _salience(ident, value, age=None):
    if _number(age) and age < 18 and ident in ("base:marital_status", "base:education_level", "base:occupation"):
        return 0.0, "minor_context_without_adult_history_floor"
    if ident == "base:marital_status":
        return (0.88 if value in ("änka eller änkling", "widowed", "ÄNKL", "skild", "divorced") else 0.72, "adult_relationship_history")
    if ident in ("base:education_level", "base:occupation"):
        return 0.80, "education_or_work_history"
    if ident in ("parental_loss_by_age18", "parental_loss_by_current_age") and value != "none":
        return 0.88, "established_life_history_without_inferred_trauma"
    if ident in ("crime_recorded_lagforing_history", "crime_recorded_fraud_history") and value == "yes":
        return 0.84, "established_bounded_history_without_inferred_offence"
    if ident in ("parental_education_background", "registered_own_child_count_group", "household_person_position",
                 "household_resident_child_count_group", "migration_residence_history"):
        return 0.72, "family_or_life_context"
    return 0.0, "no_extra_salience_assignment"


def _content(a):
    value = a.get("value_sv", a.get("value"))
    if value is None:
        value = a.get("value")
    if not isinstance(value, str):
        value = _json(value)
    parts = [a.get("label_sv", a["id"]) + ": " + value]
    if a.get("reference_period"):
        parts.append("måttets period: " + str(a["reference_period"]))
    if a.get("unit"):
        parts.append("enhet: " + str(a["unit"]))
    if _identity_response(a):
        if a["value"] == "uncertain":
            parts.append("Osäkerheten är personens självbeskrivning, inte en saknad uppgift. "
                         "Behåll den öppen; välj ingen bestämd identitetskategori eller förklaring åt personen.")
        else:
            parts.append("Personen vill inte kategorisera sig. Det är en självbeskrivning, inte bortfall "
                         "eller ett besked om att personen döljer en annan identitet.")
    return "; ".join(parts)


def _constraint_only_reason(ident, value, assignment=None):
    """State semantics, not Swedish negation or sentiment matching.

    A negative answer to a favourable-health question is still health context;
    hardship, bereavement and other affirmative life events are not absences.
    Composite boat relations are constraint bookkeeping: their positive inputs
    (ownership/use) can be selected without carrying the negative half along.
    """
    if ident in ("personality_big_five", "personality_bfas_aspects"):
        return "latent_personality_scores_are_not_a_narrative_checklist"
    if _identity_response(assignment):
        return None
    if value is None or value == "" or isinstance(value, str) and value in MISSING_STATES:
        return "missing_state_is_constraint_only"
    if ident == "person_registered_housing_form" and value == "ÖVRIGT":
        return "missing_state_is_constraint_only"
    if ident == "boat_ownership_use_relationship":
        return "derived_boat_relation_is_constraint_only_select_positive_inputs"
    if ident in ("health_good_general_health", "health_good_mental_wellbeing") and value == "does_not_meet_measure":
        return None
    if ((ident == "household_resident_child_count_group" and value == "UB") or
        (ident == "registered_own_child_count_group" and value == "zero") or
        (ident == "childlessness_by_age" and value == "yes") or
        (ident in FREQUENCY_IDS and _number(value) and value == 0) or
        (ident == "personal_religious_affiliation" and value == "unaffiliated")):
        return "explicit_absence_is_constraint_only"
    if value is False or isinstance(value, str) and value in ABSENCE_STATES:
        return "explicit_absence_is_constraint_only"
    return None


def _q(person, seed, ident, prevalence, value, floor=0.0, assignment=None):
    if _constraint_only_reason(ident, value, assignment):
        return 0.0
    p = prevalence.get("probability")
    q = POLICY["common_probability"]
    if p is not None:
        q += POLICY["rarity_increment"] * math.exp(-((p / POLICY["rarity_scale"]) ** 2))
    q = max(q, floor)
    q += POLICY["person_jitter"] * (2 * _draw(person, seed, "person_emphasis", "all") - 1)
    q += POLICY["candidate_jitter"] * (2 * _draw(person, seed, "candidate_emphasis", ident) - 1)
    return max(0.0, min(POLICY["maximum_probability"], q))


def _finish(person, seed, kind, candidates, **extra):
    candidates = sorted(candidates, key=lambda c: c["id"])
    selected = [copy.deepcopy(c) for c in candidates if c["selected"]]
    plan = {"version": VERSION, "kind": kind, "person_id": str(person), "variant_seed": seed,
            "policy": copy.deepcopy(POLICY), "candidates": candidates, "selected": selected,
            "diagnostics": {"candidate_count": len(candidates), "selected_count": len(selected),
                "unknown_prevalence_count": sum(c.get("prevalence", {}).get("probability") is None for c in candidates),
                "constraint_only_count": sum(bool(c.get("narrative_exclusion_reason")) for c in candidates),
                "overloaded": len(selected) > POLICY["overload_warning_count"],
                "facts_changed": False, "selection_is_not_achieved_mention": True}}
    plan.update(extra)
    return plan


def anchor_selection(row, assignments, variant_seed=0):
    """Select raw anchors even if no life passage yet mentions them.

    row may be a sampled-row wrapper (id, base) or the original base (uuid).
    Duplicate IDs/aliases with conflicting values fail rather than disappear.
    """
    base = row.get("base", row)
    person = row.get("id", base.get("uuid", base.get("id")))
    if not person:
        raise ValueError("A stable person ID is required")
    _json(variant_seed)  # Reject nonserializable/NaN seeds, not a global RNG seed.
    by_id, input_hashes = {}, {}
    for original in assignments:
        a = copy.deepcopy(original)
        if not isinstance(a.get("id"), str) or not a["id"]:
            raise ValueError("Every assignment needs a stable nonempty ID")
        key = _alias(a["id"])
        input_hashes.setdefault(key, {})[a["id"]] = _hash(original)
        a["id"] = key
        if key in by_id:
            if by_id[key]["value"] != a.get("value"):
                raise ValueError("Conflicting duplicate/alias assignment: " + key)
            if _hash(by_id[key]) != _hash(a):
                raise ValueError("Duplicate/alias carries different evidence: " + key)
            continue
        by_id[key] = a
    base_labels = {"marital_status": "Civilstånd", "education_level": "Utbildningsbakgrund",
                   "occupation": "Yrke", "employment_status": "Sysselsättning",
                   "background": "Registrerad bakgrund", "country_of_birth": "Födelseland"}
    for key, label in base_labels.items():
        if base.get(key) is None or base.get(key) == "":
            continue
        ident = "base:" + key
        a = {"id": ident, "label_sv": label, "value": copy.deepcopy(base[key]),
             "origin": "base_record", "unit": "person"}
        if ident in by_id and by_id[ident].get("value") != a["value"]:
            raise ValueError("Assignment conflicts with base field: " + ident)
        by_id.setdefault(ident, a)
        input_hashes.setdefault(ident, {ident: _hash(a)})
    candidates = []
    for key, a in sorted(by_id.items()):
        p = _unknown("Base joint-cell probabilities are not trait prevalence", a) if key.startswith("base:") else _rarity(a)
        floor, why = _salience(key, a.get("value"), base.get("age"))
        q = _q(person, variant_seed, key, p, a.get("value"), floor, assignment=a)
        exclusion = _constraint_only_reason(key, a.get("value"), a)
        if key == "base:marital_status" and _number(base.get("age")) and base["age"] < 18 and a.get("value") in ("ogift", "unmarried", "single"):
            q, why = 0.0, "unmarried_minor_is_structurally_inapplicable_as_marital_history"
        draw = _draw(person, variant_seed, "anchor_selection", key)
        candidates.append({"id": key, "anchor_ids": [key], "detail_ids": [], "content": _content(a),
            "value": copy.deepcopy(a.get("value")), "origin": a.get("origin"),
            "prevalence": p, "salience": {"floor": floor, "basis": why},
            "inclusion_probability": q, "draw": draw, "selected": draw < q,
            "reasons": [p["reason"], why] + ([exclusion] if exclusion else []),
            "narrative_exclusion_reason": exclusion,
            "assignment_hashes": dict(sorted(input_hashes[key].items()))})
    def merge(primary, others, reason):
        mapped = {c["id"]: c for c in candidates}
        if primary not in mapped:
            return
        lead = mapped[primary]
        if lead.get("narrative_exclusion_reason"):
            return
        for ident in sorted(set(others) - {primary}):
            if ident not in mapped:
                continue
            child = mapped[ident]
            # Keep the full negative candidate in the audit, but do not smuggle
            # its content into a positive household priority.
            if child.get("narrative_exclusion_reason"):
                continue
            lead["anchor_ids"] = sorted(set(lead["anchor_ids"] + child["anchor_ids"]))
            lead["content"] += "\n" + child["content"]
            lead["assignment_hashes"].update(child["assignment_hashes"])
            candidates.remove(child)
        if len(lead["anchor_ids"]) > 1:
            lead["reasons"].append(reason)

    # Group positive presence/type/count, retaining their different denominators.
    if "religious_service_attendance_frequency" in by_id:
        merge("religious_service_attendance_frequency", ("monthly_religious_attendance",),
              "Attendance frequency and its derived threshold are one narrative topic")
    # Absence of other species remains available in the full constraint record.
    pet_ids = ("household_pet_any", "household_pet_dog", "household_pet_cat", "household_pet_small",
               "household_dog_count_group", "household_cat_count_group")
    if "household_pet_any" in by_id:
        merge("household_pet_any", pet_ids, "Related household pet presence/type/count; no combined person prevalence")
    # Ownership and recent use remain different facts. Select their positive
    # inputs; the derived conjunction remains constraint-only bookkeeping.
    boat_ids = ("household_boat", "boating_participation", "boat_ownership_use_relationship",
                "household_boat_count_group", "household_sailboat", "boat_club_household")
    boat_primary = next((k for k in ("household_boat", "boating_participation")
                         if k in by_id and not _constraint_only_reason(k, by_id[k].get("value"))), None)
    if boat_primary:
        merge(boat_primary, boat_ids, "Related ownership/use/count facts retain separate scopes; no joint rarity product")
    # A positive fraud subtype includes, rather than independently competing with,
    # its positive broad registered-history parent. Different health axes remain
    # separate; their categorical subtypes are handled inside _rarity, not rerolled.
    mapped = {c["id"]: c for c in candidates}
    parent, child = "crime_recorded_lagforing_history", "crime_recorded_fraud_history"
    if all(k in mapped and mapped[k]["value"] == "yes" for k in (parent, child)):
        merge(child, [parent], "Subtype carries its parent; one selection draw, no joint rarity product")
    return _finish(person, variant_seed, "anchors", candidates,
                   input_assignment_ids=sorted(by_id),
                   constraints_policy="All original facts remain available independently of selection")


def passage_selection(person_id, life, anchor_plan, variant_seed=0):
    """Preserve whole selected-anchor bridges, then vary other whole passages.

    Significance is explicit model metadata, never inferred from sentiment words.
    Explicit fiction can contain affirmative action even when its only grounding
    anchor is an absence. Keep it eligible under its ordinary significance draw;
    those negative anchors remain silent facts and confer no rarity bonus.
    Derived and unknown-provenance absence-only passages remain excluded. This
    is a provenance-based priority filter, not a semantic prose classifier: a
    pure absence passage mislabeled as fiction may remain visible to the writer.
    An anchor with no passage remains a visible priority for the writer.
    """
    if str(person_id) != anchor_plan.get("person_id") or anchor_plan.get("kind") != "anchors":
        raise ValueError("Anchor plan must belong to this person and be an anchor plan")
    if anchor_plan.get("version") != VERSION:
        raise ValueError("Anchor plan version mismatch")
    details = {}
    for d in life.get("details", []):
        if not isinstance(d.get("id"), str) or not d["id"] or not isinstance(d.get("text"), str) or not d["text"].strip():
            raise ValueError("Life details require stable IDs and nonempty whole text")
        if d["id"] in details:
            raise ValueError("Duplicate life detail ID")
        if d.get("significance", "unspecified") not in POLICY["passage_probabilities"]:
            raise ValueError("Unknown significance; use central/supporting/incidental or omit")
        if not isinstance(d.get("anchor_ids", []), list) or not all(isinstance(a, str) for a in d.get("anchor_ids", [])):
            raise ValueError("anchor_ids must be a list of strings")
        details[d["id"]] = copy.deepcopy(d)
    anchor_candidates = {c["id"]: c for c in anchor_plan["candidates"]}
    alias_to_candidate = {a: c["id"] for c in anchor_candidates.values() for a in c["anchor_ids"]}
    chosen = {c["id"] for c in anchor_plan["selected"]}
    expected = sorted((c for c in anchor_candidates.values() if c["selected"]), key=lambda c: c["id"])
    if sorted(anchor_plan["selected"], key=lambda c: c["id"]) != expected:
        raise ValueError("Anchor plan selected list disagrees with its candidate decisions")
    expanded = {}

    def links(ident, stack=()):
        if ident in stack:
            raise ValueError("Cyclic life-detail references")
        if ident in expanded:
            return expanded[ident]
        anchors, dependencies, unresolved = set(), set(), set()
        for raw in details[ident].get("anchor_ids", []):
            ref = raw[2:] if raw.startswith("d:") else raw
            if ref in details:
                dependencies.add(ref)
                aa, dd, uu = links(ref, stack + (ident,))
                anchors.update(aa); dependencies.update(dd); unresolved.update(uu)
            else:
                key = alias_to_candidate.get(_alias(raw))
                if key:
                    anchors.add(key)
                else:
                    unresolved.add(raw)
        expanded[ident] = anchors, dependencies, unresolved
        return expanded[ident]

    for ident in sorted(details):
        links(ident)
    excluded = {}
    for ident, (linked, _, unresolved) in expanded.items():
        if (linked and not unresolved and details[ident].get("origin") != "fictional_elaboration"
                and all(anchor_candidates[k].get("narrative_exclusion_reason") for k in linked)):
            excluded[ident] = "only_constraint_anchors_no_affirmative_material_anchor"
    protected = set()
    # Cover each selected anchor once using its richest declared existing bridge.
    # Ties prefer shared coverage, then a deterministic hash independent of order.
    for anchor in sorted(chosen):
        if any(anchor in expanded[i][0] for i in protected):
            continue
        options = [i for i in details if i not in excluded and anchor in expanded[i][0]]
        if options:
            best = max(options, key=lambda i: (
                POLICY["passage_probabilities"][details[i].get("significance", "unspecified")],
                len(expanded[i][0] & chosen), _draw(person_id, variant_seed, "bridge_tie", i)))
            protected.add(best)
            protected.update(expanded[best][1] - excluded.keys())
    candidates = []
    for ident, d in sorted(details.items()):
        level = d.get("significance", "unspecified")
        q = POLICY["passage_probabilities"][level]
        if ident in excluded:
            q = 0.0
        draw = _draw(person_id, variant_seed, "passage_selection", ident)
        selected = ident in protected or draw < q
        linked, deps, unresolved = expanded[ident]
        candidates.append({"id": "detail:" + ident, "anchor_ids": sorted({a for k in linked for a in anchor_candidates[k]["anchor_ids"]}),
            "detail_ids": [ident], "content": d["text"], "origin": d.get("origin"),
            "prevalence": _unknown("Passage significance is not population prevalence"),
            "salience": {"basis": "declared_life_significance", "significance": level},
            "inclusion_probability": 1.0 if ident in protected else q, "draw": draw,
            "selected": selected, "reasons": ["protected_anchor_bridge" if ident in protected else "whole_passage_draw"],
            "narrative_exclusion_reason": excluded.get(ident),
            "dependency_detail_ids": sorted(deps), "unresolved_anchor_ids": sorted(unresolved),
            "detail_hash": _hash(d)})
    # Preserve the whole dependency path for any independently selected passage.
    required = {i for c in candidates if c["selected"] for i in c["dependency_detail_ids"]}
    for c in candidates:
        if c["narrative_exclusion_reason"]:
            c["reasons"].append(c["narrative_exclusion_reason"])
        elif c["detail_ids"][0] in required:
            c["selected"] = True
            c["inclusion_probability"] = 1.0
            c["reasons"].append("selected_passage_dependency")
    # An established timeline has significance even without rarity or sentiment.
    timeline = life.get("timeline", [])
    if timeline:
        if not isinstance(timeline, list):
            raise ValueError("timeline must be a list")
        def timeline_key(t):
            age = t.get("age") if isinstance(t, dict) else None
            return (age if _number(age) else float("inf"), _json(t))
        ordered = sorted(copy.deepcopy(timeline), key=timeline_key)
        draw = _draw(person_id, variant_seed, "passage_selection", "life:history")
        candidates.append({"id": "life:history", "anchor_ids": [], "detail_ids": [],
            "content": _json(ordered), "origin": "life_record_timeline", "prevalence": _unknown("Timeline significance, not rarity"),
            "salience": {"basis": "established_history", "significance": "central"},
            "inclusion_probability": 0.86, "draw": draw, "selected": draw < 0.86,
            "reasons": ["preserve_history_without_inferred_trauma"], "detail_hash": _hash(ordered)})
    covered = {k for c in candidates if c["selected"] for a in c["anchor_ids"] for k in [alias_to_candidate.get(a)] if k}
    unbridged = sorted(chosen - covered)
    # Carry ALL selected anchors unchanged. This makes a weak/missing bridge
    # visible and protects exact measurement scope even if a passage is fallible.
    candidates.extend(copy.deepcopy(c) for c in anchor_plan["selected"])
    plan = _finish(person_id, variant_seed, "passages", candidates,
        anchor_plan_sha256=_hash(anchor_plan), selected_anchor_ids=sorted(chosen),
        unbridged_selected_anchor_ids=unbridged,
        unresolved_anchor_ids=sorted({u for _, _, uu in expanded.values() for u in uu}),
        anchors_rerolled=False)
    return plan


def prompt_selection(plan):
    """Project recorded priorities without rerolling supported archived plans.

    Source probabilities stay in the audit, not prose. Reading an old policy
    does not apply current selection rules or overwrite its original decisions.
    """
    if plan.get("version") not in SUPPORTED_PLAN_VERSIONS or plan.get("kind") not in ("anchors", "passages"):
        raise ValueError("Unsupported narrative-selection plan")
    return [{"id": c["id"], "anchor_ids": list(c["anchor_ids"]),
             "detail_ids": list(c["detail_ids"]), "content": c["content"],
             "reason": "; ".join(c["reasons"][-2:])}
            for c in sorted(plan["selected"], key=lambda c: c["id"])]
