"""Exact eligible target mixture implied by the existing population generator.

This follows its independence and 2024-to-2025 transport assumptions. It does
not certify them. Counts are expected synthetic-population mass, not new SCB
observations. No finite sampled cohort or selected development cases enter it.
"""
import hashlib
import math
from collections import Counter, defaultdict
from pathlib import Path

from grounded_population import work_band
from rich_personality import age_cell
from rich_personality_joint import (CROSSWALK, CROSSWALK_SHA, SCB_EDUCATION,
                                    digest, read_frozen)

VERSION = "generator-personality-target-0.1"
SOURCE_IDS = ("scb_population_2025", "scb_education_2025", "scb_occupation_2024",
              "scb_education_denominator_2024")


def implied_weights(population, education, occupations, denominators, mapping):
    population_cells, groups, fallbacks = Counter(), defaultdict(Counter), Counter()
    for row in population:
        n = float(row["population"])
        if not math.isfinite(n) or n < 0:
            raise ValueError("Invalid population weight")
        population_cells[(row["county_code"], row["age"], row["sex_code"])] += n
    for (county, age_code, sex), count in population_cells.items():
        age = 100 if age_code.startswith("100") else int(age_code)
        if not 16 <= age <= 64:
            fallbacks["outside_16_64_adapter_scope"] += count
            continue
        if sex not in ("1", "2"):
            raise ValueError("Unsupported base sex code")
        ed = education.get((county, age_code, sex))
        if ed is None:
            fallbacks["not_current_employee"] += count
            continue
        for e in ed.rows:
            mass = count * float(e[ed.weight]) / ed.total
            key = (work_band(age), sex, e["UtbildningsNiva"])
            occ = occupations.get(key)
            if occ is None:
                fallbacks["not_current_employee"] += mass
                continue
            denominator = denominators[key]
            if not 0 < occ.total <= denominator:
                raise ValueError("Incompatible employee numerator/denominator")
            fallbacks["not_current_employee"] += mass * (1 - occ.total/denominator)
            for o in occ.rows:
                # p(employee|E,X) * p(O|employee,E,X) simplifies to count/denominator.
                job_mass = mass * float(o[occ.weight]) / denominator
                mapped = mapping.get(o["Yrke2012"])
                if mapped is None:
                    fallbacks["occupation_unmapped"] += job_mass
                elif mapped["status"] != "unique_coarse_group":
                    fallbacks[mapped["status"]] += job_mass
                elif e["UtbildningsNiva"] not in SCB_EDUCATION:
                    fallbacks["education_unknown_or_nonunique"] += job_mass
                else:
                    g = mapped["possible_piaac_groups"]
                    if len(g) != 1 or g[0] not in (1, 2, 3, 4):
                        raise ValueError("Corrupt unique occupation mapping")
                    cell = f"{age_cell(age)[0]}:{sex}"
                    group = f"{SCB_EDUCATION[e['UtbildningsNiva']]}:{g[0]}"
                    groups[cell][group] += job_mass
    weights = {c: dict(sorted(g.items())) for c, g in sorted(groups.items())}
    total = sum(population_cells.values())
    eligible = sum(sum(g.values()) for g in weights.values())
    if total <= 0 or abs(eligible + sum(fallbacks.values()) - total) > total * 1e-10:
        raise ValueError("Generator target does not conserve population mass")
    return weights, {"population_total": total, "expected_eligible_count": eligible,
                     "expected_fallback_counts": dict(sorted(fallbacks.items())),
                     "target_weights_sha256": digest(weights)}


def from_population_sampler(sampler):
    mapping = read_frozen(CROSSWALK, CROSSWALK_SHA)["mapping"]
    weights, summary = implied_weights(sampler.base.rows, sampler.education,
                                      sampler.occupation, sampler.employee_denominators, mapping)
    hashes = {}
    for source_id in SOURCE_IDS:
        relative = sampler.sources[source_id]["cache_path"]
        hashes[relative] = hashlib.sha256((sampler.root / relative).read_bytes()).hexdigest()
    receipt = {"version": VERSION, **summary,
        "target_scope": "Exact implied eligible-employee mixture of grounded-population-v1: 2025 population/education and transported 2024 employment/occupation; ages16–64, unique occupation and known education",
        "source_ids": list(SOURCE_IDS), "source_input_hashes": hashes,
        "population_manifest_sha256": sampler.manifest_sha256,
        "population_code_sha256": sampler.code_sha256,
        "target_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "occupation_crosswalk_sha256": CROSSWALK_SHA,
        "calculation": "sum population(county,age,sex) * p(education|county,age,sex) * occupation_count(work_band,sex,education,occupation)/employee_population_denominator(work_band,sex,education)",
        "assumptions": ["Retains the base generator's source-year, geography, within-age-band and education/employment transport assumptions.",
            "Population weight is expected model mass, not a newly measured employee count.",
            "Independent of sample size, seed and selected cases; finite cohorts fluctuate around these probabilities.",
            "Missing/split occupation and unknown education receive no added personality relationship."]}
    return weights, receipt
