"""Select original/edited candidates without losing people or concealing drift.

Controls are explicitly compiled from evidence or a declared tiny-cohort drift
experiment. Model judgments are optional utility terms, never probabilities or
hard contradictions. No inference, resampling, weighting or publication occurs.
"""
import copy
import itertools
import math
from collections import Counter

from rich_pipeline import component_constraints, digest

VERSION = "rich-candidate-selection-0.1"
PERSON_UNITS = {"person", "person_in_household", "foreign_born_person"}
CLASSIFICATIONS = {"ordinary", "unusual_credible", "very_unlikely", "incoherent"}
DEFAULT_POLICY = {
    "edit_benefit": 1.0,
    "component_change_cost": 0.1,
    "classification_bonus": {k: 0.0 for k in sorted(CLASSIFICATIONS)},
    "max_exact_combinations": 65536,
    "beam_width": 64,
    "max_expansions": 200000,
    "rare_observed_count_threshold": 2,
}


def state_key(value):
    # JSON preserves boolean vs number, and sort_keys makes typed dict states stable.
    return digest({"type": type(value).__name__, "value": value})


def same(left, right):
    return state_key(left) == state_key(right)


def assignment_map(assignments):
    if not isinstance(assignments, list):
        raise ValueError("Assignments must be a list")
    result = {}
    for assignment in assignments:
        ident = assignment.get("id")
        if not isinstance(ident, str) or ident in result or "value" not in assignment:
            raise ValueError("Missing or duplicate component IDs/values")
        result[ident] = assignment
    return result


def build_candidate_bank(sampled, candidates_by_id):
    """Adapt existing candidates.json records; never classify an LLM flag as hard."""
    ids = [r.get("id") for r in sampled]
    if not sampled or any(not isinstance(i, str) or not i for i in ids) or len(ids) != len(set(ids)):
        raise ValueError("A nonempty, unique sampled cohort is required")
    if set(candidates_by_id) != set(ids):
        raise ValueError("Every sampled ID needs exactly one original/edited candidate record")
    rows = []
    for row in sampled:
        ident = row["id"]
        record = candidates_by_id[ident]
        original, edited = record["original"], record["edited"]
        if original != row["components"]["assignments"]:
            raise ValueError(ident + ": original candidate differs from the sampled record")
        before, after = assignment_map(original), assignment_map(edited)
        if set(before) != set(after):
            raise ValueError(ident + ": editor added or dropped component IDs")
        proposal = record["proposal"]
        if proposal.get("classification") not in CLASSIFICATIONS or not isinstance(proposal.get("edits"), list):
            raise ValueError(ident + ": malformed editor proposal")
        changed = [key for key in before if not same(before[key]["value"], after[key]["value"])]
        writable = {"value", "value_sv", "origin", "source_assigned_value", "edit"}
        for key in before:
            if {k: v for k, v in before[key].items() if k not in writable} != {
                    k: v for k, v in after[key].items() if k not in writable}:
                raise ValueError(ident + ": candidate changed source metadata or probabilities")
            if key in changed and (after[key].get("origin") != "model_plausibility_edit" or
                                   not same(after[key].get("source_assigned_value"), before[key]["value"])):
                raise ValueError(ident + ": changed component lost its model-edit origin or sampled value")
        candidates = []
        for name, assignments in (("original", original), ("edited", edited)):
            # Actual logical rules are the ONLY candidate feasibility filter.
            errors = component_constraints(assignments)
            candidates.append({"name": name, "assignments": copy.deepcopy(assignments),
                               "hard_errors": errors, "hard_feasible": not errors,
                               "changed_component_ids": [] if name == "original" else changed})
        rows.append({"id": ident, "base": copy.deepcopy(row["base"]), "proposal": copy.deepcopy(proposal),
                     "candidates": candidates, "sample_sha256": digest(row)})
    bank = {"version": VERSION, "ids": ids, "people": rows,
            "constraint_code": "rich_pipeline.component_constraints",
            "note": "Model incoherent/very_unlikely classifications are fallible judgments, not hard feasibility or empirical joint probabilities."}
    bank["sha256"] = digest(bank)
    return bank


def _check_bank(bank):
    if bank.get("version") != VERSION or bank.get("sha256") != digest({k: v for k, v in bank.items() if k != "sha256"}):
        raise ValueError("Candidate bank changed after construction")
    for person in bank["people"]:
        for candidate in person["candidates"]:
            if candidate["hard_errors"] != component_constraints(candidate["assignments"]):
                raise ValueError("Component constraint implementation changed; rebuild the candidate bank")


def _number(value, label, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(label + " must be a finite number")
    if (low is not None and value < low) or (high is not None and value > high):
        raise ValueError(label + " is outside its allowed range")
    return value


def _probability(assignment, value, basis):
    distribution = assignment.get("distribution", {})
    if basis == "supported_marginal" and "target_probabilities" in distribution:
        probabilities = distribution["target_probabilities"]
        provenance = "distribution.target_probabilities (including declared transports/approximations)"
    elif "state_counts" in distribution:
        denominator = _number(distribution["denominator"], "source cell denominator", low=0)
        if not denominator:
            raise ValueError("Zero source-cell denominator")
        values = distribution["state_counts"]
        probabilities = [(r["value"], _number(r["count"], "source cell count", low=0) / denominator) for r in values]
        provenance = "source state_counts / denominator for the original fixed conditioning cell"
    elif basis == "realized_proposal" and "probabilities" in distribution:
        probabilities = distribution["probabilities"]
        provenance = "realized proposal probabilities; may include heuristic latent/dependency conditioning"
    elif basis == "supported_marginal" and "probabilities" in distribution and not any(
            k in distribution for k in ("parent_conditioning", "resource_conditioning", "kind")):
        probabilities = distribution["probabilities"]
        provenance = "unmodified source probabilities"
    else:
        raise ValueError("No explicit supported marginal; conditional/model-derived targets require an explicit realized_proposal experiment")
    values = list(probabilities.items()) if isinstance(probabilities, dict) else probabilities
    if any(isinstance(p, dict) for _, p in values):
        raise ValueError("Nested probability products are not an observed joint control")
    for _, probability in values:
        _number(probability, "probability", low=0, high=1)
    if abs(sum(p for _, p in values) - 1) > 1e-8:
        raise ValueError("Target probabilities do not sum to one")
    matching = [p for state, p in values if same(state, value)]
    if not matching:
        raise ValueError("Requested state is absent from explicit target support")
    return sum(matching), provenance


def build_controls(bank, specifications, registry):
    """Compile person-state controls with evidence, eligibility and integer policy.

    Specs: {id, component_id, value, scope_ids? or base_equals?,
            target: {kind, ...}, provenance?}.
    target kinds: preserve_original, expected_marginal, count_band, rate_band.
    No control is auto-added for every registry topic. Unusable requests remain
    visible in unavailable; they never silently become zero-rate controls.
    """
    _check_bank(bank)
    ids = bank["ids"]
    people = {p["id"]: p for p in bank["people"]}
    originals = {i: assignment_map(people[i]["candidates"][0]["assignments"]) for i in ids}
    controls, unavailable, used = [], [], set()
    for spec in specifications:
        ident, component = spec["id"], spec["component_id"]
        if not isinstance(ident, str) or ident in used:
            raise ValueError("Control IDs must be unique strings")
        used.add(ident)
        if "value" not in spec or not isinstance(spec.get("target"), dict):
            raise ValueError("Each control requires an explicit typed state and target")
        selected_ids = spec.get("scope_ids", ids)
        if len(selected_ids) != len(set(selected_ids)) or not set(selected_ids) <= set(ids):
            raise ValueError("Control scope contains duplicate or foreign person IDs")
        selected_set = set(selected_ids)
        base_equals = spec.get("base_equals", {})
        if not isinstance(base_equals, dict):
            raise ValueError("base_equals must declare fixed sampled base fields")
        eligible = [i for i in ids if i in selected_set and component in originals[i] and
                    all(k in people[i]["base"] and same(people[i]["base"][k], v) for k, v in base_equals.items())]
        observations = [originals[i][component] for i in eligible]
        units = {a.get("unit") for a in observations}
        if not eligible or len(units) != 1 or not units <= PERSON_UNITS:
            unavailable.append({"id": ident, "specification": copy.deepcopy(spec),
                                "reason": "No eligible person-state observations, inconsistent units, or household/object rates cannot be applied as person counts",
                                "eligible_ids": eligible, "units": sorted(str(u) for u in units)})
            continue
        source_ids = sorted({s for a in observations for s in a.get("source_ids", [])})
        if not source_ids or not set(source_ids) <= set(registry["sources"]):
            unavailable.append({"id": ident, "specification": copy.deepcopy(spec), "reason": "Missing/unresolved assignment source IDs"})
            continue
        target = spec["target"]
        kind, n = target.get("kind"), len(eligible)
        original_count = sum(same(a["value"], spec["value"]) for a in observations)
        derivation = {"kind": kind}
        sampling = {"included_in_bounds": False, "status": "not_requested"}
        measurement = {"included_in_bounds": False, "status": "not_supplied",
                       "note": "Missing measurement uncertainty is unknown, not zero. A control band is not a confidence statement about Sweden."}
        if kind == "preserve_original":
            low = high = original_count
            integer_policy = "strict"
            derivation.update(expected_count=original_count, purpose="tiny_cohort_editor_drift_experiment",
                              note="Preserves this sampled count only; not evidence that it equals Swedish prevalence.")
        elif kind == "expected_marginal":
            basis = target.get("probability_basis", "supported_marginal")
            if basis not in {"supported_marginal", "realized_proposal"}:
                raise ValueError("Unknown probability basis")
            try:
                extracted = [_probability(a, spec["value"], basis) for a in observations]
            except ValueError as error:
                unavailable.append({"id": ident, "specification": copy.deepcopy(spec), "reason": str(error)})
                continue
            probabilities = [p for p, _ in extracted]
            expected = sum(probabilities)
            variance = sum(p * (1 - p) for p in probabilities)
            sd_multiplier = _number(target.get("sampling_sd", 2.0), "sampling_sd", low=0)
            slack = _number(target.get("min_count_slack", 0.0), "min_count_slack", low=0)
            tolerance = max(slack, sd_multiplier * math.sqrt(variance))
            sampling = {"included_in_bounds": True, "status": "conditional_fixed_parameter_sampling_band",
                        "variance": variance, "sd_multiplier": sd_multiplier, "min_count_slack": slack,
                        "tolerance_count": tolerance,
                        "note": "Engineering Monte Carlo tolerance for independent people before selection, conditional on these point estimates; not measurement uncertainty or simultaneous coverage."}
            mean_low = mean_high = expected
            intervals = target.get("measurement_probability_intervals")
            if intervals is not None:
                if not isinstance(intervals, dict) or not set(intervals) <= set(eligible):
                    raise ValueError("Measurement intervals must name eligible IDs")
                for pair in intervals.values():
                    if not isinstance(pair, list) or len(pair) != 2:
                        raise ValueError("Measurement interval must be [lower, upper]")
                    _number(pair[0], "measurement lower", low=0, high=1)
                    _number(pair[1], "measurement upper", low=0, high=1)
                    if pair[0] > pair[1]:
                        raise ValueError("Reversed measurement interval")
                missing = sorted(set(eligible) - set(intervals))
                if not missing:
                    mean_low, mean_high = sum(v[0] for v in intervals.values()), sum(v[1] for v in intervals.values())
                measurement = {"included_in_bounds": not missing, "status": "complete_supplied_envelope" if not missing else "partial_not_applied",
                               "probability_intervals": copy.deepcopy(intervals), "missing_ids": missing,
                               "provenance": copy.deepcopy(target.get("measurement_provenance")),
                               "note": "An envelope of supplied source bounds, not a newly derived simultaneous confidence interval. Missing intervals are not treated as zero uncertainty."}
                if intervals and not target.get("measurement_provenance"):
                    raise ValueError("Supplied measurement intervals require their own provenance")
            low, high = max(0, mean_low - tolerance), min(n, mean_high + tolerance)
            integer_policy = target.get("integer_policy", "outward")
            derivation.update(expected_count=expected, probability_basis=basis,
                              person_probabilities=dict(zip(eligible, probabilities)),
                              probability_provenance=sorted({origin for _, origin in extracted}))
        elif kind in {"count_band", "rate_band"}:
            provenance = spec.get("provenance", {})
            if (not isinstance(provenance.get("description"), str) or not provenance["description"].strip() or
                    not provenance.get("source_ids") or not set(provenance["source_ids"]) <= set(registry["sources"]) or
                    provenance.get("unit") != next(iter(units)) or not provenance.get("reference_period")):
                raise ValueError("Explicit count/rate bands require matching unit, period, description and known source IDs")
            low = _number(target["lower"], "target lower", low=0, high=1 if kind == "rate_band" else n)
            high = _number(target["upper"], "target upper", low=0, high=1 if kind == "rate_band" else n)
            if low > high:
                raise ValueError("Reversed target band")
            if kind == "rate_band":
                low, high = low * n, high * n
            elif type(target["lower"]) is not int or type(target["upper"]) is not int:
                raise ValueError("Count bands require integer counts")
            integer_policy = target.get("integer_policy", "strict")
            derivation.update(provenance=copy.deepcopy(provenance), note="Caller-supplied sourced control; exporter does not infer its denominator or verify the publication automatically.")
            source_ids = sorted(set(source_ids) | set(provenance["source_ids"]))
            measurement = {"included_in_bounds": kind == "rate_band", "status": target.get("uncertainty_status", "unspecified"),
                           "note": "These supplied bounds retain their declared interpretation; unspecified is not zero uncertainty."}
        else:
            raise ValueError("Unknown control target kind")
        if integer_policy not in {"strict", "outward"}:
            raise ValueError("integer_policy must be strict or outward")
        lower = math.ceil(low - 1e-12) if integer_policy == "strict" else math.floor(low + 1e-12)
        upper = math.floor(high + 1e-12) if integer_policy == "strict" else math.ceil(high - 1e-12)
        lower, upper = max(0, lower), min(n, upper)
        controls.append({"id": ident, "component_id": component, "value": copy.deepcopy(spec["value"]),
                         "eligible_ids": eligible, "eligible_n": n, "unit": next(iter(units)),
                         "lower": lower, "upper": upper, "integer_feasible": lower <= upper,
                         "raw_count_bounds": [low, high], "integer_policy": integer_policy,
                         "rounding_adjustment": [lower - low, upper - high], "derivation": derivation,
                         "sampling_tolerance": sampling, "measurement_uncertainty": measurement,
                         "source_ids": source_ids, "sources": {s: copy.deepcopy(registry["sources"][s]) for s in source_ids},
                         "reference_periods": sorted({str(a.get("reference_period")) for a in observations}),
                         "assignment_target_sha256": digest(observations), "original_count": original_count,
                         "scope": {"requested_ids": selected_ids, "base_equals": base_equals}})
    result = {"version": VERSION, "bank_sha256": bank["sha256"], "registry_sha256": digest(registry),
              "controls": controls, "unavailable": unavailable,
              "note": "Only explicitly requested controls are used. Household/object measurements require their own unit-aware calibration."}
    result["sha256"] = digest(result)
    return result


def _policy(custom):
    result = copy.deepcopy(DEFAULT_POLICY)
    if custom:
        if not set(custom) <= set(result):
            raise ValueError("Unknown selection policy key")
        result.update(copy.deepcopy(custom))
    for key in ("edit_benefit", "component_change_cost"):
        _number(result[key], key, low=0)
    bonuses = result["classification_bonus"]
    if not isinstance(bonuses, dict) or not set(bonuses) <= CLASSIFICATIONS:
        raise ValueError("Invalid classification bonus")
    result["classification_bonus"] = {k: _number(bonuses.get(k, 0), "classification bonus", low=0) for k in sorted(CLASSIFICATIONS)}
    for key in ("max_exact_combinations", "beam_width", "max_expansions", "rare_observed_count_threshold"):
        if type(result[key]) is not int or result[key] < 1:
            raise ValueError(key + " must be a positive integer")
    return result


def _utility(person, candidate, policy):
    edits = len(candidate["changed_component_ids"])
    bonus = policy["classification_bonus"][person["proposal"]["classification"]] if edits else 0.0
    benefit = policy["edit_benefit"] if edits else 0.0
    cost = edits * policy["component_change_cost"]
    return {"edit_benefit": benefit, "classification_bonus": bonus, "component_change_cost": cost,
            "total": benefit + bonus - cost,
            "interpretation": "Engineering preference for proposed useful minimal edits; not a measured likelihood or probability."}


def _counts(people, choices):
    counts, values, members = Counter(), {}, {}
    for person, choice in zip(people, choices):
        if choice is None:
            continue
        for assignment in person["candidates"][choice]["assignments"]:
            key = assignment["id"] + ":" + state_key(assignment["value"])
            counts[key] += 1
            values[key] = {"component_id": assignment["id"], "value": copy.deepcopy(assignment["value"])}
            members.setdefault(key, []).append(person["id"])
    return counts, values, members


def _violation(counts, controls):
    # Counts remain unweighted. This distance only ranks diagnostic infeasible plans.
    return sum(max(c["lower"] - n, n - c["upper"], 0) for n, c in zip(counts, controls))


def _report(bank, control_set, policy, choices, search, vectors, utilities):
    people, controls = bank["people"], control_set["controls"]
    before, before_values, before_members = _counts(people, [0] * len(people))
    edited, edit_values, _ = _counts(people, [1] * len(people))
    selected, selected_values, selected_members = _counts(people, choices)
    values = {**before_values, **edit_values, **selected_values}
    count_rows = [{**values[k], "original": before[k], "editor": edited[k], "selected": selected[k]}
                  for k in sorted(values)]
    totals = [sum(vectors[i][choice][j] for i, choice in enumerate(choices) if choice is not None) for j in range(len(controls))]
    complete = all(c is not None for c in choices)
    control_report = []
    for j, control in enumerate(controls):
        original = sum(vectors[i][0][j] for i in range(len(people)))
        editor = sum(vectors[i][1][j] for i in range(len(people)))
        control_report.append({**copy.deepcopy(control), "original_count": original, "editor_count": editor,
                               "selected_count": totals[j], "selection_complete": complete,
                               "within_bounds": complete and control["lower"] <= totals[j] <= control["upper"]})
    feasible = complete and all(c["within_bounds"] for c in control_report)
    if not complete:
        status = "hard_infeasible_candidate_bank"
    elif feasible:
        status = "feasible" if not control_set["unavailable"] else "feasible_available_controls_with_gaps"
    elif search["exhaustive"] or search.get("range_proves_infeasible"):
        status = "control_infeasible_candidate_bank"
    else:
        status = "no_feasible_selection_found_within_search_budget"
    selection, unusual = [], []
    for index, (person, choice) in enumerate(zip(people, choices)):
        alternative_errors = person["candidates"][1]["hard_errors"]
        if choice is None:
            reason = "Neither candidate satisfies the actual component constraints; preserve this ID and obtain a new candidate."
            basis, counterfactual = "hard_constraints", None
        else:
            other = 1 - choice
            candidate = person["candidates"][choice]
            changed_totals = [n - vectors[index][choice][j] + vectors[index][other][j] for j, n in enumerate(totals)]
            counterfactual = {"candidate": person["candidates"][other]["name"],
                              "hard_errors": person["candidates"][other]["hard_errors"],
                              "violated_controls_with_other_people_fixed": [c["id"] for c, n in zip(controls, changed_totals)
                                                                           if not c["lower"] <= n <= c["upper"]],
                              "utility_difference": utilities[index][other]["total"] - utilities[index][choice]["total"]}
            if choice == 1:
                basis = "useful_edit_preference_with_supported_controls" if feasible else "diagnostic_best_available"
                reason = "Selected the proposed edit under the declared minimal-edit utility." if candidate["changed_component_ids"] else "Equivalent values; no component edit was accepted."
            elif alternative_errors:
                basis, reason = "hard_constraints", "Edited candidate violates actual component constraints."
            elif counterfactual["violated_controls_with_other_people_fixed"]:
                basis, reason = "cohort_controls", "Changing this person alone to the edited candidate would violate the listed controls."
            else:
                basis, reason = "declared_utility_or_bounded_search", "Original candidate was preferred by the declared utility/tie rule or retained by bounded search; this is not evidence that the model edit is empirically impossible."
        selection.append({"id": person["id"], "candidate": None if choice is None else person["candidates"][choice]["name"],
                          "assignments": None if choice is None else copy.deepcopy(person["candidates"][choice]["assignments"]),
                          "status": "unresolved" if choice is None else ("selected" if feasible else "diagnostic_only"),
                          "reason": reason, "reason_basis": basis, "counterfactual": counterfactual,
                          "model_classification": person["proposal"]["classification"], "model_reason": person["proposal"].get("reason"),
                          "candidate_assessment": [{"candidate": c["name"], "hard_errors": c["hard_errors"],
                                                    "changed_component_ids": c["changed_component_ids"], "utility": utilities[index][i]}
                                                   for i, c in enumerate(person["candidates"])]})
        original_map = assignment_map(person["candidates"][0]["assignments"])
        selected_map = assignment_map(person["candidates"][choice]["assignments"]) if choice is not None else {}
        for claim in person["proposal"].get("retained_unusual", []):
            known = [key for key in claim.get("ids", []) if key in original_map]
            unusual.append({"id": person["id"], "component_ids": known,
                            "unknown_referenced_ids": [key for key in claim.get("ids", []) if key not in original_map],
                            "model_reason": claim.get("reason"), "retained_in_selection": bool(known) and all(
                                key in selected_map and same(original_map[key]["value"], selected_map[key]["value"]) for key in known),
                            "interpretation": "The model called this combination unusual; no empirical rarity probability is asserted."})
    rare = [{**before_values[k], "original_count": n, "editor_count": edited[k], "selected_count": selected[k],
             "original_ids": before_members[k], "selected_ids": selected_members.get(k, []),
             "erased_from_selected_cohort": selected[k] == 0}
            for k, n in sorted(before.items()) if n <= policy["rare_observed_count_threshold"]]
    changed_people = sum(choice == 1 and bool(p["candidates"][1]["changed_component_ids"]) for p, choice in zip(people, choices))
    warnings = []
    if not controls:
        warnings.append("No usable statistical/drift controls were applied; candidate feasibility is not cohort alignment.")
    if not changed_people and any(p["candidates"][1]["hard_feasible"] and p["candidates"][1]["changed_component_ids"] for p in people):
        warnings.append("No proposed component edits were retained. Inspect per-person counterfactuals; green controls alone do not establish useful editing.")
    if any(r["erased_from_selected_cohort"] for r in rare):
        warnings.append("Some low-count original states disappeared. Inspect low_count_original_states; this is not concealed by weighting or aggregate fit.")
    result = {"version": VERSION, "status": status, "selection": selection, "ids": list(bank["ids"]),
              "dropped_records": 0, "bank_sha256": bank["sha256"], "controls_sha256": control_set["sha256"],
              "policy": policy, "search": search, "control_report": control_report,
              "unavailable_controls": copy.deepcopy(control_set["unavailable"]), "unweighted_component_counts": count_rows,
              "model_reported_unusual_cases": unusual, "low_count_original_states": rare,
              "low_count_definition": "Observed original cohort count at or below the configured diagnostic threshold; not a claim of population rarity.",
              "rare_state_erasures": sum(x["erased_from_selected_cohort"] for x in rare),
              "changed_people": changed_people, "warnings": warnings, "control_count": len(controls),
              "alignment_tested": bool(controls),
              "control_feasible": feasible, "all_requested_controls_available": not control_set["unavailable"],
              "population_certified": False, "weights_applied": False,
              "limits": ["Selection only chooses among the supplied candidates; it cannot repair missing alternatives.",
                         "Matching supported controls does not establish unmeasured joint distributions or Swedish prevalence.",
                         "Per-person gains are model/editor preferences, not calibrated probability improvements.",
                         "A zero-edit outcome, unavailable controls, rare-state erasures and diagnostic infeasible plans remain visible."]}
    result["sha256"] = digest(result)
    return result


def select_candidates(bank, control_set, policy=None):
    """Exact small-cohort choice; deterministic bounded beam search otherwise."""
    _check_bank(bank)
    if (control_set.get("bank_sha256") != bank["sha256"] or
            control_set.get("sha256") != digest({k: v for k, v in control_set.items() if k != "sha256"})):
        raise ValueError("Controls changed or belong to a different candidate bank")
    policy = _policy(policy)
    people, controls = bank["people"], control_set["controls"]
    scope = [set(c["eligible_ids"]) for c in controls]
    vectors, utilities, options = [], [], []
    combinations = 1
    for person in people:
        person_vectors = []
        for candidate in person["candidates"]:
            by_id = assignment_map(candidate["assignments"])
            person_vectors.append(tuple(int(person["id"] in scope[j] and c["component_id"] in by_id and
                                            same(by_id[c["component_id"]]["value"], c["value"])) for j, c in enumerate(controls)))
        vectors.append(person_vectors)
        utilities.append([_utility(person, c, policy) for c in person["candidates"]])
        options.append([i for i, c in enumerate(person["candidates"]) if c["hard_feasible"]])
        if combinations <= policy["max_exact_combinations"]:
            combinations *= len(options[-1])
    if any(not choices for choices in options):
        choices = [max(o, key=lambda k: (utilities[i][k]["total"], -k)) if o else None for i, o in enumerate(options)]
        return _report(bank, control_set, policy, choices, {"method": "hard_feasibility_check", "exhaustive": True,
                       "optimality_proven": False, "unresolved_ids": [people[i]["id"] for i, o in enumerate(options) if not o]},
                       vectors, utilities)
    minimum = [sum(min(vectors[i][k][j] for k in o) for i, o in enumerate(options)) for j in range(len(controls))]
    maximum = [sum(max(vectors[i][k][j] for k in o) for i, o in enumerate(options)) for j in range(len(controls))]
    range_failures = [{"id": c["id"], "available_count_range": [lo, hi], "required_count_range": [c["lower"], c["upper"]]}
                      for c, lo, hi in zip(controls, minimum, maximum) if lo > c["upper"] or hi < c["lower"] or not c["integer_feasible"]]

    def evaluate(choices):
        counts = tuple(sum(vectors[i][k][j] for i, k in enumerate(choices)) for j in range(len(controls)))
        utility = sum(utilities[i][k]["total"] for i, k in enumerate(choices))
        return (_violation(counts, controls), -utility, choices)

    if combinations <= policy["max_exact_combinations"]:
        choices = min(itertools.product(*options), key=evaluate)
        search = {"method": "exact_enumeration", "exhaustive": True, "evaluated_complete_selections": combinations,
                  "optimality_proven": True, "range_proves_infeasible": bool(range_failures), "range_failures": range_failures}
    else:
        # No full vectors of person weights, hidden resampling or stochastic restart.
        # A node is (choice prefix, counts, utility); suffix reachability is shared.
        beam = [((), (0,) * len(controls), 0.0)]
        remaining_low, remaining_high = minimum[:], maximum[:]
        expansions, pruned, fallback_from = 0, 0, None
        for i, person in enumerate(people):
            for j in range(len(controls)):
                remaining_low[j] -= min(vectors[i][k][j] for k in options[i])
                remaining_high[j] -= max(vectors[i][k][j] for k in options[i])
            nodes = []
            if fallback_from is None and expansions + len(beam) * len(options[i]) > policy["max_expansions"]:
                fallback_from = i
                # Keep the best current prefix, then finish deterministically.
                beam = beam[:1]
            for prefix, counts, utility in beam:
                for k in options[i]:
                    new_counts = tuple(n + v for n, v in zip(counts, vectors[i][k]))
                    score = sum(max(c["lower"] - (n + hi), (n + lo) - c["upper"], 0)
                                for c, n, lo, hi in zip(controls, new_counts, remaining_low, remaining_high))
                    new_utility = utility + utilities[i][k]["total"]
                    nodes.append((score, -new_utility, prefix + (k,), new_counts, new_utility))
                    expansions += 1
            nodes.sort(key=lambda node: node[:3])
            width = 1 if fallback_from is not None else policy["beam_width"]
            pruned += max(0, len(nodes) - width)
            beam = [(node[2], node[3], node[4]) for node in nodes[:width]]
        choices = min((node[0] for node in beam), key=evaluate)
        search = {"method": "bounded_beam_with_greedy_completion", "exhaustive": False, "optimality_proven": False,
                  "beam_width": policy["beam_width"], "expansions": expansions, "discarded_prefixes": pruned,
                  "branching_budget": policy["max_expansions"], "greedy_completion_from_index": fallback_from,
                  "note": "Budget bounds branching work, followed by at most two candidate checks per remaining person. A missed feasible solution is not proof of joint infeasibility.",
                  "range_proves_infeasible": bool(range_failures), "range_failures": range_failures}
    return _report(bank, control_set, policy, list(choices), search, vectors, utilities)
