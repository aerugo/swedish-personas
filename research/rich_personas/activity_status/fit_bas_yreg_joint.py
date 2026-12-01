"""Research-only feasible activity/occupation-coverage joint, using cached2024 SCB counts.

No sampling, inference, dependency installation, or production-record mutation.
The estimated joint is not an observed table. Main worker type remains unresolved
inside occupation-covered and residual employment. Exact ages are a declared
within-source-band population transport, not an empirical employment margin.
"""
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path

import reconcile_bas_yreg as source

HERE = Path(__file__).resolve().parent
ROOT = source.ROOT
RAW = HERE / "joint_fit_raw"
VERSION = "bas-yreg-joint-fit-research-0.1"
EDUCATION = ("1", "2", "3", "4", "5", "6", "7", "US")
BANDS = ("16-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64")
STATES = ("yreg_covered_employed", "employed_outside_yreg_coverage", "registered_unemployed", "student", "pensioner", "sickness_benefit_status", "other")
ATOL = 1e-7


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def parent_band(band):
    return "16-24" if band in ("16-19", "20-24") else band


def fit_youth(populations, education_coverage, target_young):
    """IPF/KL projection of current coverage prior, with all three margins fixed.

    Variables: source age-band × education × covered/not-covered. Exact feasible
    intervals are available because only two age-bands share the YREG margin.
    """
    for e in EDUCATION:
        values = [populations[g, e] for g in (0, 1)] + [education_coverage[e]]
        if any(not math.isfinite(v) or v < 0 for v in values):
            raise ValueError("Negative or nonfinite source/model margin")
        if education_coverage[e] > populations[0, e] + populations[1, e]:
            raise ValueError("Covered education count exceeds its population")
    lows = {e: max(0.0, education_coverage[e] - populations[1, e]) for e in EDUCATION}
    highs = {e: min(populations[0, e], education_coverage[e]) for e in EDUCATION}
    feasible = sum(lows.values()) <= target_young <= sum(highs.values())
    if not feasible:
        raise ValueError("Youth covered margin infeasible: " + str((target_young, sum(lows.values()), sum(highs.values()))))
    row_targets = [target_young, sum(education_coverage.values()) - target_young]
    x = {}
    for g in (0, 1):
        for e in EDUCATION:
            denominator = populations[0, e] + populations[1, e]
            rate = education_coverage[e] / denominator if denominator else 0
            x[g, e, 0] = populations[g, e] * rate
            x[g, e, 1] = populations[g, e] * (1 - rate)

    def scale(keys, target):
        total = sum(x[k] for k in keys)
        if target == 0:
            for k in keys:
                x[k] = 0.0
        else:
            if total <= 0:
                raise ValueError("Incompatible support in positive-margin IPF")
            multiplier = target / total
            for k in keys:
                x[k] *= multiplier

    for iteration in range(1, 100001):
        for e in EDUCATION:
            scale([(g, e, 0) for g in (0, 1)], education_coverage[e])
        for g in (0, 1):
            scale([(g, e, 0) for e in EDUCATION], row_targets[g])
        for g in (0, 1):
            for e in EDUCATION:
                scale([(g, e, status) for status in (0, 1)], populations[g, e])
        row_error = max(abs(sum(x[g, e, 0] for e in EDUCATION) - row_targets[g]) for g in (0, 1))
        education_error = max(abs(sum(x[g, e, 0] for g in (0, 1)) - education_coverage[e]) for e in EDUCATION)
        population_error = max(abs(x[g, e, 0] + x[g, e, 1] - populations[g, e]) for g in (0, 1) for e in EDUCATION)
        if max(row_error, education_error, population_error) < ATOL:
            break
    else:
        raise ValueError("IPF did not converge; do not activate an approximate unfinished fit")
    bounds = []
    for e in EDUCATION:
        lo = max(lows[e], target_young - sum(highs[j] for j in EDUCATION if j != e))
        hi = min(highs[e], target_young - sum(lows[j] for j in EDUCATION if j != e))
        bounds.append({"education_code": e, "young_covered_feasible_min": lo, "young_covered_feasible_max": hi,
                       "fitted_young_covered": x[0, e, 0],
                       "interpretation": "Exact interval under retained population, youth-coverage and broad-age education margins; no unobserved education-by-age association is claimed as measured."})
    return x, {"feasible": feasible, "iterations": iteration, "method": "iterative proportional fitting / KL projection of current education-conditioned coverage prior",
               "max_population_margin_error": population_error, "max_education_coverage_margin_error": education_error,
               "max_age_coverage_margin_error": row_error, "youth_education_identification_intervals": bounds}


def build():
    manifest = source.read_json(ROOT / "data/grounded_sources/manifest.json")
    for path in (source.OCC, source.POP):
        assert digest(path) == manifest["files"][source.rel(path)]
    receipts = source.read_json(RAW / "download_receipt.json")
    for r in receipts:
        assert digest(RAW / r["file"]) == r["sha256"]
    _, workers = source.grouped_source(RAW / "TAB3205_worker_boundaries_data.json", "Yrkesstallning")
    _, boundaries = source.grouped_source(RAW / "TAB3200_status_age15_boundary_data.json", "ContentsCode")
    _, statuses_raw = source.grouped_source(source.RAW / "TAB3200_reconciliation_data.json", "ContentsCode")
    statuses = {(s, b.replace("060-", "60-")): {name: row[code]["value"] for name, code in zip(source.STATUS_NAMES, source.STATUS_CODES["annual"])}
                for (s, b, period), row in statuses_raw.items() if period == "2024"}
    pop = Counter()
    for row in source.read_json(source.POP)["data"]:
        region, e, a, s, year = row["key"]
        assert region == "00" and year == "2024"
        pop[s, int(a.rstrip("+")), e] += int(row["values"][0])
    yreg = Counter()
    occupations = list(csv.DictReader(source.OCC.open()))
    for row in occupations:
        assert row["Tid"] == "2024"
        yreg[row["Kon"], row["Alder"], row["UtbNivaSun2020"]] += int(row["count"])
    population = {(s, b, e): sum(pop[s, a, e] for a in source.band_ages(b))
                  for s in ("1", "2") for b in BANDS for e in EDUCATION}
    gap, targets, diagnostics, grouped, exact = [], [], [], [], []
    for sex in ("1", "2"):
        w = {b: {k: obs["value"] for k, obs in workers[sex, b, "2024"].items()} for b in ("16-64", "20-64", "15-24", "25-54")}
        # Difference of nested published cells, not an inaccessible microdata query.
        young = {k: w["16-64"][k] - w["20-64"][k] for k in ("ANST", "EGAB", "EGFÖR", "TOT")}
        c_young = young["ANST"] + young["EGAB"]
        c_parent = sum(yreg[sex, "16-24", e] for e in EDUCATION)
        c_old = c_parent - c_young
        boundary_e = {band: boundaries[sex, band, "2024"]["000002NT"]["value"] for band in ("15-19", "16-19", "20-24")}
        e15 = boundary_e["15-19"] - boundary_e["16-19"]
        coverage_15_gap = w["15-24"]["ANST"] + w["15-24"]["EGAB"] - c_parent
        gap.append({"sex_code": sex, "worker_source_coordinates": {b: workers[sex, b, "2024"] for b in w},
            "status_boundary_source_coordinates": {b: boundaries[sex, b, "2024"] for b in boundary_e},
            "derived_16_19_main_worker_counts": young,
            "derived_16_19_covered_candidate": c_young,
            "derived_16_19_worker_total_minus_direct_status_employed": young["TOT"] - boundary_e["16-19"],
            "derived_16_19_worker_parts_minus_direct_status_employed": sum(young[k] for k in ("ANST", "EGAB", "EGFÖR")) - boundary_e["16-19"],
            "derived_age15_all_employed": e15,
            "worker_15_24_anst_plus_ab_minus_yreg_16_24": coverage_15_gap,
            "age15_employed_minus_coverage_gap": e15 - coverage_15_gap,
            "derived_20_24_covered_candidate": c_old,
            "interpretation": "Age15 status is a difference of nested BAS cells. The worker/occupation gap is numerically compatible with that age boundary, but is not an observed age15 ANST/AB split or proof of individual YREG/BAS equivalence. Nested-cell disclosure perturbations remain visible."})
        populations = {(g, e): population[sex, BANDS[g], e] for g in (0, 1) for e in EDUCATION}
        fitted, diagnostic = fit_youth(populations, {e: yreg[sex, "16-24", e] for e in EDUCATION}, c_young)
        diagnostics.append({"sex_code": sex, **diagnostic})
        for band in BANDS:
            p = sum(population[sex, band, e] for e in EDUCATION)
            observed = statuses[sex, band]
            assert all(observed[k] is not None for k in source.STATUS_NAMES)
            source_sum = sum(observed[k] for k in source.STATUS_NAMES[:-1])
            factor = p / source_sum
            # Retain the population margin exactly; distribute its tiny discrepancy
            # proportionately across six published statuses. Log every adjustment.
            activity = {k: observed[k] * factor for k in source.STATUS_NAMES[:-1]}
            c = c_young if band == "16-19" else c_old if band == "20-24" else sum(yreg[sex, band, e] for e in EDUCATION)
            if c > activity["employed"]:
                raise ValueError("Covered employment exceeds adjusted BAS employed margin")
            state_targets = {"yreg_covered_employed": float(c),
                             "employed_outside_yreg_coverage": activity["employed"] - c,
                             **{k: activity[k] for k in source.STATUS_NAMES[1:-1]}}
            assert set(state_targets) == set(STATES)
            targets.append({"sex_code": sex, "age_band": band, "population_from_education_cells": p,
                "observed_bas_counts": observed, "six_published_status_sum": source_sum,
                "six_state_sum_minus_published_total": source_sum - observed["total"],
                "normalization_factor": factor,
                "normalized_activity_counts": activity,
                "activity_adjustments": {k: activity[k] - observed[k] for k in activity},
                "fitted_state_targets": state_targets,
                "coverage_target_origin": "derived BAS16–64 minus20–64 ANST+EGAB, with declared YREG-coverage crosswalk" if band == "16-19" else "YREG16–24 minus derived16–19 covered margin" if band == "20-24" else "sum published YREG occupation/education cells",
                "normalization_policy": "Proportional adjustment of six complete BAS states to exact sum of2024 population/education cells; published zero states remain zero. This is a modeling reconciliation, not altered source data."})
            noncovered = p - c
            for education in EDUCATION:
                pe = population[sex, band, education]
                covered = fitted[(0 if band == "16-19" else 1), education, 0] if band in BANDS[:2] else yreg[sex, band, education]
                remaining = pe - covered
                values = {"yreg_covered_employed": covered,
                          **{k: remaining * state_targets[k] / noncovered if noncovered else 0 for k in STATES[1:]}}
                if any(v < -ATOL or not math.isfinite(v) for v in values.values()):
                    raise ValueError("Invalid fitted cell")
                grouped.append({"sex_code": sex, "age_band": band, "education_code": education,
                    "population": pe, "estimated_counts": values,
                    "estimated_probabilities": {k: v / pe for k, v in values.items()} if pe else None,
                    "assignment_status": "model_prior_estimate_not_observed_joint"})
                for age in source.band_ages(band):
                    pa = pop[sex, age, education]
                    exact.append({"sex_code": sex, "age": age, "source_age_band": band, "education_code": education,
                        "population": pa, "estimated_counts": {k: v * pa / pe if pe else 0 for k, v in values.items()},
                        "estimated_probabilities": {k: v / pe for k, v in values.items()} if pa and pe else None,
                        "assignment_status": "within_source_band_age_transport_model_prior"})

    errors = {"population": 0.0, "activity": 0.0, "coverage_by_source_band_and_education": 0.0,
              "exact_age_expansion": 0.0, "downstream_occupation_cell_reconstruction": 0.0}
    for row in grouped:
        errors["population"] = max(errors["population"], abs(sum(row["estimated_counts"].values()) - row["population"]))
    for target in targets:
        rows = [r for r in grouped if r["sex_code"] == target["sex_code"] and r["age_band"] == target["age_band"]]
        for state in STATES:
            errors["activity"] = max(errors["activity"], abs(sum(r["estimated_counts"][state] for r in rows) - target["fitted_state_targets"][state]))
    for (sex, age_band, education), count in yreg.items():
        if age_band == "065-69":
            continue
        covered = sum(r["estimated_counts"]["yreg_covered_employed"] for r in grouped
                      if r["sex_code"] == sex and parent_band(r["age_band"]) == age_band and r["education_code"] == education)
        errors["coverage_by_source_band_and_education"] = max(errors["coverage_by_source_band_and_education"], abs(covered - count))
    for row in grouped:
        children = [r for r in exact if (r["sex_code"], r["source_age_band"], r["education_code"]) == (row["sex_code"], row["age_band"], row["education_code"])]
        for state in STATES:
            errors["exact_age_expansion"] = max(errors["exact_age_expansion"], abs(sum(r["estimated_counts"][state] for r in children) - row["estimated_counts"][state]))
    checked_occupations = 0
    for row in occupations:
        if row["Alder"] == "065-69":
            continue
        s, b, e, count = row["Kon"], row["Alder"], row["UtbNivaSun2020"], int(row["count"])
        total_covered = yreg[s, b, e]
        mass = sum(r["estimated_counts"]["yreg_covered_employed"] for r in grouped if r["sex_code"] == s and parent_band(r["age_band"]) == b and r["education_code"] == e)
        reconstructed = mass * count / total_covered if total_covered else 0
        errors["downstream_occupation_cell_reconstruction"] = max(errors["downstream_occupation_cell_reconstruction"], abs(reconstructed - count))
        checked_occupations += 1
    assert max(errors.values()) < 1e-6, errors
    assert len(grouped) == 160 and len(exact) == 784
    ellen = next(r for r in exact if (r["sex_code"], r["age"], r["education_code"]) == ("2", 17, "2"))
    missing = [{"sex_code": s, "age_band": b, "observed_counts_retained": values, "fitted": False,
                "reason": "Missing published unemployment; no zero replacement or automatic retirement inference."}
               for (s, b), values in statuses.items() if b == "65-69"]
    source_paths = [source.OCC, source.POP, source.RAW / "TAB3200_reconciliation_data.json",
                    source.RAW / "TAB3205_metadata.json", HERE / "raw/TAB3200_metadata.json",
                    source.RAW / "TAB4447_metadata.json", ROOT / "data/grounded_sources/manifest.json",
                    Path(source.__file__).resolve(), Path(__file__).resolve()]
    source_paths += [p for p in RAW.iterdir() if p.is_file()]
    return {"schema_version": VERSION, "activation_status": "RESEARCH_ONLY_NOT_ACTIVATED", "source_year": 2024,
        "reference_frame": "Sweden national registered population, December31; annual BAS November-based activity with its documented second-step classification",
        "fit_scope": "Registered sex1/2, ages16–64, eight education categories including unknownUS, seven activity/occupation-coverage states. No individual records or synthetic persons generated.",
        "states": list(STATES),
        "observed_vs_estimated": {
            "observed": ["Exact-age×sex×education population cells", "BAS six-state age-band×sex counts", "YREG broad-age×sex×education occupation counts", "BAS nested age-band main-worker-type counts"],
            "derived_crosswalk": ["16–19 BAS ANST+EGAB from16–64 minus20–64 is treated as an approximate covered-employment target; not a microdata identity", "20–24 covered employment is YREG16–24 less that target"],
            "model_priors": ["IPF retains current education-conditioned coverage probabilities as the minimum-information-change starting point", "Among people outside YREG coverage, remaining activity states are independent of education conditional on source age-band and sex", "Within each source age-band×sex×education cell, exact-age conditional probabilities are equal; proportional population expansion", "Occupation conditional on covered employment retains the existing broad-age×sex×education distribution"],
            "not_assigned": ["ANST versus own-AB inside covered employment", "EGFÖR versus other/Nordic coverage causes inside residual employment", "Concurrent studying, work hours, income, career tenure, diagnoses or personal motives"]},
        "worker_age_boundary_investigation": gap, "observed_margin_targets_and_adjustments": targets,
        "youth_fit_diagnostics": diagnostics, "estimated_band_joint": grouped, "estimated_exact_age_joint": exact,
        "ellen_age17_example": {"sex_code": "2", "education_code": "2", "old_covered_probability": 60264 / 205488,
            "new_modeled_covered_probability": ellen["estimated_probabilities"]["yreg_covered_employed"],
            "occupation5221_given_covered_probability_unchanged": 124 / 60264,
            "old_joint5221_probability": 124 / 205488,
            "new_modeled_joint5221_probability": ellen["estimated_probabilities"]["yreg_covered_employed"] * 124 / 60264,
            "limitation": "Illustrative probability under the new model, not a corrected assignment for Ellen and not an observed exact17 occupation rate. Her archived record is unchanged."},
        "retained_unfitted": missing,
        "other_unfitted_ages": "Under16 and70+ are outside this fit;65–69 remains explicitly incomplete. BAS under15/75+ is outside the inspected source scope.",
        "validation": {"feasible": True, "fitted_band_education_cells": len(grouped), "exact_age_education_cells": len(exact),
            "estimated_state_cells": len(exact) * len(STATES), "sex_specific_youth_fits": len(diagnostics),
            "occupation_source_cells_reconstructed": checked_occupations, "maximum_absolute_margin_errors": errors,
            "ipf_absolute_stop_tolerance": ATOL, "validation_tolerance": 1e-6,
            "maximum_absolute_bas_state_adjustment": max(abs(v) for t in targets for v in t["activity_adjustments"].values()),
            "minimum_residual_employment_target": min(t["fitted_state_targets"]["employed_outside_yreg_coverage"] for t in targets),
            "no_negative_or_nonfinite_cells": all(math.isfinite(v) and v >= 0 for r in exact for v in r["estimated_counts"].values()),
            "unfitted_incomplete_vectors": len(missing)},
        "source_sha256": {source.rel(p): digest(p) for p in sorted(set(source_paths))}}


if __name__ == "__main__":
    result = build()
    output = HERE / "bas_yreg_joint_fit.json"
    dump(output, result)
    print(json.dumps({"path": source.rel(output), "sha256": digest(output), "validation": result["validation"],
                      "ellen": result["ellen_age17_example"]}, ensure_ascii=False))
