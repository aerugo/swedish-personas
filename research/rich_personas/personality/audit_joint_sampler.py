"""Reproducible numeric-only target/uncertainty audit, without inference calls."""
import bisect
import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
import rich_personality as broad
import rich_personality_aspects as aspects
from rich_personality_joint import (JointPersonalitySampler, CROSSWALK, CROSSWALK_SHA,
    FIT, FIT_SHA, SCB_EDUCATION, digest, read_frozen)

N = 100_000
ASPECT_N = 5_000
SEED = 2026112993
AGE = {"16-24": 1, "25-29": 2, "30-34": 2, "35-39": 3, "40-44": 3,
       "45-49": 4, "50-54": 4, "55-59": 5, "60-64": 5}


def targets():
    crosswalk = read_frozen(CROSSWALK, CROSSWALK_SHA)
    source = ROOT / "data/scb/occupation4_by_education_age_sex_2024.csv"
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    if sha != crosswalk["employee_table_sha256"]:
        raise ValueError("SCB target source changed")
    groups, excluded, included = defaultdict(Counter), Counter(), 0
    with source.open() as stream:
        for row in csv.DictReader(stream):
            n = float(row["count"])
            if n < 0 or not math.isfinite(n):
                raise ValueError("Invalid target count")
            if not n:
                continue
            age = AGE.get(row["Alder"])
            if age is None:
                excluded["outside_complete_16_64_age_bins"] += n
                continue
            mapping = crosswalk["mapping"].get(row["Yrke2012"])
            if not mapping or mapping["status"] != "unique_coarse_group":
                excluded[mapping["status"] if mapping else "occupation_unmapped"] += n
                continue
            education = SCB_EDUCATION.get(row["UtbNivaSun2020"])
            if education is None:
                excluded["education_unknown"] += n
                continue
            if row["Kon"] not in ("1", "2"):
                raise ValueError("Unexpected registered sex")
            group = f"{education}:{mapping['possible_piaac_groups'][0]}"
            groups[f"{age}:{row['Kon']}"][group] += n
            included += n
    groups = {c: dict(sorted(g.items())) for c, g in sorted(groups.items())}
    return groups, {"source_sha256": sha, "included_employee_count": included,
        "excluded_by_first_reason": dict(excluded), "target_weights": groups,
        "scope": "SCB 2024 employee extract, ages16–64, known education, unique SSYK→PIAAC coarse mapping; not the 2025 generated persona distribution"}


class Moments:
    def __init__(self, n):
        self.n, self.total = n, 0
        self.sums, self.cross = [0.] * n, [[0.] * n for _ in range(n)]
        self.low, self.high, self.clipped = [0] * n, [0] * n, [0] * n

    def add(self, row):
        self.total += 1
        for i in range(self.n):
            self.sums[i] += row[i]
            self.low[i] += row[i] <= -1.5
            self.high[i] += row[i] >= 1.5
            self.clipped[i] += abs(row[i]) >= 3
            for j in range(self.n):
                self.cross[i][j] += row[i] * row[j]

    def result(self):
        mean = [v / self.total for v in self.sums]
        covariance = [[self.cross[i][j] / self.total - mean[i] * mean[j] for j in range(self.n)] for i in range(self.n)]
        return {"n": self.total, "mean": mean, "covariance": covariance,
                "fraction_at_or_below_minus1_5": [v/self.total for v in self.low],
                "fraction_at_or_above_1_5": [v/self.total for v in self.high],
                "fraction_at_or_beyond_3": [v/self.total for v in self.clipped]}


def main():
    weights, target = targets()
    print(json.dumps({"target": {k:v for k,v in target.items() if k != "target_weights"}}), flush=True)
    pairs, cumulative, total = [], [], 0
    for cell, groups in weights.items():
        for group, weight in groups.items():
            pairs.append((cell, group))
            total += weight
            cumulative.append(total)
    rng = random.Random(f"joint-target:{SEED}")
    cohort = [pairs[bisect.bisect_right(cumulative, rng.random()*total)] for _ in range(N)]
    moments, aspect_model = broad.load_model(), aspects.load_model()
    output = {"version": "joint-personality-numeric-audit-0.1", "production_active": False,
        "scope": "Numeric conditional-sampler development evidence; not generated biographies or prose acceptance",
        "n": N, "aspect_subsample_n": ASPECT_N, "seed": SEED, "target": target,
        "fit_file_sha256": FIT_SHA, "crosswalk_file_sha256": CROSSWALK_SHA,
        "cohort_cells_sha256": digest(cohort), "source_order": list(broad.SOURCE_TRAITS),
        "aspect_order": list(aspects.ASPECTS), "scenarios": {}, "parameter_uncertainty": {}}
    for strength in (0, .5, 1):
        sampler = JointPersonalitySampler(weights, strength=strength, target_scope=target["scope"])
        cell_stats = {k: Moments(5) for k in weights}
        raw_stats, rounded_stats, aspect_stats = Moments(5), Moments(5), Moments(10)
        by_occupation = {str(o): Moments(5) for o in range(1, 5)}
        aspect_patterns = Counter()
        for index, (cell, group) in enumerate(cohort):
            raw = sampler.latent(cell, group, SEED, f"joint-audit-{index}")
            cell_stats[cell].add(raw)
            raw_stats.add(raw)
            rounded = [(round(max(20, min(80, 50+10*v))) - 50)/10 for v in raw]
            rounded_stats.add(rounded)
            by_occupation[group.split(":")[1]].add(rounded)
            if index < ASPECT_N:
                converted = list(rounded)
                converted[4] *= -1
                domains = {name: round(50+10*v) for name,v in zip(broad.TRAITS, converted)}
                scores = aspects.conditional_aspects(domains, f"joint-aspect-audit:{SEED}:{index}", aspect_model)
                aspect_stats.add([(scores[name]-50)/10 for name in aspects.ASPECTS])
                aspect_patterns["industrious_at_least60_orderly_at_most40"] += scores["industriousness"] >= 60 and scores["orderliness"] <= 40
                aspect_patterns["industrious_and_orderly_at_least60"] += scores["industriousness"] >= 60 and scores["orderliness"] >= 60
                aspect_patterns["assertive_at_least60_enthusiastic_at_most40"] += scores["assertiveness"] >= 60 and scores["enthusiasm"] <= 40
        checks = {}
        for cell, stats in cell_stats.items():
            result, calibration = stats.result(), sampler.cells[cell]
            group_weights = calibration["group_weights"]
            denom = sum(group_weights.values())
            analytic_mean = max(abs(sum(group_weights[k]*calibration["offsets"][k][i] for k in group_weights)/denom) for i in range(5))
            analytic_cov = max(abs(calibration["residual_covariance"][i][j]+calibration["between_covariance"][i][j]-calibration["target_covariance"][i][j]) for i in range(5) for j in range(5))
            if analytic_mean > 1e-10 or analytic_cov > 1e-10:
                raise ValueError("Analytic target calibration failed")
            checks[cell] = {"n": result["n"], "analytic_mean_error": analytic_mean,
                "analytic_covariance_error": analytic_cov,
                "max_observed_mean_error": max(abs(a-b) for a,b in zip(result["mean"], moments["cells"][cell]["mean"])),
                "max_observed_covariance_error": max(abs(result["covariance"][i][j]-moments["cells"][cell]["covariance"][i][j]) for i in range(5) for j in range(5)),
                "max_observed_mean_standard_errors": max(abs(a-b)/math.sqrt(moments["cells"][cell]["covariance"][i][i]/result["n"])
                    for i,(a,b) in enumerate(zip(result["mean"], moments["cells"][cell]["mean"]))),
                "min_individual_residual_variance_fraction": min(calibration["residual_covariance"][i][i]/calibration["target_covariance"][i][i] for i in range(5)),
                "observed": result}
        output["scenarios"][str(strength)] = {"receipt": sampler.receipt, "cell_checks": checks,
            "raw_source_order": raw_stats.result(), "rounded_source_order": rounded_stats.result(),
            "rounded_by_occupation": {k:v.result() for k,v in by_occupation.items()},
            "aspects": aspect_stats.result(), "aspect_patterns": dict(aspect_patterns)}
        print(json.dumps({"strength": strength, "max_mean_error": max(c["max_observed_mean_error"] for c in checks.values()),
            "max_covariance_error": max(c["max_observed_covariance_error"] for c in checks.values()),
            "minimum_residual_fraction": min(c["min_individual_residual_variance_fraction"] for c in checks.values()),
            "aspect_patterns": dict(aspect_patterns)}), flush=True)
    successes, failures = [], []
    for seed in range(2026112900, 2026113000):
        try:
            sampler = JointPersonalitySampler(weights, strength=1, target_scope=target["scope"], parameter_seed=seed)
            successes.append({"parameter_seed": seed, "coefficient_sha256": sampler.receipt["coefficient_sha256"],
                "minimum_residual_variance_fraction": min(c["residual_covariance"][i][i]/c["target_covariance"][i][i] for c in sampler.cells.values() for i in range(5))})
        except ValueError as error:
            failures.append({"parameter_seed": seed, "error": str(error)})
    output["parameter_uncertainty"] = {"draw_count": 100, "successes": successes, "failures": failures,
        "scope": "Correlated normal approximation to fixed-penalty BRR coefficients; transport uncertainty is not included"}
    paths = [Path(__file__), ROOT/"src/rich_personality_joint.py", ROOT/"src/rich_personality.py", ROOT/"src/rich_personality_aspects.py"]
    output["code_sha256"] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    target_path = HERE / "joint_sampler_audit_2026-11-29.json"
    target_path.write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({"output": str(target_path), "parameter_failures": len(failures)}), flush=True)


if __name__ == "__main__":
    main()
