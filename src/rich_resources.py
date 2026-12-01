"""Experimental resource dependence with unchanged eligible item marginals.

SCB income-group response profiles supply the shape of a latent mixture, not
measured inter-item correlations or assigned personal income. Raking each item
to its already selected age/sex marginal preserves those margins exactly in
expectation. Outcomes remain independent *within* each latent class, allowing
mixed situations and subjective ease alongside some material constraints.
"""

import copy
import hashlib
import json
import math
import random
from pathlib import Path


VERSION = "rich-resources-0.1.0"
ROOT = Path(__file__).resolve().parents[1]
PREFIX = "research/rich_personas/everyday/"
FILES = (
    PREFIX + "dependency_evidence.json", PREFIX + "sources.json",
    PREFIX + "raw/scb_economy_expanded.json", PREFIX + "raw/scb_leisure_expanded.json",
)
QUINTILES = ("DKV1", "DKV2", "DKV3", "DKV4", "DKV5")
CORE_ADVERSE = tuple("ulf_" + k for k in (
    "E212", "E213", "E214", "E215", "E216", "E217", "E218", "E219",
    "E220", "E222", "E223", "E224", "E640"))
BUNDLES = {
    "ulf_economic_ease": {"difficulty": "ulf_E210", "ease": "ulf_E211", "other_response": None},
    "ulf_paid_leisure": {"cannot_afford": "ulf_E241", "participates": "ulf_F670", "other_nonparticipation": None},
}
ADVERSE_STATE = {**dict.fromkeys(CORE_ADVERSE, "yes"),
                 "ulf_economic_ease": "difficulty", "ulf_paid_leisure": "cannot_afford"}
ASSUMPTIONS = [
    "Dependence is model-informed, not an observed correlation matrix or a population certification.",
    "Five equally weighted latent classes use the shapes of published income-quintile responses; class membership is not assigned personal income or an empirical age-specific quintile distribution.",
    "All-sex income-profile shapes are transported to the eligible age/sex item marginals by raking; the full age-by-sex-by-income joint is unobserved.",
    "Items are independent within latent class. Residual dependence beyond these profiles is unmodeled; mixed cases remain possible.",
    "Household conditional views are retained for inspection, not multiplied into age/sex probabilities; their child/partner definitions differ from register household construction.",
    "Source point estimates are used. Association-strength sensitivity is not survey confidence-interval propagation.",
    "Subjective economic ease with a specific affordability constraint is not a structural contradiction.",
]


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def _finite(value, low=0.0, high=1.0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("Expected a finite numeric probability or parameter")
    if not low <= value <= high:
        raise ValueError("Probability or parameter outside allowed range")
    return float(value)


def _probabilities(value):
    if not isinstance(value, dict) or not value:
        raise ValueError("Missing categorical probabilities")
    p = {state: _finite(prob) for state, prob in value.items()}
    if abs(sum(p.values()) - 1) > 1e-9:
        raise ValueError("Probabilities do not sum to one")
    return p


def _uniform(rng):
    value = _finite(rng.random())
    if value == 1:
        raise ValueError("rng.random() must be below one")
    return value


def _draw(p, uniform):
    cumulative = 0.0
    for state, probability in p.items():
        cumulative += probability
        if uniform < cumulative:
            return state
    if abs(cumulative - 1) < 1e-9:
        return next(state for state in reversed(p) if p[state] > 0)
    raise ValueError("Invalid categorical draw")


def _raw_index(document):
    index = {}
    for row in document["data"]:
        key = tuple(row["key"])
        if key in index:
            raise ValueError("Duplicate SCB raw cell")
        values = [None if v in (None, "..", ".", "") else _finite(float(v), high=100)
                  for v in row["values"]]
        index[key] = values
    return index


def load_resource_model(root=None, association_strength=1.0, profile_floor=1e-6):
    """Load and reconcile source profiles; parameters and hashes are serializable.

    Strength 0 is independence, 1 preserves published between-profile odds
    ratios before marginal raking, and other strengths are explicit sensitivity
    settings. None is an estimated inter-item correlation.
    """
    strength = _finite(association_strength, high=3)
    floor = _finite(profile_floor, high=.01)
    if floor <= 0:
        raise ValueError("profile_floor must be positive; printed zeros are not structural zeros")
    root = Path(root) if root is not None else ROOT
    data, hashes = {}, {}
    for relative in FILES:
        raw = (root / relative).read_bytes()
        data[relative] = json.loads(raw)
        hashes[relative] = hashlib.sha256(raw).hexdigest()
    evidence, source_document, economy, leisure = (data[f] for f in FILES)
    sources = {s["id"]: s for s in source_document["sources"]
               if s["id"] in {"scb_economy_expanded", "scb_leisure_expanded"}}
    for sid, relative in (("scb_economy_expanded", FILES[2]), ("scb_leisure_expanded", FILES[3])):
        if sid not in sources or sources[sid].get("sha256") != hashes[relative]:
            raise ValueError("SCB cache hash does not match source catalogue: " + sid)
    indices = {"scb_economy_expanded": _raw_index(economy), "scb_leisure_expanded": _raw_index(leisure)}
    profiles, household, seen = {}, [], set()
    for cell in evidence["cells"]:
        key = tuple(cell["source_keys"])
        numeric = indices[evidence["source_id"]].get(key)
        if numeric is None or numeric[0] != cell["percent"] or numeric[1] != cell["margin_percent_points"]:
            raise ValueError("Dependency extraction disagrees with raw SCB cell: " + str(key))
        if cell["dimension"] == "household_type":
            household.append(copy.deepcopy(cell))
        elif cell["dimension"] == "equivalised_disposable_income_quintile":
            ident, group = cell["component_id"], cell["value"]
            if group not in QUINTILES or (ident, group) in seen:
                raise ValueError("Invalid or duplicated income profile cell")
            seen.add((ident, group))
            profiles.setdefault(ident, {})[group] = copy.deepcopy(cell)
    # This observed positive leisure answer lives in the separate leisure table;
    # do not infer it merely from the affordability answer's complement.
    profiles["ulf_F670"] = {}
    for group in QUINTILES:
        key = ("F670", group, "00", "2025-2025")
        values = indices["scb_leisure_expanded"].get(key)
        if values is None:
            raise ValueError("Missing paid-leisure income cell")
        profiles["ulf_F670"][group] = {"component_id": "ulf_F670", "value": group,
            "percent": values[0], "margin_percent_points": values[1], "source_keys": list(key),
            "source_id": "scb_leisure_expanded"}
    expected = set(CORE_ADVERSE) | {"ulf_E210", "ulf_E211", "ulf_E241", "ulf_F670"}
    if not expected <= set(profiles):
        raise ValueError("Missing expected resource indicator")
    for ident in expected:
        if set(profiles[ident]) != set(QUINTILES):
            raise ValueError("Incomplete five-group profile for " + ident)
        for cell in profiles[ident].values():
            _finite(cell["percent"], high=100)  # suppression cannot silently become zero
    category_profiles = {}
    for ident in CORE_ADVERSE:
        category_profiles[ident] = [
            {"yes": profiles[ident][q]["percent"] / 100,
             "no": 1 - profiles[ident][q]["percent"] / 100} for q in QUINTILES]
    for ident, states in BUNDLES.items():
        rows = []
        for group in QUINTILES:
            p = {state: profiles[source][group]["percent"] / 100
                 for state, source in states.items() if source}
            residual = next(state for state, source in states.items() if source is None)
            p[residual] = 1 - sum(p.values())
            rows.append(_probabilities(p))
        category_profiles[ident] = rows
    model = {"version": VERSION, "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             "parameters": {"association_strength": strength,
             "profile_floor": floor, "latent_class_weights": [.2] * 5,
             "method": "income_profile_shape_mixture_with_item_margin_raking"},
             "sources": sources, "input_hashes": hashes, "source_profiles": profiles,
             "category_profiles": category_profiles, "household_evidence_not_applied": household,
             "source_definitions": {k: evidence[k] for k in ("income_definition", "household_definition", "limitation")},
             "assumptions": list(ASSUMPTIONS)}
    for relative, expected_hash in hashes.items():
        if hashlib.sha256((root / relative).read_bytes()).hexdigest() != expected_hash:
            raise ValueError("Resource evidence changed during loading")
    model["sha256"] = _digest(model)
    return model


def fit_profile_marginal(profiles, target, weights, strength, floor=1e-6):
    """Return class-conditional probabilities with the target mixture margin.

    Raking changes item intercepts, preserving between-class categorical odds
    ratios of the powered source kernel. The row weights are a model parameter.
    """
    target = _probabilities(target)
    strength = _finite(strength, high=3)
    floor = _finite(floor, high=.01)
    if floor <= 0 or len(profiles) != len(weights) or not profiles:
        raise ValueError("Invalid profile dimensions or floor")
    weights = [_finite(w) for w in weights]
    if min(weights) <= 0 or abs(sum(weights) - 1) > 1e-9:
        raise ValueError("Latent class weights must be positive and sum to one")
    states = list(target)
    rows = []
    for source in profiles:
        source = _probabilities(source)
        if set(source) != set(states):
            raise ValueError("Source/target categorical states differ")
        row = {s: max(floor, source[s]) ** strength if target[s] else 0.0 for s in states}
        total = sum(row.values())
        rows.append({s: row[s] / total for s in states})
    for _ in range(10000):
        margin = {s: sum(w * row[s] for w, row in zip(weights, rows)) for s in states}
        if max(abs(margin[s] - target[s]) for s in states) < 1e-12:
            return rows
        for i, row in enumerate(rows):
            updated = {s: row[s] * target[s] / margin[s] if target[s] else 0.0 for s in states}
            total = sum(updated.values())
            rows[i] = {s: updated[s] / total for s in states}
    raise ValueError("Resource-profile raking did not converge")


def prepare_resources(assignments, model, context=None, *, copy_assignments=True):
    """Fit once to an eligible assignment set; reusable for deterministic draws.

    Call before LLM edits. Input sampling already establishes eligibility; this
    function adds no components, people, diagnoses, income or household facts.
    """
    if model.get("sha256") != _digest({k: v for k, v in model.items() if k != "sha256"}):
        raise ValueError("Resource model changed without a new hash")
    parameters = model["parameters"]
    fitted, targets, ids = {}, {}, set()
    for a in assignments:
        ident = a["id"]
        if ident in ids:
            raise ValueError("Duplicate assignment ID")
        ids.add(ident)
        if ident not in model["category_profiles"]:
            continue
        if a.get("unit") != "person":
            raise ValueError("Resource adapter requires person-measured assignments")
        if a.get("origin") == "model_plausibility_edit":
            raise ValueError("Resource coupling must precede plausibility edits")
        if a.get("resource_sampling"):
            raise ValueError("Resource coupling has already been applied")
        distribution = a["distribution"]
        target = _probabilities(distribution.get("target_probabilities", distribution.get("probabilities")))
        fitted[ident] = fit_profile_marginal(model["category_profiles"][ident], target,
            parameters["latent_class_weights"], parameters["association_strength"], parameters["profile_floor"])
        targets[ident] = target
    return {"version": VERSION, "model_sha256": model["sha256"], "parameters": copy.deepcopy(parameters),
            "assignments": copy.deepcopy(assignments) if copy_assignments else assignments, "fitted": fitted, "targets": targets,
            "context": copy.deepcopy(context or {}), "input_hashes": copy.deepcopy(model["input_hashes"]),
            "assumptions": copy.deepcopy(model["assumptions"])}


def _sample_values(prepared, rng):
    weights = prepared["parameters"]["latent_class_weights"]
    class_draw = _uniform(rng)
    latent = _draw(dict(enumerate(weights)), class_draw)
    draws, values = {}, {}
    for ident, rows in prepared["fitted"].items():
        draws[ident] = _uniform(rng)
        values[ident] = _draw(rows[latent], draws[ident])
    return latent, class_draw, values, draws


def sample_resources(prepared, rng, *, copy_assignments=True):
    """Return copied assignments and a complete, explicitly heuristic receipt."""
    from rich_components import STATE_SV
    assignments = copy.deepcopy(prepared["assignments"]) if copy_assignments else prepared["assignments"]
    if not prepared["fitted"]:
        return {"assignments": assignments, "unavailable": [], "assumptions": [],
                "resource_receipt": {"applied": False, "reason": "No eligible resource measurements"}}
    latent, class_draw, values, draws = _sample_values(prepared, rng)
    for a in assignments:
        ident = a["id"]
        if ident not in values:
            continue
        a["resource_sampling"] = {
            "version": VERSION, "model_sha256": prepared["model_sha256"],
            "joint_origin": "model_informed_dependency", "pre_coupling_value": a["value"],
            "pre_coupling_draw": copy.deepcopy(a.get("draw")), "latent_class_index": latent,
            "association_strength": prepared["parameters"]["association_strength"]}
        a["value"], a["draw"] = values[ident], draws[ident]
        a["value_sv"] = STATE_SV.get(a["value"], a["value"])
        a["distribution"]["target_probabilities"] = copy.deepcopy(prepared["targets"][ident])
        a["distribution"]["probabilities"] = copy.deepcopy(prepared["fitted"][ident][latent])
        a["distribution"]["resource_conditioning"] = {
            "kind": "latent_profile_not_person_income", "latent_class_index": latent,
            "model_sha256": prepared["model_sha256"]}
        a.setdefault("notes", []).append(
            "Resource dependence is model-informed using SCB income-profile shapes; eligible item margins are preserved. Latent class is not personal income. Ease plus a particular constraint remains possible.")
    return {"assignments": assignments, "unavailable": [], "assumptions": list(prepared["assumptions"]),
            "resource_receipt": {"applied": True, "version": VERSION, "model_sha256": prepared["model_sha256"],
                "parameters": copy.deepcopy(prepared["parameters"]), "input_hashes": copy.deepcopy(prepared["input_hashes"]),
                "latent_class_index": latent, "class_draw": class_draw, "class_is_person_income": False,
                "component_ids": list(prepared["fitted"]), "context": copy.deepcopy(prepared["context"])}}


def _burden_probabilities(prepared, include_subjective=False):
    ids = [i for i in prepared["fitted"] if i in ADVERSE_STATE and (include_subjective or i in CORE_ADVERSE)]
    mixture = [0.0] * (len(ids) + 1)
    for q, weight in enumerate(prepared["parameters"]["latent_class_weights"]):
        histogram = [1.0]
        for ident in ids:
            p = prepared["fitted"][ident][q][ADVERSE_STATE[ident]]
            new = [0.0] * (len(histogram) + 1)
            for n, probability in enumerate(histogram):
                new[n] += probability * (1 - p)
                new[n + 1] += probability * p
            histogram = new
        mixture = [x + weight * y for x, y in zip(mixture, histogram)]
    return ids, mixture


def resource_diagnostics(prepared, draws=5000, seed=20261128):
    """Monte Carlo and exact mixture diagnostics; not a Swedish prevalence claim."""
    if isinstance(draws, bool) or not isinstance(draws, int) or draws < 1:
        raise ValueError("draws must be a positive integer")
    core, theoretical_core = _burden_probabilities(prepared)
    inclusive, theoretical_inclusive = _burden_probabilities(prepared, True)
    hist, all_hist = [0] * (len(core) + 1), [0] * (len(inclusive) + 1)
    counts = {i: dict.fromkeys(target, 0) for i, target in prepared["targets"].items()}
    rng, ease_with_adversity = random.Random(seed), 0
    for _ in range(draws):
        _, _, values, _ = _sample_values(prepared, rng)
        for ident, state in values.items():
            counts[ident][state] += 1
        burden = sum(values[i] == ADVERSE_STATE[i] for i in core)
        hist[burden] += 1
        all_hist[sum(values[i] == ADVERSE_STATE[i] for i in inclusive)] += 1
        ease_with_adversity += bool(burden and values.get("ulf_economic_ease") == "ease")
    observed = {i: {s: count / draws for s, count in states.items()} for i, states in counts.items()}
    maximum_error = max((abs(p - prepared["targets"][i][s]) for i, states in observed.items()
                         for s, p in states.items()), default=0.0)
    theoretical_overlap = None
    if "ulf_economic_ease" in prepared["fitted"]:
        theoretical_overlap = sum(w * prepared["fitted"]["ulf_economic_ease"][q]["ease"] *
            (1 - math.prod(1 - prepared["fitted"][i][q][ADVERSE_STATE[i]] for i in core))
            for q, w in enumerate(prepared["parameters"]["latent_class_weights"]))
    return {"version": VERSION, "draws": draws, "seed": seed, "context": prepared["context"],
        "model_sha256": prepared["model_sha256"], "parameters": prepared["parameters"],
        "core_adverse_ids": core, "inclusive_adverse_ids": inclusive,
        "burden_distribution": [n / draws for n in hist],
        "inclusive_burden_distribution": [n / draws for n in all_hist],
        "any_core_adversity": 1 - hist[0] / draws,
        "mean_core_burden": sum(i * n for i, n in enumerate(hist)) / draws,
        "ease_with_core_adversity": ease_with_adversity / draws,
        "target_probabilities": prepared["targets"], "observed_probabilities": observed,
        "max_absolute_item_sampling_error": maximum_error,
        "theoretical": {"burden_distribution": theoretical_core,
            "inclusive_burden_distribution": theoretical_inclusive,
            "any_core_adversity": 1 - theoretical_core[0],
            "mean_core_burden": sum(i * p for i, p in enumerate(theoretical_core)),
            "ease_with_core_adversity": theoretical_overlap},
        "population_certified": False,
        "interpretation": "Sensitivity of this synthetic proposal for one stratum; not an estimated empirical Swedish joint distribution."}
