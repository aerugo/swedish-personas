"""Household pet/boat anchors projected onto person-sampled fictional lives.

Source rates remain household or boat rates. Unknown household associations and
within-household asset combinations are explicit model assumptions. No network,
inference, or mutation of input persona records.
"""
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-household-assets-0.1"
FILES = ("research/rich_personas/everyday/components.json",
         "research/rich_personas/everyday/sources.json")
PET_IDS = ("household_pet_dog", "household_pet_cat", "household_pet_small")
SAILING_TYPES = {"sail_no_overnight", "sail_temporary_overnight", "cabin_sail_or_motorsailer"}
# Transportstyrelsen 2025 table2.2.1, printed/PDF page18; percentages of
# seaworthy objects, not percentages of households. Detailed rows sum to100.
BOAT_TYPES = {
    "canoe_kayak": 15.7, "rowboat": 11.4, "open_motor_under_10hp": 17.7,
    "tender": 1.3, "motor_dayboat": 23.0, "sail_no_overnight": 1.8,
    "sail_temporary_overnight": .4, "cabin_motorboat": 9.6,
    "cabin_sail_or_motorsailer": 3.6, "personal_watercraft": 1.9,
    "sup_surf_kite_foil_board": 12.3, "other_unspecified": 1.3,
}
BOAT_LABELS = dict(zip(BOAT_TYPES, (
    "kanadensare, kajak eller kanot", "jolle, eka eller roddbåt utan motor",
    "öppen motorbåt under 10 hk", "släpjolle till en huvudbåt",
    "motorbåt för dagsturer, minst 10 hk", "segelbåt eller segeljolle utan övernattning",
    "segelbåt med enbart tillfällig övernattning", "ruffad motorbåt",
    "ruffad segelbåt eller motorseglare", "vattenskoter",
    "SUP-, surf-, kite- eller foilbräda", "annan fritidsbåt, inte specificerad")))


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(name + " must be positive and finite")
    return float(value)


def _draw(probabilities, rng):
    if any(not math.isfinite(p) or p < 0 for p in probabilities.values()) or abs(sum(probabilities.values())-1) > 1e-8:
        raise ValueError("Invalid probability distribution")
    u = rng.random()
    if not 0 <= u < 1:
        raise ValueError("RNG must return a value in [0,1)")
    cumulative = 0.0
    for state, p in probabilities.items():
        cumulative += p
        if u < cumulative:
            return state, u
    return next(reversed(probabilities)), u


def pet_joint(any_rate, species_rates):
    """Maximum entropy on seven nonempty combinations, plus no pets.

    The measured union and three marginals do not identify the overlap. The
    default support treats dog/cat/small-pet categories as covering survey pets.
    """
    if not 0 < any_rate <= 1 or len(species_rates) != 3:
        raise ValueError("Invalid pet union")
    targets = [p/any_rate for p in species_rates]
    if any(not 0 < p < 1 for p in targets) or not 1 < sum(targets) < 3:
        raise ValueError("Pet marginals incompatible with this nondegenerate support")
    states = [s for s in itertools.product((0, 1), repeat=3) if any(s)]
    p = [1/len(states)]*len(states)
    for _ in range(10000):
        for j, target in enumerate(targets):
            current = sum(v for s, v in zip(states, p) if s[j])
            p = [v*(target/current if s[j] else (1-target)/(1-current)) for s, v in zip(states, p)]
        if max(abs(sum(v for s, v in zip(states, p) if s[j])-target) for j, target in enumerate(targets)) < 1e-12:
            break
    else:
        raise ValueError("Pet joint fitting did not converge")
    return {"none": 1-any_rate, **{"+".join(k for k, bit in zip(("dog", "cat", "small"), s) if bit): v*any_rate for s, v in zip(states, p)}}


def _calibrated_probabilities(scores, weights, target):
    """Fit a logit intercept so weighted expected prevalence equals target."""
    if len(scores) != len(weights) or not scores or not 0 < target < 1:
        raise ValueError("Invalid calibration inputs")
    for w in weights:
        _positive(w, "calibration weight")
    def values(intercept):
        return [1/(1+math.exp(-max(-700, min(700, intercept+s)))) for s in scores]
    low, high = -40.0, 40.0
    for _ in range(100):
        mid = (low+high)/2
        mean = sum(w*p for w, p in zip(weights, values(mid)))/sum(weights)
        if mean < target:
            low = mid
        else:
            high = mid
    return values((low+high)/2)


def _context(base, assignments, supplied=None):
    supplied = dict(supplied or {})
    age = base.get("age")
    if isinstance(age, bool) or not isinstance(age, int) or age < 0:
        raise ValueError("Persona age must be a nonnegative integer")
    by_id = {a["id"]: a for a in assignments}
    pos = by_id.get("household_person_position", {}).get("value", {})
    child_code = by_id.get("household_resident_child_count_group", {}).get("value")
    notes = []
    members = supplied.get("member_ages")
    if members is not None:
        if not members or any(isinstance(a, bool) or not isinstance(a, int) or a < 0 for a in members):
            raise ValueError("member_ages must be a complete list of nonnegative integer ages")
        size = supplied.get("size", len(members))
        if size != len(members) or age not in members:
            raise ValueError("Complete member ages must match household size and include focal age")
    elif "size" in supplied:
        size = supplied["size"]
    else:
        kind = pos.get("household_type")
        children = {"UB": 0, "M1B": 1, "M2B": 2, "M3+B": 3}.get(child_code)
        if kind == "ESUB":
            size = 1
        elif kind == "SMUB":
            size = 2
        elif kind in {"ESMB25", "ESMB24", "SBMB25", "SBMB24", "ÖMB25", "ÖMB24"}:
            size = (1 if kind.startswith("ES") else 2) + (children if children is not None else 1)
        else:
            size = 3 if age < 18 else 1
        notes.append("Household size is a model proxy from household type and resident-child group; 3+ is provisionally three and other-household adult count is assumed. Supply complete member ages or size to replace it.")
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError("Household size must be a positive integer")
    if members is None:
        members = [age]
        if age < 18 and size > 1:
            members.append(age+30)
            notes.append("For a child with unobserved co-resident ages, one adult age child+30 is a scope proxy, not a sourced family fact; it is not emitted into the biography.")
        notes.append("Source-frame eligibility uses known focal age and any explicit adult proxy; unknown older co-residents are not invented to qualify the household.")
    return {"size": size, "known_or_proxy_member_ages": list(members),
            "member_ages_complete": supplied.get("member_ages") is not None,
            "pet_eligible": any(18 <= a <= 89 for a in members),
            "boat_eligible": any(20 <= a <= 74 for a in members),
            "person_weight": _positive(supplied.get("person_weight", 1), "person_weight"),
            "explicit_household_weight": supplied.get("household_weight"),
            "notes": notes}


class HouseholdAssetsSampler:
    def __init__(self, root=ROOT, boat_multi_person_odds_ratio=1.0):
        self.root = Path(root)
        self.boat_size_or = _positive(boat_multi_person_odds_ratio, "boat size odds ratio")
        self.input_hashes = {f: hashlib.sha256((self.root/f).read_bytes()).hexdigest() for f in FILES}
        rows = json.loads((self.root/FILES[0]).read_text())["components"]
        self.components = {r["id"]: r for r in rows}
        self.sources = {s["id"]: copy.deepcopy(s) for s in json.loads((self.root/FILES[1]).read_text())["sources"]
                        if s["id"] in {"agria_pets_2024", "boating_2025"}}
        for sid in ("agria_pets_2024", "boating_2025"):
            if sid not in self.sources or not self.sources[sid].get("url", "").startswith("https://"):
                raise ValueError("Missing traceable household-asset source")
        for relative in ("research/rich_personas/everyday/raw/boating_2025.pdf",
                         "research/rich_personas/everyday/raw/boating_2025.json"):
            self.input_hashes[relative] = hashlib.sha256((self.root/relative).read_bytes()).hexdigest()
        if self.input_hashes["research/rich_personas/everyday/raw/boating_2025.pdf"] != self.sources["boating_2025"]["sha256"]:
            raise ValueError("Cached boating source differs from recorded evidence hash")
        for ident in ("household_pet_any", *PET_IDS, "household_boat", "boat_club_household", "boating_participation"):
            row = self.components[ident]
            expected_unit = "person" if ident == "boating_participation" else "household"
            if row["unit"] != expected_unit or row["status"] != "numeric_anchor":
                raise ValueError("Changed source unit/status for " + ident)
            if not 0 <= row["statistic"]["percent"] <= 100:
                raise ValueError("Invalid percentage for " + ident)
        self.pet_probabilities = pet_joint(self.rate("household_pet_any"), [self.rate(k) for k in PET_IDS])
        self.sources["boating_2025"]["adapter_extractions"] = {
            "page12_figure2.1.2_boat_count_percent": {"one": 53, "two": 24, "three": 12, "four_or_more": 11},
            "page13_figure2.1.3_condition_percent": {"seaworthy": 86, "repair_needed": 13, "scrap": 1},
            "page18_table2.2.1_seaworthy_type_percent": BOAT_TYPES,
            "warning": "Object shares do not measure household sailboat ownership."}

    def rate(self, ident):
        return self.components[ident]["statistic"]["percent"]/100

    def _assignment(self, ident, label, value, probabilities, draw, source, unit, notes, origin="model_prior_assignment", **extra):
        return {"id": ident, "label_sv": label, "value": value,
                "value_sv": {"yes": "ja", "no": "nej"}.get(value, value) if isinstance(value, str) else value,
                "origin": origin, "source_ids": [source], "unit": unit,
                "reference_period": str(self.sources[source]["reference_year"]),
                "distribution": {"probabilities": probabilities}, "draw": draw, "notes": notes, **extra}

    def sample(self, base, rng, assignments=(), household_context=None):
        """Single focal-person projection: neutral size association, explicit weight.

        Use sample_population for calibrated household-size associations and
        shared-household draws. A single record cannot validate a population rate.
        """
        row = {"base": base, "assignments": assignments, "household_context": household_context or {}}
        if base.get("uuid") or base.get("id"):
            row["id"] = base.get("uuid") or base["id"]
        return self.sample_population([row], rng, calibrate=False)[0]

    def sample_population(self, rows, rng, calibrate=True):
        """Return enrichment results, one per row; input rows are never mutated.

        Row keys: base, assignments (or components.assignments), household_context.
        Context: id, size or complete member_ages, person_weight (default1),
        household_weight (optional explicit household expansion weight).
        """
        groups = {}; prepared = []
        for i, row in enumerate(rows):
            base = row.get("base", row)
            assignments = row.get("assignments", row.get("components", {}).get("assignments", []))
            if any(a["id"] in {"household_pet_any", "household_boat"} for a in assignments):
                raise ValueError("Household assets already assigned; do not redraw or overwrite them")
            supplied = row.get("household_context", {}) or {}
            ctx = _context(base, assignments, supplied)
            hid = str(supplied.get("id", "focal-household:"+str(row.get("id", i))))
            ctx["id"] = hid
            prepared.append((base, assignments, ctx))
            if hid not in groups:
                groups[hid] = {"context": ctx, "rows": [], "weight": 0.0}
            group = groups[hid]
            first = group["context"]
            if ctx["size"] != first["size"] or ctx["explicit_household_weight"] != first["explicit_household_weight"]:
                raise ValueError("Inconsistent shared household size or explicit weight")
            if ctx["member_ages_complete"] and first["member_ages_complete"] and sorted(ctx["known_or_proxy_member_ages"]) != sorted(first["known_or_proxy_member_ages"]):
                raise ValueError("Inconsistent complete ages for shared household")
            if len(group["rows"])+1 > ctx["size"]:
                raise ValueError("More sampled household members than stated household size")
            group["rows"].append(i)
            group["weight"] += ctx["person_weight"]/ctx["size"]
            first["pet_eligible"] |= ctx["pet_eligible"]
            first["boat_eligible"] |= ctx["boat_eligible"]
        for group in groups.values():
            explicit = group["context"]["explicit_household_weight"]
            if explicit is not None:
                group["weight"] = _positive(explicit, "household_weight")
        boats = [g for g in groups.values() if g["context"]["boat_eligible"]]
        probabilities = (_calibrated_probabilities(
            [math.log(self.boat_size_or)*(g["context"]["size"] > 1) for g in boats],
            [g["weight"] for g in boats], self.rate("household_boat")) if boats and calibrate
            else [self.rate("household_boat")]*len(boats))
        for group, probability in zip(boats, probabilities):
            group["boat_probability"] = probability
        for group in groups.values():
            group["asset_assignments"], group["unavailable"], group["observations"] = self._household(group, rng, calibrate)
        output = []
        for base, assignments, ctx in prepared:
            group = groups[ctx["id"]]
            additions = copy.deepcopy(group["asset_assignments"])
            by_id = {a["id"]: a for a in assignments}
            participation = by_id.get("boating_participation")
            unavailable = copy.deepcopy(group["unavailable"])
            if participation is None and 20 <= base["age"] <= 74:
                p = self.rate("boating_participation")
                value, u = _draw({"yes": p, "no": 1-p}, rng)
                participation = self._assignment("boating_participation", "Vistats i fritidsbåt i Sverige senaste året", value,
                    {"yes": p, "no": 1-p}, u, "boating_2025", "person",
                    ["Personal past-year use is separate from household ownership; without a measured joint this draw assumes independence. Use does not imply ownership or permanent access."], origin="empirical_assignment")
                participation["reference_period"] = "past12months, 2025 survey"
                additions.append(participation)
            elif participation is None:
                unavailable.append({"id": "boating_participation", "reason": "Person outside measured age20–74; household assets may still be eligible through another member."})
            observation = copy.deepcopy(group["observations"])
            observation["boating_participation"] = participation.get("value") if participation else None
            if participation:
                if participation["value"] not in {"yes", "no"}:
                    raise ValueError("Unrecognized existing boating-participation state")
                if observation.get("household_boat") is not None:
                    owns = observation["household_boat"]
                    use = participation["value"] == "yes"
                    value = ("household_ownership" if owns else "no_household_ownership") + ("_and_recent_use" if use else "_without_reported_recent_use")
                    additions.append(self._assignment("boat_ownership_use_relationship", "Hushållets båtägande och personens användning", value,
                        {value: 1.0}, None, "boating_2025", "person_in_household",
                        ["Derived from two distinct measures. Recent use without household ownership may involve a friend, rental or other arrangement; that explanation is fictional, not measured. No recent use is not proof of no access."], origin="derived", editable=False))
            output.append({"assignments": additions, "unavailable": unavailable,
                "assumptions": list(dict.fromkeys(ctx["notes"] + [n for a in additions for n in a["notes"]])),
                "household_context": {**copy.deepcopy(group["context"]), "household_weight": group["weight"],
                                      "weight_basis": "explicit" if ctx["explicit_household_weight"] is not None else "sum of sampled person weights divided by household size"},
                "person_weight": ctx["person_weight"], "person_age": base["age"],
                "audit_observations": observation,
                "preserved_assignment_ids": ["boating_participation"] if "boating_participation" in by_id else []})
        return output

    def _household(self, group, rng, calibrate):
        ctx = group["context"]; rows = []; unavailable = []; obs = {}
        common = ["Assigned once per household ID. Source rates are household rates, not measured person prevalence.",
                  "Inverse-size weights project person samples back to households; errors in modeled household size affect that projection."]
        if ctx["pet_eligible"]:
            configuration, u = _draw(self.pet_probabilities, rng)
            present = set(configuration.split("+")) if configuration != "none" else set()
            notes = common + ["2024 survey respondents were18–89; transport to current households retains the old reference year.",
                "Dog, cat and small-pet overlap is maximum entropy under the published union/marginals. The three surveyed categories are assumed to cover survey pets; no cross-species joint is claimed measured.",
                "Pet ownership is modeled independent of household size and other traits absent compatible numerical conditionals. Other small-animal species/breeds are fictional elaboration."]
            for ident, flag in [("household_pet_any", bool(present))] + [(k, s in present) for k, s in zip(PET_IDS, ("dog", "cat", "small"))]:
                value = "yes" if flag else "no"; p = self.rate(ident)
                a = self._assignment(ident, self.components[ident]["label_sv"], value, {"yes": p, "no": 1-p}, u,
                    "agria_pets_2024", "household", notes, joint_state=configuration,
                    joint_distribution=self.pet_probabilities, dependency_group="household_pets")
                rows.append(a); obs[ident] = flag
            for species in ("dog", "cat"):
                if species not in present:
                    continue
                anchor = self.components["household_pet_"+species]
                probabilities = {k: v/100 for k, v in anchor["conditional_pet_count_distribution"]["percent"].items()}
                value, u = _draw(probabilities, rng)
                rows.append(self._assignment("household_"+species+"_count_group", "Antal hundar i hushållet" if species=="dog" else "Antal katter i hushållet",
                    value, probabilities, u, "agria_pets_2024", "pet_owning_household",
                    ["Conditional on household having this species. Three or more remains a group, not exactly three."], origin="empirical_assignment"))
                obs[species+"_count_group"] = value
        else:
            unavailable.extend({"id": k, "reason": "No known or explicit model-proxy household member within pet-survey respondent frame18–89."} for k in ("household_pet_any", *PET_IDS))
        if not ctx["boat_eligible"]:
            unavailable.append({"id": "household_boat", "reason": "No household member known or explicitly proxied to age20–74; source household frame not met."})
            return rows, unavailable, obs
        p = group["boat_probability"]
        value, u = _draw({"yes": p, "no": 1-p}, rng)
        notes = common + ["Source household frame requires at least one member aged20–74. Includes full/partial ownership and boat pools, plus canoes and boards."]
        notes.append((f"Model prior: multi-person household ownership odds multiplier{self.boat_size_or:g}; weighted logit intercept calibrated to the source household rate. Direction is reported qualitatively; magnitude is not measured."
                      if calibrate else "Single-record mode uses the source household rate with size independence; no cohort calibration is claimed."))
        rows.append(self._assignment("household_boat", "Hushållet äger eller deläger fritidsbåt", value, {"yes": p, "no": 1-p}, u,
            "boating_2025", "household", notes, source_target_percent=self.rate("household_boat")*100))
        obs["household_boat"] = value == "yes"; obs["boat_expected_probability"] = p
        if value == "no":
            obs["boats"] = []; obs["household_sailboat"] = False
            return rows, unavailable, obs
        count_prob = {"one": .53, "two": .24, "three": .12, "four_or_more": .11}
        count_group, u = _draw(count_prob, rng)
        count = {"one": 1, "two": 2, "three": 3, "four_or_more": 4}[count_group]
        rows.append(self._assignment("household_boat_count_group", "Antal fritidsbåtar som hushållet äger eller deläger", count_group,
            count_prob, u, "boating_2025", "boat_owning_household", ["Figure2.1.2 page12. Four or more remains a source category; the illustrative inventory uses four as a lower-bound model choice."], origin="empirical_assignment"))
        inventory = []; inventory_draws = []
        for _ in range(count):
            condition, u1 = _draw({"seaworthy": .86, "repair_needed": .13, "scrap": .01}, rng)
            kind, u2 = _draw({k: v/100 for k, v in BOAT_TYPES.items()}, rng)
            inventory.append({"condition": condition, "type": kind, "type_sv": BOAT_LABELS[kind]})
            inventory_draws.append({"condition": u1, "type": u2})
        rows.append(self._assignment("household_boat_inventory", "Modellerat bestånd av fritidsbåtar i hushållet", inventory, {}, None,
            "boating_2025", "boat_objects_in_household", [
                "Object-level source shares are a model prior for household inventories, not a measured household type distribution.",
                "Boats are provisionally independent within households; boat type independent of count, location, resources and condition. Seaworthy type shares are transported to repair/scrap objects explicitly.",
                "The four-plus tail is represented by four objects; true fleet size and household sailboat prevalence are not thereby verified.",
                "Detailed sailing types sum to5.8% of seaworthy stock. Cabin sailboats/motorsailers alone are3.6%; neither is a household rate."],
            editable=False, inventory_draws=inventory_draws))
        rows[-1]["distribution"] = {"states": [inventory], "object_type_probabilities": {k: v/100 for k, v in BOAT_TYPES.items()},
                                    "object_condition_probabilities": {"seaworthy": .86, "repair_needed": .13, "scrap": .01}}
        sail = any(b["type"] in SAILING_TYPES for b in inventory)
        rows.append(self._assignment("household_sailboat", "Segelbåt i hushållets modellerade båtbestånd", "yes" if sail else "no",
            {"yes": 1-(1-sum(BOAT_TYPES[k] for k in SAILING_TYPES)/100)**count,
             "no": (1-sum(BOAT_TYPES[k] for k in SAILING_TYPES)/100)**count}, None,
            "boating_2025", "household", ["Derived from the modeled inventory. This is not a measured household sailboat-ownership probability. Includes non-cabin sailing boats and motorsailers."], origin="derived"))
        rows[-1]["editable"] = False
        cp = self.rate("boat_club_household"); club, u = _draw({"yes": cp, "no": 1-cp}, rng)
        rows.append(self._assignment("boat_club_household", "Någon i båthushållet är medlem i båtklubb", club,
            {"yes": cp, "no": 1-cp}, u, "boating_2025", "boat_owning_household",
            ["Source figure3.8.1 page40:11% conditional on boat-owning household. Does not identify which member belongs or membership of every boating association."], origin="empirical_assignment"))
        obs.update(boats=inventory, boat_count_group=count_group, household_sailboat=sail, boat_club_household=club=="yes")
        return rows, unavailable, obs

    def audit(self, results):
        """Compare outcomes in each source's measurement unit, not raw person counts."""
        results = copy.deepcopy(results)
        for r in results:
            violations = validate_asset_constraints(r["assignments"])
            if violations:
                raise ValueError("; ".join(violations))
            obs = r["audit_observations"]
            assignments = {a["id"]: a for a in r["assignments"]}
            for ident in ("household_pet_any", *PET_IDS, "household_boat", "household_sailboat", "boat_club_household"):
                if ident in assignments:
                    if assignments[ident]["value"] not in {"yes", "no"}:
                        raise ValueError("Invalid binary asset state: " + ident)
                    obs[ident] = assignments[ident]["value"] == "yes"
            for species in ("dog", "cat"):
                ident = "household_"+species+"_count_group"
                if ident in assignments:
                    obs[species+"_count_group"] = assignments[ident]["value"]
                    if not obs.get("household_pet_"+species):
                        raise ValueError("Pet count requires species presence")
            if "household_pet_any" in obs and obs["household_pet_any"] != any(obs[k] for k in PET_IDS):
                raise ValueError("Pet union and species states disagree")
            if "household_boat_inventory" in assignments:
                obs["boats"] = assignments["household_boat_inventory"]["value"]
                if not obs.get("household_boat"):
                    raise ValueError("Boat inventory requires household ownership")
                if not obs["boats"] or any(b["type"] not in BOAT_TYPES or b["condition"] not in {"seaworthy", "repair_needed", "scrap"} for b in obs["boats"]):
                    raise ValueError("Invalid boat inventory")
            elif obs.get("household_boat"):
                raise ValueError("Owned boats require modeled inventory for this adapter audit")
            if "household_boat" in obs:
                sail = any(b["type"] in SAILING_TYPES for b in obs.get("boats", []))
                if obs.get("household_sailboat") != sail:
                    raise ValueError("Sailboat flag and boat inventory disagree")
            if "boating_participation" in assignments:
                obs["boating_participation"] = assignments["boating_participation"]["value"]
        households = {}
        for r in results:
            hid = r["household_context"]["id"]
            if hid in households:
                left = {k:v for k,v in r["audit_observations"].items() if k != "boating_participation"}
                right = {k:v for k,v in households[hid]["audit_observations"].items() if k != "boating_participation"}
                if left != right:
                    raise ValueError("Shared household has inconsistent asset observations")
            households.setdefault(hid, r)
        hh = list(households.values()); metrics = {}
        def metric(name, triples, target, unit):
            denominator = sum(w for _, w, _ in triples)
            observed = sum(v*w for v, w, _ in triples)/denominator if denominator else None
            metrics[name] = {"observed_percent": observed*100 if observed is not None else None,
                             "source_target_percent": target, "weighted_denominator": denominator,
                             "records": len(triples), "unit": unit}
        for ident in ("household_pet_any", *PET_IDS, "household_boat"):
            triples = [(r["audit_observations"][ident], r["household_context"]["household_weight"], None)
                       for r in hh if ident in r["audit_observations"]]
            metric(ident, triples, self.rate(ident)*100, "household")
        metric("boating_participation", [(r["audit_observations"]["boating_participation"]=="yes", r["person_weight"], None)
               for r in results if 20 <= r["person_age"] <= 74 and r["audit_observations"]["boating_participation"] is not None],
               self.rate("boating_participation")*100, "person_age20–74")
        for species in ("dog", "cat"):
            for state, target in self.components["household_pet_"+species]["conditional_pet_count_distribution"]["percent"].items():
                metric(species+"_count_"+state, [(r["audit_observations"][species+"_count_group"]==state,
                       r["household_context"]["household_weight"], None) for r in hh if species+"_count_group" in r["audit_observations"]],
                       target, species+"_owning_household")
        for kind, target in BOAT_TYPES.items():
            metric("seaworthy_boat_type:"+kind, [(b["type"]==kind, r["household_context"]["household_weight"], None)
                for r in hh for b in r["audit_observations"].get("boats", []) if b["condition"]=="seaworthy"], target, "seaworthy_boat")
        metric("modeled_household_sailboat", [(r["audit_observations"]["household_sailboat"],r["household_context"]["household_weight"],None)
               for r in hh if "household_sailboat" in r["audit_observations"]], None, "household; no measured target")
        return {"version": VERSION, "metrics": metrics,
                "notes": ["Finite samples vary; these comparisons are not proof of representativeness.",
                          "Household weights depend on size proxies and sampling frame. Audit before/after any model edits.",
                          "Sailboat household prevalence has no direct source target and must not be validated against5.8% object share."]}


def validate_asset_constraints(assignments):
    """Return coherence violations after edits; accepts all persona assignments.

    The function does not mutate, resample or infer any missing traits. Derived
    relationships and inventory must be regenerated if their parents change.
    """
    by_id = {a["id"]: a for a in assignments}
    errors = []
    flags = {}
    for ident in ("household_pet_any", *PET_IDS, "household_boat", "household_sailboat", "boat_club_household"):
        if ident in by_id:
            value = by_id[ident].get("value")
            if value not in {"yes", "no"}:
                errors.append("Invalid binary household asset: " + ident)
            else:
                flags[ident] = value == "yes"
    if flags.get("household_pet_any") is False and any(flags.get(k) for k in PET_IDS):
        errors.append("Pet union and species states disagree: no pets with a positive species")
    if all(k in flags for k in ("household_pet_any", *PET_IDS)) and flags["household_pet_any"] != any(flags[k] for k in PET_IDS):
        errors.append("Pet union and species states disagree under surveyed-category support")
    for species in ("dog", "cat"):
        ident = "household_"+species+"_count_group"
        if ident in by_id:
            if not flags.get("household_pet_"+species):
                errors.append("Pet count requires species presence: " + ident)
            if by_id[ident].get("value") not in {"one", "two", "three_or_more"}:
                errors.append("Invalid pet count group: " + ident)
    owns = flags.get("household_boat")
    inventory = by_id.get("household_boat_inventory", {}).get("value")
    count = by_id.get("household_boat_count_group", {}).get("value")
    if inventory is not None and owns is not True:
        errors.append("Boat inventory requires household ownership")
    if owns is True and inventory is None:
        errors.append("Owned boats require modeled inventory for this adapter")
    if count is not None and owns is not True:
        errors.append("Boat count requires household ownership")
    if flags.get("boat_club_household") is True and owns is not True:
        errors.append("Conditional boat-club assignment requires a boat-owning household")
    if inventory is not None:
        valid = isinstance(inventory, list) and bool(inventory) and all(
            isinstance(b, dict) and b.get("type") in BOAT_TYPES and b.get("condition") in {"seaworthy", "repair_needed", "scrap"}
            for b in inventory)
        if not valid:
            errors.append("Invalid boat inventory")
        else:
            expected_count = {"one": 1, "two": 2, "three": 3}.get(count)
            if expected_count is not None and len(inventory) != expected_count:
                errors.append("Boat inventory length disagrees with count group")
            elif count == "four_or_more" and len(inventory) < 4:
                errors.append("Boat inventory violates four-or-more count")
            elif count not in {"one", "two", "three", "four_or_more"}:
                errors.append("Boat inventory requires a recognized count group")
            sail = any(b["type"] in SAILING_TYPES for b in inventory)
            if "household_sailboat" in flags and flags["household_sailboat"] != sail:
                errors.append("Sailboat flag and boat inventory disagree")
    elif flags.get("household_sailboat"):
        errors.append("Sailboat flag requires a corresponding modeled inventory")
    relationship = by_id.get("boat_ownership_use_relationship")
    use = by_id.get("boating_participation", {}).get("value")
    if relationship and owns is not None and use in {"yes", "no"}:
        expected = ("household_ownership" if owns else "no_household_ownership") + ("_and_recent_use" if use=="yes" else "_without_reported_recent_use")
        if relationship.get("value") != expected:
            errors.append("Boat ownership/use relationship must be regenerated after parent edit")
    return list(dict.fromkeys(errors))
