"""Audit proposal sampling against its actual conditional draw distributions.

This tests sampling implementation and explicit constraints. It cannot establish
that independent proposals reproduce unmeasured Swedish joint distributions.
"""
import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from rich_pipeline import component_constraints, digest, sample_rich, write_json


def state_key(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def state_probabilities(distribution):
    if "state_counts" in distribution:
        denominator = distribution["denominator"]
        return [(c["value"], c["count"] / denominator) for c in distribution["state_counts"]]
    probabilities = distribution.get("probabilities", {})
    if distribution.get("kind") == "independent_parent_marginals":
        return [(state, probabilities["mother"][state["mother"]] * probabilities["father"][state["father"]])
                for state in distribution["states"]]
    if any(isinstance(v, dict) for v in probabilities.values()):
        raise ValueError("Unsupported nested probability table")
    return list(probabilities.items())


def audit_rows(rows, registry):
    controls = defaultdict(lambda: {"eligible": 0, "expected": 0.0, "variance": 0.0, "observed": 0})
    coverage, unavailable = Counter(), Counter()
    issues = []
    unknown_sources = set()
    structured_states = Counter()
    asset_results = []
    for row in rows:
        assignments = row["components"]["assignments"]
        if row["components"].get("household_assets_receipt"):
            asset_results.append({**row["components"]["household_assets_receipt"], "assignments": assignments})
        for error in component_constraints(assignments):
            issues.append({"id": row["id"], "error": error})
        for assignment in assignments:
            ident = assignment["id"]
            coverage[ident] += 1
            unknown_sources.update(set(assignment["source_ids"]) - set(registry["sources"]))
            if "object_type_probabilities" in assignment["distribution"]:
                # Inventories need an object/household-unit audit, not a fake
                # categorical probability of one for the realised entire list.
                structured_states[ident] += 1
                continue
            probabilities = state_probabilities(assignment["distribution"])
            if not probabilities or abs(sum(p for _, p in probabilities) - 1) > 1e-8:
                raise ValueError("Probabilities do not sum to one for " + ident)
            for value, probability in probabilities:
                if not 0 <= probability <= 1:
                    raise ValueError("Invalid probability")
                key = ident + ":" + state_key(value)
                control = controls[key]
                control["eligible"] += 1
                control["expected"] += probability
                control["variance"] += probability * (1 - probability)
                control["observed"] += int(type(value) is type(assignment["value"]) and value == assignment["value"])
        for missing in row["components"]["unavailable"]:
            unavailable[missing["id"] + ": " + missing["reason"]] += 1
    for control in controls.values():
        difference = control["observed"] - control["expected"]
        control["difference"] = difference
        control["standardized_difference"] = difference / math.sqrt(control["variance"]) if control["variance"] > 0 else None
        # A deliberately conservative implementation alarm, not a confidence
        # interval on true Sweden prevalence or a simultaneous hypothesis test.
        control["implementation_tolerance_count"] = max(5, 4 * math.sqrt(control["variance"]))
        control["within_implementation_tolerance"] = abs(difference) <= control["implementation_tolerance_count"]
    asset_audit = None
    if asset_results:
        from rich_household_assets import HouseholdAssetsSampler
        asset_audit = HouseholdAssetsSampler().audit(asset_results)
    return {"n": len(rows), "registry_sha256": digest(registry), "controls": dict(controls),
            "structured_inventory_rows": dict(structured_states), "household_object_unit_audit": asset_audit,
            "control_count": len(controls), "activation_counts": dict(coverage),
            "unavailable_counts": dict(unavailable), "constraint_issues": issues,
            "unknown_source_ids": sorted(unknown_sources),
            "all_within_implementation_tolerance": all(c["within_implementation_tolerance"] for c in controls.values()),
            "purpose": "Monte Carlo implementation and explicit-constraint check on proposed people before model editing.",
            "population_certified": False,
            "limits": ["Source uncertainty and definition mismatches are not captured by the Monte Carlo tolerance.",
                       "Conditional independence assumptions are not validated by reproducing their own draw probabilities.",
                       "No editor, worldbuilding or prose changes are included; those require separate transition audits."]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--size", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=2026112805)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists():
        ap.error("Choose a new output; preserve earlier audit evidence")
    rows, registry = sample_rich(args.size, args.seed)
    result = audit_rows(rows, registry)
    result["seed"] = args.seed
    write_json(args.output, result)
    print(json.dumps({k: result[k] for k in ("n", "control_count", "all_within_implementation_tolerance", "unknown_source_ids")}))
    print(json.dumps({"constraint_issues": len(result["constraint_issues"]), "output": str(args.output)}))


if __name__ == "__main__":
    main()
