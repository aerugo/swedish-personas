"""Offline evidence reconciliation. No sampling, inference or production mutation.

Read frozen primary JSON-stat cells and the existing YREG/education inputs;
write a research-only numerical artifact. Run from any working directory.
"""
from collections import Counter, defaultdict
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = HERE / "reconciliation_raw"
ELLEN = "5e6796c4314fd859f227f284093c52db"
OCC = ROOT / "data/scb/occupation4_by_education_age_sex_2024.csv"
POP = ROOT / "data/grounded_sources/education_national_2024_raw.json"
SAMPLED = ROOT / "artifacts/rich/gemma_family23_check/sampled.json"
STATUS_CODES = {
    "annual": ["000002NT", "000002NM", "000002NR", "000002NP", "000002NQ", "000002NO", "000002NU"],
    "monthly_final": ["00000253", "000001ZW", "00000201", "000001ZZ", "00000200", "000001ZY", "0000027N"],
    "monthly_preliminary_revised": ["000006HI", "000004YH", "000006IE", "000006IF", "000006IG", "000006IH", "000006I8"],
}
STATUS_NAMES = ["employed", "registered_unemployed", "student", "pensioner", "sickness_benefit_status", "other", "total"]
WORK_FILES = {
    "annual": "TAB3205_2024_data.json",
    "monthly_final": "TAB3163_2024_data.json",
    "monthly_preliminary_revised": "TAB2606_2024_2025_data.json",
}
STATUS_FILES = {
    "annual": "TAB3200_reconciliation_data.json",
    "monthly_final": "TAB2948_reconciliation_data.json",
    "monthly_preliminary_revised": "TAB6260_reconciliation_data.json",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return str(Path(path).resolve().relative_to(ROOT))


def read_json(path):
    return json.loads(Path(path).read_text())


def band_ages(band):
    lo, hi = band.split("-")
    return range(int(lo), int(hi) + 1)


def jsonstat(path):
    data = read_json(path)
    assert data["class"] == "dataset" and data["version"] == "2.0"
    codes = []
    for dimension, size in zip(data["id"], data["size"]):
        index = data["dimension"][dimension]["category"]["index"]
        assert sorted(index.values()) == list(range(size))
        codes.append(sorted(index, key=index.get))
    assert len(data["value"]) == math.prod(data["size"])
    observations = []
    for index, coordinate in enumerate(itertools.product(*codes)):
        value = data["value"][index]
        assert value is None or type(value) is int and value >= 0
        observations.append({"coordinates": dict(zip(data["id"], coordinate)),
                             "value": value, "flat_index": index,
                             "source_status": data.get("status", {}).get(str(index))})
    return data, observations


def grouped_source(path, measurement):
    data, observations = jsonstat(path)
    groups = defaultdict(dict)
    for observation in observations:
        c = observation["coordinates"]
        assert c["Region"] == "00" and c["Fodelseregion"] == "tot"
        key = (c["Kon"], c["Alder"], c["Tid"])
        assert c[measurement] not in groups[key]
        groups[key][c[measurement]] = observation
    return data, groups


def build():
    # Download receipts bind response bytes, not only derived values.
    download_receipt = read_json(RAW / "data_download_receipt.json")
    for receipt in download_receipt:
        assert sha(RAW / receipt["file"]) == receipt["sha256"]
    manifest = read_json(ROOT / "data/grounded_sources/manifest.json")
    for path in (OCC, POP):
        assert sha(path) == manifest["files"][rel(path)]

    yreg = Counter()
    yreg_rows = list(csv.DictReader(OCC.open()))
    assert len({row["Yrke2012"] for row in yreg_rows}) == 430
    assert len({row["UtbNivaSun2020"] for row in yreg_rows}) == 8
    for row in yreg_rows:
        assert row["Tid"] == "2024"
        yreg[(row["Kon"], row["Alder"], row["UtbNivaSun2020"])] += int(row["count"])
    pop = Counter()
    population_rows = read_json(POP)["data"]
    for row in population_rows:
        region, education, age, sex, year = row["key"]
        assert region == "00" and year == "2024"
        pop[(sex, int(age.rstrip("+")), education)] += int(row["values"][0])

    def population(sex, band):
        return sum(n for (s, age, _), n in pop.items() if s == sex and age in band_ages(band))

    def employees(sex, band):
        selected = set(band_ages(band))
        rows = [(s, a, e, n) for (s, a, e), n in yreg.items()
                if s == sex and set(band_ages(a)) <= selected]
        assert set().union(*(set(band_ages(a)) for _, a, _, _ in rows)) == selected
        return sum(n for _, _, _, n in rows)

    workers, statuses = {}, {}
    source_cells = 0
    for series, filename in WORK_FILES.items():
        data, groups = grouped_source(RAW / filename, "Yrkesstallning")
        source_cells += math.prod(data["size"])
        workers[series] = groups
    status_vectors = []
    for series, filename in STATUS_FILES.items():
        data, groups = grouped_source(RAW / filename, "ContentsCode")
        source_cells += math.prod(data["size"])
        statuses[series] = {}
        for (sex, age, period), observations in groups.items():
            values = {name: observations[code]["value"]
                      for name, code in zip(STATUS_NAMES, STATUS_CODES[series])}
            statuses[series][sex, age, period] = values
            complete = all(values[name] is not None for name in STATUS_NAMES)
            vector = {"series": series, "sex_code": sex, "age_band": age, "reference_period": period,
                      "source_path": rel(RAW / filename), "source_coordinates": observations,
                      "counts": values, "complete_six_state_vector": complete,
                      "six_state_sum_minus_total": sum(values[n] for n in STATUS_NAMES[:-1]) - values["total"] if complete else None,
                      "population_2024_education_sum": population(sex, age),
                      "published_total_minus_2024_population": values["total"] - population(sex, age)}
            status_vectors.append(vector)

    comparisons = []
    for series, groups in workers.items():
        for (sex, age, period), observations in groups.items():
            if age not in ("16-64", "25-54"):
                continue  # BAS 15–24 is not YREG 16–24.
            counts = {k: observation["value"] for k, observation in observations.items()}
            y = employees(sex, age)
            p = population(sex, age)
            if age == "16-64":
                stat = statuses[series][sex, age, period]
                method = "direct_published_age_cell"
            else:
                parts = [statuses[series][sex, b, period]
                         for b in ("25-29", "30-34", "35-39", "40-44", "45-49", "50-54")]
                stat = {key: sum(part[key] for part in parts) for key in STATUS_NAMES}
                method = "sum_six_disjoint_five_year_age_cells; additional disclosure perturbations retained"
            comparisons.append({"series": series, "sex_code": sex, "age_band": age,
                "reference_period": period, "source_path": rel(RAW / WORK_FILES[series]),
                "worker_source_coordinates": observations, "worker_counts": counts,
                "worker_parts_minus_total": counts["ANST"] + counts["EGAB"] + counts["EGFÖR"] - counts["TOT"],
                "yreg_2024_count": y, "population_2024_education_sum": p,
                "anst_minus_yreg": counts["ANST"] - y,
                "anst_plus_egab_minus_yreg": counts["ANST"] + counts["EGAB"] - y,
                "bas_employed_minus_yreg": stat["employed"] - y,
                "bas_employed_minus_worker_total": stat["employed"] - counts["TOT"],
                "status_counts": stat, "status_aggregation": method,
                "population_frame_count_minus_2024_denominator": stat["total"] - p,
                "yreg_per_2024_population": y / p,
                "bas_employed_per_own_published_population": stat["employed"] / stat["total"]})

    # Demonstrate the current within-band transport mathematically on its source
    # population, without generating synthetic people or changing any draw.
    age_allocation = []
    for sex in ("1", "2"):
        for age_band in ("16-19", "20-24"):
            terms = []
            for education in sorted({e for s, a, e in pop if s == sex and a in range(16, 25)}):
                denominator = sum(pop[sex, a, education] for a in range(16, 25))
                n = sum(pop[sex, a, education] for a in band_ages(age_band))
                numerator = yreg[sex, "16-24", education]
                if denominator == 0:
                    assert n == numerator == 0
                    continue
                terms.append({"education_code": education, "age_band_population": n,
                    "source_16_24_yreg_count": numerator, "source_16_24_population": denominator,
                    "current_probability": numerator / denominator,
                    "expected_yreg_count_under_current_age_transport": n * numerator / denominator})
            expected = sum(t["expected_yreg_count_under_current_age_transport"] for t in terms)
            actual = statuses["annual"][sex, age_band, "2024"]
            age_allocation.append({"sex_code": sex, "age_band": age_band, "education_terms": terms,
                "current_model_expected_yreg_count_on_2024_population": expected,
                "bas_annual_2024_all_employed_count": actual["employed"],
                "expected_yreg_minus_bas_all_employed": expected - actual["employed"],
                "expected_yreg_rate": expected / population(sex, age_band),
                "bas_all_employed_rate": actual["employed"] / actual["total"],
                "interpretation": "Deterministic implication of current probabilities on the 2024 education population; not an observed exact-age employee count, sample outcome or 2025 estimate."})
        assert math.isclose(sum(v["current_model_expected_yreg_count_on_2024_population"] for v in age_allocation if v["sex_code"] == sex), employees(sex, "16-24"))

    sample = read_json(SAMPLED)
    index, ellen = next((i, row) for i, row in enumerate(sample) if row["id"] == ELLEN)
    assignments = ellen["base"]["grounded_dossier"]["assignments"]
    trace = []
    chosen = {}
    for attribute in ("education", "employee_register_member", "occupation", "industry"):
        i, assignment = next((i, a) for i, a in enumerate(assignments) if a["attribute"] == attribute)
        chosen[attribute] = assignment
        trace.append({"path": rel(SAMPLED), "pointer": f"/{index}/base/grounded_dossier/assignments/{i}", "assignment": assignment})
    live_data, live_rows = jsonstat(RAW / "TAB4447_ellen_cell_data.json")
    source_cells += 1
    assert len(live_rows) == 1 and live_rows[0]["value"] == chosen["occupation"]["numerator"] == 124
    employee = chosen["employee_register_member"]
    assert employee["numerator"] == yreg["2", "16-24", "2"] == 60264
    denominator = sum(pop["2", a, "2"] for a in range(16, 25))
    assert employee["denominator"] == denominator == 205488
    implied = [{"age": age, "population_women_education_2": pop["2", age, "2"],
                "implied_fraction_of_124": pop["2", age, "2"] / denominator,
                "implied_count_of_124": 124 * pop["2", age, "2"] / denominator}
               for age in range(16, 25)]

    annual = [c for c in comparisons if c["series"] == "annual"]
    assert len(annual) == 4 and len(comparisons) == 28 and source_cells == 1345
    assert len(status_vectors) == 168
    inputs = [p for p in RAW.iterdir() if p.is_file()] + [OCC, POP, SAMPLED,
        ROOT / "data/grounded_sources/manifest.json", ROOT / "src/grounded_population.py",
        HERE / "raw/TAB3200_metadata.json", HERE / "raw/yreg_2024_definition.html", Path(__file__)]
    result = {
        "schema_version": "bas-yreg-reconciliation-evidence-0.1",
        "status": "RESEARCH_ONLY_NOT_ACTIVATED",
        "as_of": "2026-11-29",
        "conclusion": "Aligned annual2024 ANST+EGAB agrees numerically with YREG at four shared margins; this is not proof of identical individuals. Finer age allocation and unobserved education/status/worker joints still require a versioned foundation change.",
        "source_frames": {
            "yreg_2024": {"activity": "November2024", "residents": "2024-12-31", "ages": "16–69", "includes": "employees and own-AB entrepreneurs", "excludes": "Nordic income recipients", "missing_occupation": "0002 retained"},
            "bas_annual": {"activity": "November with documented second-step annual income classification", "residents": "December31", "source_year": 2024, "not": "mean of monthly stocks"},
            "bas_monthly_final": {"activity": "reference month plus documented register rules", "residents": "end of reference month", "source_year": 2024},
            "bas_monthly_preliminary_revised": {"activity": "reference month plus documented lagged register rules", "residents": "end of preceding month", "source_years": [2024, 2025]},
            "comparison_limit": "Differences between series jointly reflect frame, reference timing and production/revision methods; this artifact does not assign causal shares to these factors."},
        "annual_shared_margin_comparisons": annual,
        "all_worker_series_comparisons": comparisons,
        "status_vectors": status_vectors,
        "within_youngest_band_transport": age_allocation,
        "alternative_age_tables_inspected": read_json(RAW / "alternative_age_table_inspection.json"),
        "recommended_foundation": {
            "proposed_version": "population-foundation-bas-yreg-0.1", "activation": False,
            "aligned_source_anchor": "BAS2024 annual register + YREG2024 +2024 education population; any transport to target2025 separately declared",
            "measurement_axes": ["hierarchical_register_activity_status", "main_worker_type", "occupation_register_coverage", "occupation_code_or_unknown", "current_study_activity_if_separately_observed"],
            "joint_estimation": "Fit a nonnegative age×education×status/worker joint using population and BAS age margins, with the existing YREG education mix as an explicit prior/constraint where compatible. Retain uncertainty from unmeasured joints; do not independently sample BAS into old employee=false.",
            "occupation_assignment": "Condition occupation on the reconciled covered-worker draw, preserving unknown0002. Broad16–24 occupation proportions remain a declared transport until a finer-age occupational source is obtained; constrain overall youth employment first, without banning roles by age.",
            "archive_policy": "New version and new cohorts only; never retroactively alter current samples, statistical receipts or portraits.",
            "acceptance_needed": ["Compatible nonnegative marginals with recorded disclosure-control adjustments, not clipped negative residuals", "Youngest-band employment no greater than BAS employment after stated tolerances", "Document the worker-class/Nordic coverage crosswalk before treating covered employment as an exact observed class", "Report education/occupation and age/status deviations separately; exact multiway joint not claimed", "Explicit unavailable states outside source ages and for incomplete vectors"]},
        "ellen_trace": {"id": ELLEN, "name": ellen["base"]["name"], "age": 17,
            "sample_index": index, "source_pool_index": ellen["index"], "assignments": trace,
            "live_primary_recheck": {"path": rel(RAW / "TAB4447_ellen_cell_data.json"), "observation": live_rows[0]},
            "joint_role_probability_in_current_education_cell": 124 / denominator,
            "implied_age_allocation_if_applied_to_2024_source_population": implied,
            "not_observed": "No exact17 occupation rate or hours, seniority, tenure, employer size, managerial authority, concurrent study or job permanence is established. An SSYK group is not an individualized job title. Nothing here proves a17-year-old cannot hold this role.",
            "transport": "2025 exact-age county education; 2024 national16–24 age-band employee and occupation conditional; industry from a separate occupation×age-band×sex margin."},
        "remaining_constraints": [
            "Never subtract ANST alone from YREG or count EGAB twice.",
            "Nordic-income exclusion remains a documented universe difference; aggregate agreement does not establish membership equivalence or a separately measured Nordic residual.",
            "BAS worker15–24 is not YREG16–24: no direct youngest worker-type subtraction was computed.",
            "Missing unemployment in65–69 remains null; no zero filling or residual closure.",
            "No annual six-state × fine-age × education joint was obtained in the inspected tables; optional future estimation must be labelled as a model, not an observed cell.",
            "AB/sole-proprietor main worker type, register status and full-time work/study/income/diagnosis are different measurements.",
            "Current 2025 samples and archived receipts are unchanged. Current employee probabilities cannot be retained exactly while matching finer BAS age employment margins."],
        "validation": {"new_primary_numeric_cells": source_cells, "download_receipts_hash_checked": len(download_receipt),
            "shared_worker_series_comparisons": len(comparisons), "annual_shared_comparisons": len(annual),
            "annual_anst_plus_egab_minus_yreg_range": [min(x["anst_plus_egab_minus_yreg"] for x in annual), max(x["anst_plus_egab_minus_yreg"] for x in annual)],
            "status_vectors": len(status_vectors), "incomplete_status_vectors": sum(not v["complete_six_state_vector"] for v in status_vectors),
            "yreg_partition_integrity": "All430 occupation categories including unknown0002 and all8 education categories are summed exactly once; no overlapping age bands.",
            "jsonstat_indexing": "Published dimension/category indices; last dimension fastest; source flat indices retained.",
            "scope": "Numerical/source verification, not a validated joint synthetic-population model or literary assessment."},
        "source_sha256": {rel(p): sha(p) for p in sorted(set(inputs))},
    }
    return result


if __name__ == "__main__":
    result = build()
    path = HERE / "bas_yreg_reconciliation.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"file": rel(path), "sha256": sha(path), "validation": result["validation"]}, ensure_ascii=False))
