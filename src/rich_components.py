"""Evidence adapters for rich fictional biographies.

Sampling produces typed observations, not mandatory prose topics. Published
marginals do not identify a full joint population: every approximation is retained
in the returned assumptions and assignment distribution. No network access.
"""

import copy
import hashlib
import json
import math
from pathlib import Path


VERSION = "rich-components-0.4.0"
SCOUTING_PRIOR_ID = "scouts_membership_youth_prior"
SCOUTING_PRIOR_PERIOD = "membership/affiliation; observation year unknown; published 2024"
FILES = (
    "research/rich_personas/identity/findings.json",
    "research/rich_personas/everyday/components.json",
    "research/rich_personas/everyday/sources.json",
)
FREQUENCY_STATES = (
    "at_least_weekly", "monthly_less_than_weekly", "quarterly_less_than_monthly",
    "yearly_less_than_quarterly", "none_in_year",
)
THRESHOLDS = ("at_least_weekly", "at_least_monthly", "at_least_quarterly", "at_least_once_year")
STATE_SV = {
    "yes": "ja", "no": "nej", "not_reported_yes": "inte ett positivt självrapporterat svar",
    "at_least_weekly": "minst varje vecka under referensåret",
    "monthly_less_than_weekly": "minst varje månad, men inte varje vecka, under referensåret",
    "quarterly_less_than_monthly": "minst varje kvartal, men inte varje månad, under referensåret",
    "yearly_less_than_quarterly": "minst en gång, men inte varje kvartal, under referensåret",
    "none_in_year": "inte under referensåret",
    "heterosexual": "heterosexuell", "homosexual": "homosexuell", "bisexual": "bisexuell",
    "pansexual": "pansexuell", "asexual": "asexuell", "woman": "kvinna", "man": "man",
    "nonbinary": "ickebinär", "declines_categorisation": "vill inte kategorisera sig",
    "uncertain": "osäker", "single": "singel", "one_relationship": "en relation",
    "multiple_parallel_relationships": "flera parallella relationer", "other": "annat",
    "fully_as_open_as_wanted": "så öppen som personen vill vara", "partly": "delvis",
    "remaining_states_not_extracted": "övriga svar, inte närmare specificerade",
    "pre_upper_secondary": "förgymnasial utbildning", "upper_secondary": "gymnasial utbildning",
    "higher_education": "eftergymnasial utbildning",
    "difficulty": "svårt eller mycket svårt att få ekonomin att gå ihop",
    "ease": "lätt eller mycket lätt att få ekonomin att gå ihop",
    "other_response": "övrigt svar på frågan, utan närmare tolkning",
    "participates": "har regelbunden fritidsaktivitet utanför hemmet som kostar pengar",
    "cannot_afford": "saknar sådan regelbunden fritidsaktivitet för att pengarna inte räcker",
    "other_nonparticipation": "saknar sådan aktivitet av annat skäl eller övrigt svar",
}
IDENTITY_LABELS = {
    "sexual_orientation_self_description": "Självbeskriven sexuell läggning",
    "gender_identity_self_description": "Självbeskriven könsidentitet",
    "trans_experience_self_report": "Självrapporterad transerfarenhet",
    "intersex_variation_self_report": "Självrapporterad intersexvariation",
    "young_adult_relationship_status": "Självbeskriven relationsstatus",
    "orientation_disclosure": "Öppenhet om sexuell läggning enligt egen önskan",
    "parental_education_background": "Föräldrarnas utbildning enligt eget svar",
    "belief_in_god": "Tror på Gud", "weekly_prayer": "Bett till Gud minst varje vecka",
    "monthly_religious_attendance": "Besökt gudstjänst eller religiöst möte minst varje månad",
    "church_of_sweden_membership": "Medlem i Svenska kyrkan",
    "childlessness_by_age": "Har inga registrerade barn",
}


def _number(value, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("statistic must be a finite number")
    if value < 0 or (maximum is not None and value > maximum):
        raise ValueError("statistic outside allowed range")
    return float(value)


def _percent(value):
    return _number(value, 100.0)


def _distribution(weights, rounding_tolerance=1.0):
    if not isinstance(weights, dict) or not weights:
        raise ValueError("empty categorical distribution")
    values = {str(k): _percent(v) for k, v in weights.items()}
    total = sum(values.values())
    if total <= 0 or abs(total - 100.0) > rounding_tolerance + 1e-9:
        raise ValueError("categorical percentages do not sum to 100 within rounding tolerance")
    return {k: v / total for k, v in values.items()}


def _binary(percent, negative="no"):
    value = _percent(percent)
    return {"yes": value, negative: 100.0 - value}


def _nested(statistic):
    cumulative = [_percent(statistic["percent"][k]) for k in THRESHOLDS]
    if any(a > b for a, b in zip(cumulative, cumulative[1:])):
        raise ValueError("nested frequency thresholds are not monotone")
    exclusive = dict(zip(FREQUENCY_STATES, [cumulative[0]] +
                         [b - a for a, b in zip(cumulative, cumulative[1:])] + [100 - cumulative[-1]]))
    supplied = statistic.get("exclusive_percent_derived")
    if supplied is not None and (set(supplied) != set(exclusive) or any(
            abs(_percent(supplied[k]) - v) > 1e-8 for k, v in exclusive.items())):
        raise ValueError("stored exclusive bins disagree with cumulative thresholds")
    return exclusive


def _disable(component, reason):
    component["enabled"] = False
    component["disabled_reason"] = reason
    return component


def _everyday(row):
    c = copy.deepcopy(row)
    c.update(enabled=True, adapter="everyday", source_ids=[row["source_id"]], raw_evidence=copy.deepcopy(row))
    if row.get("unit") != "person":
        return _disable(c, "requires a household, family or object sampler; not a person probability")
    if row.get("status") == "approximate_model_prior":
        # This reviewed organisation estimate is not a precise survey cell.
        # Do not make all approximate or held research rows executable.
        prior, stat = row.get("model_prior", {}), row.get("statistic", {})
        if (row["id"] != SCOUTING_PRIOR_ID or row["source_id"] != "scouts_strategy_2024" or
                row.get("eligible_population") != {"country": "Sweden", "minimum_age": 8, "maximum_age": 25} or
                row.get("reference_period") != SCOUTING_PRIOR_PERIOD or
                row.get("reference_year") is not None or row.get("publication_year") != 2024 or
                stat.get("kind") != "approximate_proportion" or stat.get("qualifier") != "just_under" or
                _percent(stat.get("reported_percent")) != 2.5 or
                _number(prior.get("nominal_probability"), 1) != 0.025):
            return _disable(c, "unreviewed approximate-prior semantics or scope")
        if any(row.get(k) for k in ("joint_cells", "conditional_estimates", "conditional_annual_estimates")):
            return _disable(c, "scouting prior has no reviewed conditional cells")
        c["percent_weights"] = _binary(100 * prior["nominal_probability"])
        c["assignment_origin"] = "model_prior_assignment"
        c["adapter"] = "scouting_approximate_prior"
        return c
    if row.get("status") not in ("numeric_anchor", "derived_conditional_anchor", "historical_anchor"):
        return _disable(c, "research status is not an executable numeric anchor")
    stat = row.get("statistic", {})
    if stat.get("kind") == "nested_frequency_distribution":
        c["percent_weights"] = _nested(stat)
    elif stat.get("kind") == "proportion":
        c["percent_weights"] = _binary(stat.get("percent"))
    elif stat.get("kind") == "conditional_proportion" or (stat.get("kind") == "count" and row.get("status") == "derived_conditional_anchor"):
        if not row.get("joint_cells"):
            return _disable(c, "conditional estimate has no usable cells")
        c["requires_joint_cell"] = True
    else:
        return _disable(c, "unsupported or non-probability statistic kind")
    if "percent_weights" in c:
        _distribution(c["percent_weights"])
    if row.get("status") == "historical_anchor":
        c.setdefault("notes", []).append("Historical rate transported to the current persona snapshot; reference year is retained, not updated.")
    if row.get("denominator_source"):
        c.setdefault("notes", []).append("Derived rate denominator provenance: " + json.dumps(row["denominator_source"], ensure_ascii=False))
    if c["id"].startswith("volunteering_"):
        c["parent_component"] = "volunteering"
    if c["id"] == "som_swedish_film":
        c["frequency_parent"] = "som_film"
    for cell in c.get("conditional_annual_estimates", []) + c.get("conditional_estimates", []) + c.get("joint_cells", []):
        if cell.get("percent") is not None:
            _percent(cell["percent"])
        if cell.get("margin_percent_points") is not None:
            _percent(cell["margin_percent_points"])
    return c


def _exclusive_bundle(components, first_id, second_id, bundle_id, label, states):
    """Combine two disjoint answers to the same measured question."""
    rows = {c["id"]: c for c in components}
    if first_id not in rows or second_id not in rows:
        return None
    first, second = rows[first_id], rows[second_id]
    if not first.get("enabled") or not second.get("enabled"):
        _disable(first, "exclusive-answer bundle is unavailable")
        _disable(second, "exclusive-answer bundle is unavailable")
        return None
    c = copy.deepcopy(first)
    c.update(id=bundle_id, label_sv=label, adapter="exclusive_answers",
             source_ids=list(dict.fromkeys(first["source_ids"] + second["source_ids"])),
             raw_evidence=[first["raw_evidence"], second["raw_evidence"]],
             source_locator={first_id: first.get("source_locator"), second_id: second.get("source_locator")},
             bundled_component_ids=[first_id, second_id])
    def weights(a, b):
        a, b = _percent(a), _percent(b)
        if a + b > 100 + 1e-9:
            raise ValueError("disjoint answer percentages exceed 100")
        return dict(zip(states, (a, b, max(0, 100 - a - b))))
    c["percent_weights"] = weights(first["percent_weights"]["yes"], second["percent_weights"]["yes"])
    second_cells = {(r.get("age_min"), r.get("age_max"), r.get("registered_sex")): r for r in second.get("joint_cells", [])}
    c["joint_cells"] = []
    for a in first.get("joint_cells", []):
        b = second_cells.get((a.get("age_min"), a.get("age_max"), a.get("registered_sex")))
        cell = {k: a[k] for k in ("age_min", "age_max", "registered_sex")}
        cell["percent_weights"] = weights(a["percent"], b["percent"]) if b and a.get("percent") is not None and b.get("percent") is not None else None
        cell["source_cells"] = {first_id: copy.deepcopy(a), second_id: copy.deepcopy(b)}
        c["joint_cells"].append(cell)
    c.setdefault("notes", []).append("Mutually exclusive answers to one question; residual is not interpreted as a specific middle state.")
    _disable(first, "sampled in categorical bundle " + bundle_id)
    _disable(second, "sampled in categorical bundle " + bundle_id)
    return c


def _identity(row, sources):
    source = sources.get(row.get("source_ids", [None])[0], {})
    c = {"id": row["id"], "label_sv": IDENTITY_LABELS.get(row["id"], row["definition"]),
         "domain": row["domain"], "source_ids": row.get("source_ids", []), "unit": "person",
         "reference_year": source.get("reference_year"), "reference_period": "current self-report",
         "source_locator": row.get("locator"), "eligible_population": {"minimum_age": 16, "maximum_age": 84},
         "notes": list(row.get("mapping_hazards", [])), "raw_evidence": copy.deepcopy(row),
         "enabled": True, "adapter": "identity"}
    ident, evidence = row["id"], row["evidence"]
    if ident in ("sexual_orientation_self_description", "gender_identity_self_description"):
        c["sex_percent_weights"] = {
            sex: {r["state"]: r[column]["percent"] for r in evidence}
            for sex, column in (("Man", "registered_male"), ("Kvinna", "registered_female"))}
        for weights in c["sex_percent_weights"].values():
            _distribution(weights)
    elif ident in ("trans_experience_self_report", "intersex_variation_self_report"):
        c["sex_percent_weights"] = {
            sex: _binary(evidence[0][column]["percent"], "not_reported_yes")
            for sex, column in (("Man", "registered_male"), ("Kvinna", "registered_female"))}
        c["notes"].append("Complement means not a positive self-report; no clinical or identity inference.")
    elif ident in ("young_adult_relationship_status", "orientation_disclosure"):
        c["eligible_population"] = {"minimum_age": 16, "maximum_age": 29}
        c["percent_weights"] = evidence["states"]
        _distribution(c["percent_weights"])
        if ident == "orientation_disclosure":
            c["requires_nonheterosexual_response"] = True
    elif ident == "parental_education_background":
        c["eligible_population"] = {"minimum_age": 16, "maximum_age": 29}
        c["parent_percent_weights"] = {p: dict(zip(evidence["states"], evidence[p])) for p in ("mother", "father")}
        for weights in c["parent_percent_weights"].values():
            _distribution(weights)
        c["notes"].append("Separate mother/father education marginals sampled independently; pairing is not measured.")
    elif ident in ("belief_in_god", "weekly_prayer", "monthly_religious_attendance"):
        # The everyday source's inspected 2025 SOM methods resolve the earlier
        # identity extraction's age-scope gap; retain both source records.
        method = sources.get("som_trends_2025", {}).get("method", {})
        frame = method.get("frame", "") if isinstance(method, dict) else ""
        if "16+" not in frame and "16" not in source.get("population", ""):
            return _disable(c, "SOM age scope has not been verified")
        c["eligible_population"] = {"minimum_age": 16, "maximum_age": None}
        c["percent_weights"] = evidence.get("states") or _binary(evidence["yes"], "not_reported_yes")
        c["reference_period"] = "current belief" if ident == "belief_in_god" else "past 12 months"
        c["notes"].append("Belief, prayer and attendance are separate marginals, not a measured religious joint distribution.")
    elif ident == "church_of_sweden_membership":
        c["eligible_population"] = {"minimum_age": 0, "maximum_age": None}
        c["percent_weights"] = _binary(evidence["reported_population_percent"])
        c["reference_period"] = "year-end 2025"
        c["notes"].append("All-resident membership marginal; age/origin dependencies are unmeasured here.")
    elif ident == "childlessness_by_age":
        c["eligible_population"] = {"minimum_age": 25, "maximum_age": 50}
        c["exact_age_sex_weights"] = {int(age): {
            "Kvinna": _binary(values[0]), "Man": _binary(values[1])}
            for age, values in evidence["age_rows"].items()}
        c["requires_sweden_born"] = True
        c["reference_period"] = "registered parenthood status in 2023"
    else:
        raise ValueError("Unsupported identity observation")
    if "percent_weights" in c:
        _distribution(c["percent_weights"])
    return c


def load_registry(root=None):
    """Build the executable field registry from validated source evidence."""
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    documents, hashes = [], {}
    for relative in FILES:
        raw = (root / relative).read_bytes()
        hashes[relative] = hashlib.sha256(raw).hexdigest()
        documents.append(json.loads(raw))
    identity, everyday, source_doc = documents
    sources = {}
    for source in identity.get("sources", []) + source_doc.get("sources", []):
        sid = source["id"]
        if sid in sources:
            previous = sources[sid]
            if previous.get("url") != source.get("url"):
                raise ValueError("conflicting source URLs for " + sid)
            variants = previous.get("research_variants", [copy.deepcopy(previous)])
            sources[sid] = dict(previous, **copy.deepcopy(source))
            sources[sid]["research_variants"] = variants + [copy.deepcopy(source)]
        else:
            sources[sid] = copy.deepcopy(source)
    components, ids = [], set()
    for adapter, rows in ((_identity, identity.get("components", [])), (_everyday, everyday.get("components", []))):
        for row in rows:
            # Household measurements are inputs to their own sampler, not fields
            # in the person-level component sampler.
            if adapter is _everyday and row.get("unit") != "person":
                continue
            if row["id"] in ids:
                raise ValueError("duplicate component ID: " + row["id"])
            ids.add(row["id"])
            try:
                c = adapter(row, sources) if adapter is _identity else adapter(row)
            except (ValueError, KeyError, TypeError) as error:
                c = _disable({"id": row["id"], "label_sv": row.get("label_sv", row.get("definition", row["id"])),
                              "source_ids": row.get("source_ids", [row.get("source_id")]),
                              "raw_evidence": copy.deepcopy(row)}, "invalid evidence: " + str(error))
            if any(sid not in sources or not sources[sid].get("url") for sid in c["source_ids"]):
                _disable(c, "missing traceable source")
            if c.get("enabled"):
                notes = c.setdefault("notes", [])
                if c.get("measurement_detail"):
                    notes.append("Measurement definition: " + c["measurement_detail"])
                for sid in c["source_ids"]:
                    source = sources[sid]
                    notes.extend(source.get("limitations", []))
                    if source.get("definitions", {}).get("age"):
                        notes.append("Source age definition: " + source["definitions"]["age"] +
                                     " Persona age selects this band as a snapshot proxy; no longitudinal age alignment is claimed.")
                c["notes"] = list(dict.fromkeys(notes))
            if not c["enabled"]:
                raise ValueError("Invalid component evidence: " + c["disabled_reason"])
            components.append(c)
    for args in (
        ("ulf_E210", "ulf_E211", "ulf_economic_ease", "Hur hushållsekonomin går ihop", ("difficulty", "ease", "other_response")),
        ("ulf_F670", "ulf_E241", "ulf_paid_leisure", "Regelbunden fritidsaktivitet som kostar pengar", ("participates", "cannot_afford", "other_nonparticipation")),
    ):
        try:
            bundle = _exclusive_bundle(components, *args)
            if bundle:
                components.append(bundle)
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError("Invalid exclusive-answer bundle: " + str(error)) from error
    # Individual answer cells belong to their combined categorical field.
    components = [c for c in components if c["enabled"]]
    # Parent-before-child ordering is explicit rather than dependent on research
    # document order. All other IDs preserve their extraction order.
    components.sort(key=lambda c: bool(c.get("parent_component") or c.get("frequency_parent") or
                                      c.get("requires_nonheterosexual_response")))
    for relative, expected in hashes.items():
        if hashlib.sha256((root / relative).read_bytes()).hexdigest() != expected:
            raise ValueError("research inputs changed while registry was loading; retry a consistent snapshot")
    return {"version": VERSION, "sources": sources, "components": components, "input_hashes": hashes}


def _sex(value):
    return {"male": "Man", "female": "Kvinna", "Man": "Man", "Kvinna": "Kvinna"}.get(value)


def _age_matches(age, minimum, maximum):
    return (minimum is None or age >= minimum) and (maximum is None or age <= maximum)


def _cell_matches(cell, context):
    age = context["age"]
    if "age_min" in cell or "registered_sex" in cell:
        return (_age_matches(age, cell.get("age_min"), cell.get("age_max")) and
                (cell.get("registered_sex") is None or (_sex(cell["registered_sex"]) is not None and
                 _sex(cell["registered_sex"]) == _sex(context.get("registered_sex")))))
    if cell.get("dimension") == "age":
        value = cell["value"]
        lo, hi = (value.get("minimum"), value.get("maximum")) if isinstance(value, dict) else value
        return _age_matches(age, lo, hi)
    if cell.get("dimension") == "registered_sex":
        return _sex(cell["value"]) is not None and _sex(cell["value"]) == _sex(context.get("registered_sex"))
    # Do not silently equate survey-reported sex with current legal register sex.
    return False


def _choose_cell(c, context):
    for key in ("joint_cells", "conditional_annual_estimates", "conditional_estimates"):
        matching = [cell for cell in c.get(key, []) if _cell_matches(cell, context) and
                    not cell.get("small_cell", False)]
        if len(matching) > 1:
            raise ValueError("overlapping conditional cells")
        if matching:
            return key, matching[0]
    return None, None


def _draw(probabilities, rng):
    u = rng.random()
    if not isinstance(u, (int, float)) or not math.isfinite(u) or not 0 <= u < 1:
        raise ValueError("rng.random must produce a finite value in [0,1)")
    total = 0.0
    for value, p in probabilities.items():
        total += p
        if u < total:
            return value, u
    if abs(total - 1.0) < 1e-10:
        return next(reversed(probabilities)), u
    raise ValueError("probabilities do not sum to one")


def _conditional_frequency(parent_probs, child_probs, parent_value):
    """Maximum-entropy joint bins under child frequency <= parent frequency.

    Iterative proportional fitting preserves both categorical marginals. This
    joint coupling is a modeling assumption, not a measured relationship.
    """
    p = [parent_probs[k] for k in FREQUENCY_STATES]
    q = [child_probs[k] for k in FREQUENCY_STATES]
    if any(sum(q[:i]) > sum(p[:i]) + 1e-10 for i in range(1, 6)):
        raise ValueError("published child/parent frequency marginals violate nesting")
    matrix = [[1.0 if j >= i and p[i] and q[j] else 0.0 for j in range(5)] for i in range(5)]
    for _ in range(4000):
        for i in range(5):
            total = sum(matrix[i])
            if p[i] and not total:
                raise ValueError("infeasible nested-frequency support")
            if total:
                matrix[i] = [x * p[i] / total for x in matrix[i]]
        for j in range(5):
            total = sum(matrix[i][j] for i in range(5))
            if q[j] and not total:
                raise ValueError("infeasible nested-frequency support")
            if total:
                for i in range(5):
                    matrix[i][j] *= q[j] / total
        if max(abs(sum(matrix[i]) - p[i]) for i in range(5)) < 1e-9:
            break
    else:
        raise ValueError("nested-frequency fitting did not converge")
    index = FREQUENCY_STATES.index(parent_value)
    row = matrix[index]
    total = sum(row)
    if not total:
        raise ValueError("parent state has zero probability")
    return {k: row[j] / total for j, k in enumerate(FREQUENCY_STATES)}


def sample_components(registry, context, rng):
    """Sample eligible person components, retaining all unavailable decisions."""
    age = context.get("age")
    if isinstance(age, bool) or not isinstance(age, int) or not 0 <= age <= 125:
        raise ValueError("context age must be an integer in 0..125")
    assignments, unavailable, assumptions, sampled = [], [], [], {}
    assumptions.append("Unmeasured cross-component dependencies are independent in the proposal; active plausibility editing must audit resulting drift.")
    for c in registry["components"]:
        reason = None
        if not _age_matches(age, c.get("eligible_population", {}).get("minimum_age"),
                              c.get("eligible_population", {}).get("maximum_age")):
            reason = "outside measured age eligibility"
        elif c.get("requires_sweden_born") and context.get("base_background") not in (
                "inrikes född med två inrikes födda föräldrar", "inrikes född med en inrikes och en utrikes född förälder",
                "inrikes född med två utrikes födda föräldrar", "Sweden-born", "sweden_born") and not str(context.get("base_background", "")).startswith("inrikes född"):
            reason = "Sweden-born eligibility not established by context"
        elif c.get("requires_nonheterosexual_response") and (
                "sexual_orientation_self_description" not in sampled or
                sampled["sexual_orientation_self_description"]["value"] == "heterosexual"):
            reason = "requires an eligible non-heterosexual survey response"
        if reason:
            unavailable.append({"id": c["id"], "reason": reason, "source_ids": c.get("source_ids", [])})
            continue
        try:
            notes = list(c.get("notes", [])) + list(c.get("limitations", []))
            detail = {"kind": "categorical", "conditioning": {}, "source_locator": c.get("source_locator")}
            if c.get("parent_percent_weights"):
                probabilities = {k: _distribution(v) for k, v in c["parent_percent_weights"].items()}
                pairs = {k: _draw(v, rng) for k, v in probabilities.items()}
                value, draw = {k: v[0] for k, v in pairs.items()}, {k: v[1] for k, v in pairs.items()}
                detail.update(probabilities=probabilities, raw_percent=c["parent_percent_weights"], kind="independent_parent_marginals")
                detail["states"] = [{"mother": mother, "father": father}
                                    for mother in probabilities["mother"] for father in probabilities["father"]]
                assumptions.append(c["id"] + ": mother/father education pairing is independent, not an observed joint table.")
            else:
                if c.get("sex_percent_weights"):
                    sex = _sex(context.get("registered_sex"))
                    if sex not in c["sex_percent_weights"]:
                        raise ValueError("registered-sex conditioning value unavailable")
                    weights = copy.deepcopy(c["sex_percent_weights"][sex])
                    detail["conditioning"] = {"registered_sex": sex}
                    notes.append("Sex-conditioned adult marginal, not an age-specific identity estimate.")
                elif c.get("exact_age_sex_weights"):
                    sex = _sex(context.get("registered_sex"))
                    if age not in c["exact_age_sex_weights"] or sex not in c["exact_age_sex_weights"][age]:
                        raise ValueError("no exact measured age/registered-sex cell; interpolation disabled")
                    weights = copy.deepcopy(c["exact_age_sex_weights"][age][sex])
                    detail["conditioning"] = {"age": age, "registered_sex": sex, "born_in_sweden": True}
                else:
                    weights = copy.deepcopy(c.get("percent_weights", {}))
                if c.get("assignment_origin") == "model_prior_assignment":
                    detail["nominal_percent"] = copy.deepcopy(weights)
                    detail["source_statement"] = copy.deepcopy(c["statistic"])
                    detail["model_prior"] = copy.deepcopy(c["model_prior"])
                    detail["publication_year"] = c["publication_year"]
                    assumptions.append(c["id"] + ": " + c["model_prior"]["assumption"])
                else:
                    detail["raw_percent"] = copy.deepcopy(weights)
                key, cell = _choose_cell(c, context)
                if cell is not None:
                    detail["conditioning"] = {"cell_kind": key, "cell": copy.deepcopy(cell)}
                    if "percent_weights" in cell:
                        if cell["percent_weights"] is None:
                            raise ValueError("suppressed or unavailable joint answer cell")
                        weights = copy.deepcopy(cell["percent_weights"])
                    elif "none_in_year" in weights:
                        pct = _percent(cell["percent"])
                        annual = 100.0 - weights["none_in_year"]
                        if annual <= 0 and pct > 0:
                            raise ValueError("cannot derive participant frequency from zero national participation")
                        weights = {k: (100 - pct if k == "none_in_year" else v * pct / annual if annual else 0)
                                   for k, v in weights.items()}
                        note = "Exact conditional annual occurrence; within-participant frequency mix transported from national bins."
                        notes.append(note)
                        assumptions.append(c["id"] + ": " + note)
                    else:
                        weights = _binary(cell["percent"])
                elif c.get("requires_joint_cell"):
                    raise ValueError("no matching joint cell; marginal fallback unavailable")
                probabilities = _distribution(weights)
                detail["target_probabilities"] = copy.deepcopy(probabilities)
                if c.get("parent_component"):
                    parent = sampled.get(c["parent_component"])
                    if not parent:
                        raise ValueError("required parent component unavailable")
                    parent_p = parent["distribution"]["raw_percent"]["yes"] / 100.0
                    marginal = probabilities["yes"]
                    if marginal > parent_p + 1e-10 or parent_p <= 0:
                        raise ValueError("subtype marginal exceeds parent event probability")
                    conditional = marginal / parent_p if parent["value"] == "yes" else 0.0
                    probabilities = {"yes": conditional, "no": 1 - conditional}
                    transported_marginal = parent["distribution"]["target_probabilities"]["yes"] * marginal / parent_p
                    detail["source_marginal_probabilities"] = copy.deepcopy(detail["target_probabilities"])
                    detail["target_probabilities"] = {"yes": transported_marginal, "no": 1 - transported_marginal}
                    detail["parent_conditioning"] = {"id": parent["id"], "value": parent["value"], "derived_yes_given_parent_yes": marginal / parent_p}
                    note = "National subtype share among volunteers transported across ages; different types independent conditional on any volunteering."
                    notes.append(note)
                    assumptions.append(c["id"] + ": " + note)
                if c.get("frequency_parent"):
                    parent = sampled.get(c["frequency_parent"])
                    if not parent:
                        raise ValueError("required frequency parent unavailable")
                    probabilities = _conditional_frequency(parent["distribution"]["target_probabilities"], probabilities, parent["value"])
                    detail["parent_conditioning"] = {"id": parent["id"], "value": parent["value"], "method": "maximum_entropy_with_nested_frequency_support"}
                    assumptions.append(c["id"] + ": maximum-entropy joint under semantic subset constraint; association not directly measured.")
                detail["probabilities"] = probabilities
                value, draw = _draw(probabilities, rng)
            assignment = {"id": c["id"], "label_sv": c["label_sv"], "value": value,
                          "value_sv": {k: STATE_SV.get(v, v) for k, v in value.items()} if isinstance(value, dict) else STATE_SV.get(value, value),
                          "origin": c.get("assignment_origin", "empirical_assignment"), "source_ids": list(c["source_ids"]),
                          "unit": c["unit"], "reference_period": c.get("reference_period"),
                          "reference_year": c.get("reference_year"), "distribution": detail,
                          "draw": draw, "notes": notes, "domain": c.get("domain"),
                          "eligible_population": copy.deepcopy(c.get("eligible_population", {})),
                          "narrative_policy": (c["narrative_policy"] if c.get("assignment_origin") == "model_prior_assignment" else
                              "A measured state/frequency is an anchor, not a mandatory topic or a personality/skill/motive claim.")}
            assignments.append(assignment)
            sampled[c["id"]] = assignment
        except (ValueError, KeyError, TypeError, ZeroDivisionError) as error:
            unavailable.append({"id": c["id"], "reason": str(error), "source_ids": c.get("source_ids", [])})
    return {"assignments": assignments, "unavailable": unavailable, "assumptions": list(dict.fromkeys(assumptions))}
