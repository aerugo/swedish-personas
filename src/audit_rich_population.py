"""Stream an offline proposal audit through the actual rich-persona sampler.

Checks implementation against its own declared probabilities. Domain-count
diagnostics are exploratory: no burden target, emotional score, causal claim,
joint-population certification, narrative assessment or inference is performed.
"""
import argparse
import collections
import copy
import gzip
import hashlib
import itertools
import json
import math
import random
import time
from pathlib import Path

from rich_pipeline import RECIPE, sample_rich, source_code_hashes
from rich_resources import CORE_ADVERSE, ADVERSE_STATE, load_resource_model, prepare_resources, sample_resources

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-population-audit-0.1"
DIAGNOSTIC_VERSION = "exploratory-domain-markers-0.1"
RESOURCE_IDS = set(CORE_ADVERSE) | {"ulf_economic_ease", "ulf_paid_leisure"}
DOMAIN_NAMES = ("resource_constraints", "health_symptom_function_markers", "substance_gambling_screen_markers",
                "annual_victimization", "parental_loss_observation", "recorded_legal_history")
AGE_BANDS = ((0, 15, "0-15"), (16, 17, "16-17"), (18, 29, "18-29"),
             (30, 44, "30-44"), (45, 64, "45-64"), (65, 84, "65-84"), (85, 125, "85+"))
HEALTH_STATES = {
    "health_sleep_severity": {"lower_severity", "higher_severity"},
    "health_anxiety_severity": {"lower_severity", "higher_severity"},
    "health_stress_severity": {"lower_severity", "higher_severity"},
    "health_depression_doctor_history": {"meets_measure"},
    "health_disability_status": {"disability_not_classified_reduced", "disability_reduced_capacity"},
}
SCREEN_STATES = {
    "alcohol_use_and_screen": {"less_weekly_screen_positive", "weekly_screen_positive"},
    "drug_use_and_screen": {"use_screen_positive"},
    "gambling_participation_and_risk": {"pgsi_3_7", "pgsi_8_plus"},
}
LEISURE_DOMAINS = {"culture_leisure", "child_leisure", "leisure_travel", "travel_leisure", "customs", "civic"}
LEISURE_EXCLUDE = {"som_political_interest", "som_political_party_member", "som_union_membership"}


def canonical(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def age_band(age):
    return next(name for lo, hi, name in AGE_BANDS if lo <= age <= hi)


def probability_map(assignment, target=False):
    """Normalize supported receipt shapes; absent targets never become zero.

    A parent-education product is the sampler's declared independence model,
    not an empirical mother/father joint. Object inventories have no person-level
    probability map and are explicitly left outside marginal controls.
    """
    d = assignment.get("distribution", {})
    p = d.get("target_probabilities" if target else "probabilities")
    if p is None and not target and d.get("state_counts") is not None:
        cells = d["state_counts"]
        total = d["denominator"]
        p = {canonical(c["value"]): c["count"] / total for c in cells}
    if not p:
        return None
    if not isinstance(p, dict):
        raise ValueError("invalid receipt probabilities")
    if all(isinstance(v, dict) for v in p.values()):
        keys = list(p)
        p = {canonical(dict(zip(keys, values))): math.prod(p[k][v] for k, v in zip(keys, values))
             for values in itertools.product(*(p[k] for k in keys))}
    if not isinstance(p, dict) or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in p.values()):
        raise ValueError("invalid receipt probabilities")
    if abs(sum(p.values()) - 1) > 1e-8:
        raise ValueError("receipt probabilities do not sum to one")
    return {canonical(k): float(v) for k, v in p.items()}


class Controls:
    def __init__(self):
        self.rows = {}
        self.people = 0
        self.unavailable = collections.defaultdict(collections.Counter)
        self.superseded_unavailable = collections.Counter()
        self.errors = []

    def add(self, assignments, unavailable=()):
        self.people += 1
        ids = [a["id"] for a in assignments]
        if len(ids) != len(set(ids)):
            self.errors.append({"person": self.people - 1, "error": "duplicate assignment IDs"})
        present = set(ids)
        for u in unavailable:
            ident, reason = (u.get("id", "module_unavailable"), u.get("reason", "unspecified")) if isinstance(u, dict) else ("module_unavailable", str(u))
            if ident in present:
                self.superseded_unavailable[ident] += 1
            else:
                self.unavailable[ident][reason] += 1
        for a in assignments:
            ident = a["id"]
            row = self.rows.setdefault(ident, {"id": ident, "label": a.get("label_sv", ident), "assigned_n": 0,
                "origin_counts": collections.Counter(), "units": collections.Counter(), "source_ids": set(),
                "reference_periods": collections.Counter(), "observed_states": collections.Counter(),
                "draw_expected": collections.Counter(), "draw_variance": collections.Counter(),
                "target_expected": collections.Counter(), "target_variance": collections.Counter(),
                "draw_probability_n": 0, "target_probability_n": 0, "derived_n": 0,
                "scope_transport_n": 0, "time_censored_n": 0})
            row["assigned_n"] += 1
            row["origin_counts"][a.get("origin", "unknown")] += 1
            row["units"][a.get("unit", "unknown")] += 1
            row["source_ids"].update(a.get("source_ids", []))
            row["reference_periods"][str(a.get("reference_period", "unknown"))] += 1
            context = a.get("conditioning", a.get("distribution", {}).get("conditioning", {}))
            row["scope_transport_n"] += bool(context.get("scope_transport") or context.get("prior_reasons"))
            row["time_censored_n"] += bool(context.get("unobserved_later_ages"))
            # Full object inventories are retained in source/profile data, not
            # treated as thousands of distinct statistical outcomes in a table.
            value = "<object_inventory>" if ident == "household_boat_inventory" else canonical(a["value"])
            row["observed_states"][value] += 1
            row["derived_n"] += a.get("origin") == "derived"
            for target, prefix in ((False, "draw"), (True, "target")):
                try:
                    p = probability_map(a, target)
                    if p is None:
                        continue
                    if value not in p or (not target and p[value] <= 0):
                        raise ValueError("selected state outside probability support")
                    row[prefix + "_probability_n"] += 1
                    for state, probability in p.items():
                        row[prefix + "_expected"][state] += probability
                        row[prefix + "_variance"][state] += probability * (1 - probability)
                except (ValueError, TypeError, KeyError, ZeroDivisionError) as e:
                    if len(self.errors) < 100:
                        self.errors.append({"person": self.people - 1, "id": ident, "kind": prefix, "error": str(e)})

    def report(self):
        rows, max_z = [], []
        for ident, raw in sorted(self.rows.items()):
            row = {k: (dict(v) if isinstance(v, collections.Counter) else sorted(v) if isinstance(v, set) else v)
                   for k, v in raw.items() if k not in {"draw_expected", "draw_variance", "target_expected", "target_variance", "reference_periods"}}
            row["reference_period_count"] = len(raw["reference_periods"])
            row["reference_period_examples"] = dict(raw["reference_periods"].most_common(5))
            row["assigned_share_of_all_people"] = raw["assigned_n"] / self.people if self.people else None
            row["state_controls"] = []
            for state, observed in sorted(raw["observed_states"].items() | {k: 0 for k in raw["draw_expected"] if k not in raw["observed_states"]}.items()):
                item = {"state": state, "observed_n": observed}
                for prefix in ("draw", "target"):
                    expected, variance = raw[prefix + "_expected"].get(state), raw[prefix + "_variance"].get(state)
                    complete = raw[prefix + "_probability_n"] == raw["assigned_n"]
                    z = (observed - expected) / math.sqrt(variance) if complete and expected is not None and variance and variance > 0 else None
                    item[prefix + "_expected_n"] = expected
                    item[prefix + "_expected_n_complete"] = complete
                    item[prefix + "_standardized_residual"] = z
                    if z is not None:
                        max_z.append({"id": ident, "state": state, "kind": prefix, "z": z})
                row["state_controls"].append(item)
            rows.append(row)
        return {"people": self.people, "components": rows, "receipt_errors": self.errors,
                "largest_absolute_standardized_residuals": sorted(max_z, key=lambda r: abs(r["z"]), reverse=True)[:20],
                "unavailable_reasons": {k: dict(v) for k, v in sorted(self.unavailable.items())},
                "disabled_registry_rows_superseded_by_active_adapter": dict(self.superseded_unavailable),
                "interpretation": "Expected draw counts use actual declared conditional probabilities; target counts use explicitly supplied proposal marginals only. Residuals assess implementation conformity, not empirical joints. Many comparisons are exploratory; a large residual is a diagnostic, not a release verdict."}


def person_diagnostics(row, family_map):
    assignments = row["components"]["assignments"]
    by_id = {a["id"]: a for a in assignments}
    domains = {name: {"observed_items": 0, "positive_items": 0} for name in DOMAIN_NAMES}
    def observe(domain, present, positive):
        if present:
            domains[domain]["observed_items"] += 1
            domains[domain]["positive_items"] += bool(positive)
    for ident, state in {**ADVERSE_STATE, "enforcement_debt": "yes"}.items():
        observe("resource_constraints", ident in by_id, by_id.get(ident, {}).get("value") == state)
    for a in row["base"].get("grounded_dossier", {}).get("assignments", []):
        if a.get("attribute") == "health_self_report":
            observe("health_symptom_function_markers", True, a.get("value") is True)
    for ident, states in HEALTH_STATES.items():
        observe("health_symptom_function_markers", ident in by_id, by_id.get(ident, {}).get("value") in states)
    for ident, states in SCREEN_STATES.items():
        observe("substance_gambling_screen_markers", ident in by_id, by_id.get(ident, {}).get("value") in states)
    for ident, domain, positives in (
        ("crime_person_victimization", "annual_victimization", {"reported_victimization"}),
        ("parental_loss_by_current_age", "parental_loss_observation", {"mother_only", "father_only", "both"}),
        ("parental_loss_by_age18", "parental_loss_observation", {"mother_only", "father_only", "both"}),
        ("crime_recorded_lagforing_history", "recorded_legal_history", {"yes"})):
        observe(domain, ident in by_id, by_id.get(ident, {}).get("value") in positives)
    leisure_observed, leisure_positive = set(), set()
    for a in assignments:
        ident = a["id"]
        eligible = (a.get("domain") in LEISURE_DOMAINS or ident.startswith("child_")) and ident not in LEISURE_EXCLUDE
        if not eligible or not isinstance(a.get("value"), str):
            continue
        family = family_map.get(ident, ident)
        leisure_observed.add(family)
        value = a["value"]
        if value in {"yes", "participates", "at_least_weekly", "monthly_less_than_weekly", "quarterly_less_than_monthly", "yearly_less_than_quarterly"}:
            leisure_positive.add(family)
    favorable = {}
    for ident, state in (("ulf_economic_ease", "ease"), ("health_good_general_health", "meets_measure"),
                         ("health_good_mental_wellbeing", "meets_measure")):
        favorable[ident] = by_id[ident]["value"] == state if ident in by_id else None
    ordinary = {}
    for ident in ("smoking_current", "snus_current", "vaping_current"):
        ordinary[ident + "_nonuse"] = by_id[ident]["value"] == "not_current" if ident in by_id else None
    return {"domains": domains,
            "observed_domain_count": sum(d["observed_items"] > 0 for d in domains.values()),
            "positive_domain_count": sum(d["positive_items"] > 0 for d in domains.values()),
            "leisure_observed_families": len(leisure_observed), "leisure_positive_families": len(leisure_positive),
            "favorable_answers": favorable, "ordinary_nonuse_answers": ordinary}


class DomainAccumulator:
    def __init__(self):
        self.groups = {}

    def add(self, row, diagnostic):
        age = row["base"]["age"]
        groups = ["all", "age:" + age_band(age)] + (["adults18+"] if age >= 18 else ["under18"])
        for key in groups:
            r = self.groups.setdefault(key, {"n": 0, "domains": {}, "observed_domain_histogram": collections.Counter(),
                "positive_domain_histogram": collections.Counter(), "positive_domains_by_observed": collections.Counter(),
                "leisure_positive_histogram": collections.Counter(), "leisure_observed_histogram": collections.Counter(),
                "markers_by_leisure": collections.Counter(), "favorable_answers": {}, "ordinary_nonuse_answers": {}})
            r["n"] += 1
            r["observed_domain_histogram"][diagnostic["observed_domain_count"]] += 1
            r["positive_domain_histogram"][diagnostic["positive_domain_count"]] += 1
            r["positive_domains_by_observed"][str(diagnostic["observed_domain_count"]) + ":" + str(diagnostic["positive_domain_count"])] += 1
            r["leisure_positive_histogram"][diagnostic["leisure_positive_families"]] += 1
            r["leisure_observed_histogram"][diagnostic["leisure_observed_families"]] += 1
            leisure_band = "0" if not diagnostic["leisure_positive_families"] else "1-4" if diagnostic["leisure_positive_families"] < 5 else "5+"
            r["markers_by_leisure"][str(diagnostic["positive_domain_count"]) + ":" + leisure_band] += 1
            for name, values in diagnostic["domains"].items():
                d = r["domains"].setdefault(name, {"eligible_observed_n": 0, "positive_n": 0, "positive_item_histogram": collections.Counter()})
                if values["observed_items"]:
                    d["eligible_observed_n"] += 1
                    d["positive_n"] += values["positive_items"] > 0
                    d["positive_item_histogram"][values["positive_items"]] += 1
            for category in ("favorable_answers", "ordinary_nonuse_answers"):
                for name, answer in diagnostic[category].items():
                    d = r[category].setdefault(name, {"observed_n": 0, "positive_n": 0})
                    d["observed_n"] += answer is not None
                    d["positive_n"] += answer is True

    def report(self):
        return {"version": DIAGNOSTIC_VERSION, "groups": self.groups,
                "definitions": {"resource_constraints": "13 core affordability/cash-margin items, subjective economic difficulty, unaffordable paid leisure, and current enforcement debt; not personal income.",
                    "health_symptom_function_markers": "Positive selected base health endpoint or light/severe sleep/anxiety/stress, recent reported depression diagnosis, or self-reported disability. A marker does not establish suffering or life burden.",
                    "substance_gambling_screen_markers": "Positive alcohol/drug self-report screen or PGSI3+; not clinical diagnoses.",
                    "annual_victimization": "Positive annual person-victimisation composite; no trauma consequence inferred.",
                    "parental_loss_observation": "Positive child-stock/current-age or adult childhood-loss observation; neither exact event date nor ongoing grief inferred.",
                    "recorded_legal_history": "Positive bounded lagföring parent. Fraud subset is not counted twice; recorded decision is not ongoing offending.",
                    "leisure": "At least one affirmative/participating annual state per conservative activity family; no happiness, skill or motivation inference."},
                "limits": ["Exploratory heterogeneous-domain diagnostics, not an adversity scale, prevalence target, emotional quota or empirically validated burden joint.",
                           "No positive observed marker is not evidence of an easy life. Missing/ineligible domains are counted separately, not as negatives.",
                           "Gender identity, orientation, ethnicity/origin, religion, childlessness and household type are never adverse markers.",
                           "Health, historical events and current resources have different reference windows; they are not simultaneous traumas.",
                           "Favorable answers and leisure may coexist with any marker. No balancing is required within an individual."]}


class ResourceSensitivity:
    """Same-person resource-only replays; other component values held fixed."""
    def __init__(self, root, strengths, seed):
        self.models = {str(s): load_resource_model(root, association_strength=s) for s in strengths}
        self.seed = seed
        self.cache = {}
        self.results = {k: {"eligible_n": 0, "core_positive_histogram": collections.Counter(), "inclusive_positive_histogram": collections.Counter(),
                            "ease_with_core_constraint_n": 0, "state_counts": {}, "target_expected": {}, "primary_replay_mismatches": 0}
                        for k in self.models}

    def add(self, row):
        selected = [a for a in row["components"]["assignments"] if a["id"] in RESOURCE_IDS]
        if not selected:
            return
        signature = sha([{ "id": a["id"], "target": a["distribution"].get("target_probabilities", a["distribution"].get("probabilities"))} for a in selected])
        # Recover the declared proposal inputs on a copy. The production helper
        # correctly rejects an attempt to couple an already coupled receipt.
        # Replays start from its saved original draw and marginal targets.
        uncoupled = copy.deepcopy(selected)
        for a in uncoupled:
            receipt = a.pop("resource_sampling", {})
            if receipt:
                a["value"] = receipt["pre_coupling_value"]
                a["draw"] = receipt["pre_coupling_draw"]
            d = a["distribution"]
            d["probabilities"] = copy.deepcopy(d.get("target_probabilities", d["probabilities"]))
            d.pop("resource_conditioning", None)
        for strength, model in self.models.items():
            key = (strength, signature)
            if key not in self.cache:
                self.cache[key] = prepare_resources(uncoupled, model, {})
            prepared = {**self.cache[key], "assignments": uncoupled}
            draw = sample_resources(prepared, random.Random(f"rich-resources:{self.seed}:{row['index']}"))
            values = {a["id"]: a["value"] for a in draw["assignments"]}
            result = self.results[strength]
            result["eligible_n"] += 1
            core = sum(values.get(i) == "yes" for i in CORE_ADVERSE)
            inclusive = sum(values.get(i) == state for i, state in ADVERSE_STATE.items())
            result["core_positive_histogram"][core] += 1
            result["inclusive_positive_histogram"][inclusive] += 1
            result["ease_with_core_constraint_n"] += bool(core and values.get("ulf_economic_ease") == "ease")
            for a in selected:
                ident = a["id"]
                result["state_counts"].setdefault(ident, collections.Counter())[values[ident]] += 1
                for state, p in prepared["targets"][ident].items():
                    result["target_expected"].setdefault(ident, collections.Counter())[state] += p
            if float(strength) == 1:
                result["primary_replay_mismatches"] += values != {a["id"]: a["value"] for a in selected}

    def report(self):
        return {"strengths": self.results, "models": {k: {"sha256": v["sha256"], "parameters": v["parameters"]} for k, v in self.models.items()},
                "fitted_cell_cache_entries": len(self.cache),
                "interpretation": "Resource-only same-person counterfactual draws at strength0/.5/1/1.5, with identical RNG streams and item targets. All nonresource domains are held fixed. Strength is a model parameter, not an estimated population correlation or confidence bound."}


def run_audit(output, size=10000, seed=2026112807, strengths=(0.0, .5, 1.0, 1.5), root=ROOT, progress_every=250):
    output, root = Path(output), Path(root)
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError("size must be positive")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Choose a new empty audit output directory")
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    code = dict(source_code_hashes(root))
    code["src/audit_rich_population.py"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for path, expected in code.items():
        content = (root / path).read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError("Source changed before snapshot: " + path)
        target = output / "code_snapshot" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    coverage_path = root / "research/rich_personas/COVERAGE_STATUS.json"
    coverage = json.loads(coverage_path.read_text())
    write_json(output / "coverage_snapshot.json", coverage)
    family_map = {c["id"]: c["family_id"] for c in coverage["components"]}
    manifest = {"audit_version": VERSION, "recipe": RECIPE, "size": size, "seed": seed, "primary_resource_strength": 1.0,
                "resource_sensitivity_strengths": list(strengths), "inference_calls": 0, "editor_applied": False,
                "source_code_hashes": code, "coverage_snapshot_sha256": hashlib.sha256(coverage_path.read_bytes()).hexdigest(),
                "coverage_snapshot_recipe": coverage["recipe_in_inspected_pipeline"], "status": "running"}
    write_json(output / "manifest.json", manifest)
    controls, domains, sensitivity = Controls(), DomainAccumulator(), ResourceSensitivity(root, strengths, seed)
    demographics = {"age_bands": collections.Counter(), "registered_sex": collections.Counter(), "background": collections.Counter()}
    assignment_hist, family_hist, priors_hist = collections.Counter(), collections.Counter(), collections.Counter()
    rolling = hashlib.sha256()
    progress = output / "progress.json"
    with gzip.open(output / "cohort_compact.jsonl.gz", "wt", encoding="utf-8") as stream:
        def consume(row):
            assignments = row["components"]["assignments"]
            controls.add(assignments, row["components"]["unavailable"])
            diagnostic = person_diagnostics(row, family_map)
            domains.add(row, diagnostic)
            sensitivity.add(row)
            for key, val in (("age_bands", age_band(row["base"]["age"])), ("registered_sex", row["base"]["sex"]), ("background", row["base"].get("background"))):
                demographics[key][str(val)] += 1
            assignment_hist[len(assignments)] += 1
            family_hist[len({family_map.get(a["id"], a["id"]) for a in assignments})] += 1
            priors_hist[sum(a.get("origin") == "model_prior_assignment" for a in assignments)] += 1
            compact = {"id": row["id"], "index": row["index"], "age": row["base"]["age"], "sex": row["base"]["sex"],
                       "background": row["base"].get("background"), "diagnostics": diagnostic,
                       "assignments": {a["id"]: {"value": a["value"], "origin": a.get("origin")} for a in assignments}}
            serialized = json.dumps(compact, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            rolling.update((serialized + "\n").encode())
            stream.write(serialized + "\n")
            if controls.people % progress_every == 0:
                status = {"completed": controls.people, "target": size, "elapsed_seconds": round(time.monotonic() - started, 2)}
                write_json(progress, status)
                print(json.dumps(status), flush=True)
        retained, registry = sample_rich(size, seed, root=root, resource_strength=1.0, row_consumer=consume)
    if retained or controls.people != size:
        raise ValueError("Callback sampler did not deliver exactly the requested cohort")
    report = controls.report()
    write_json(output / "registry.json", registry)
    write_json(output / "component_controls.json", report)
    write_json(output / "domain_diagnostics.json", domains.report())
    write_json(output / "resource_sensitivity.json", sensitivity.report())
    named = copy.deepcopy(coverage["named_examples"])
    for entry in named:
        ids = [c["id"] for c in coverage["components"] if c["family_id"] in entry["families"]]
        entry["assigned_counts_in_this_cohort"] = {i: controls.rows[i]["assigned_n"] for i in ids if i in controls.rows}
        entry["not_assigned_ids_in_this_cohort"] = [i for i in ids if i not in controls.rows]
    write_json(output / "named_coverage.json", named)
    changed = [p for p, h in code.items() if hashlib.sha256((root / p).read_bytes()).hexdigest() != h]
    replay_mismatches = sum(r["primary_replay_mismatches"] for k, r in sensitivity.results.items() if float(k) == 1)
    summary = {"n": size, "seed": seed, "recipe": RECIPE, "demographics": demographics,
               "assignment_count_histogram": assignment_hist, "conservative_assigned_family_count_histogram": family_hist,
               "explicit_model_prior_assignment_count_histogram": priors_hist,
               "unique_assigned_component_ids": len(controls.rows), "receipt_error_count": len(controls.errors),
               "primary_resource_replay_mismatches": replay_mismatches,
               "compact_rows_uncompressed_sha256": rolling.hexdigest(), "source_files_changed_during_run": changed,
               "elapsed_seconds": round(time.monotonic() - started, 2), "population_certified": False,
               "empirical_joint_validation": "not established", "post_editor_drift": "not assessed; no inference/editor calls",
               "implementation_conformity": "passed_structural_receipt_checks" if not controls.errors and not changed and not replay_mismatches else "requires_review"}
    write_json(output / "summary.json", summary)
    manifest.update(status="complete", registry_sha256=sha(registry), elapsed_seconds=summary["elapsed_seconds"],
                    compact_rows_uncompressed_sha256=rolling.hexdigest(), source_files_changed_during_run=changed,
                    base_source_manifest_sha256=hashlib.sha256((root / "data/grounded_sources/manifest.json").read_bytes()).hexdigest())
    write_json(output / "manifest.json", manifest)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--size", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=2026112807)
    parser.add_argument("--strengths", type=float, nargs="+", default=[0, .5, 1, 1.5])
    parser.add_argument("--progress-every", type=int, default=250)
    args = parser.parse_args()
    print(json.dumps(run_audit(args.output, args.size, args.seed, args.strengths, progress_every=args.progress_every), ensure_ascii=False))


if __name__ == "__main__":
    main()
