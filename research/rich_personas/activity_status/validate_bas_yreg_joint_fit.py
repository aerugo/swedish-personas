"""Bounded offline numerical checks for the research-only joint-fit prototype."""
import hashlib
import json
from pathlib import Path

import fit_bas_yreg_joint as fit

HERE = Path(__file__).resolve().parent


def main():
    checks = []

    def check(name, condition, detail=None):
        checks.append({"check": name, "passed": bool(condition), **({"detail": detail} if detail is not None else {})})
        if not condition:
            raise AssertionError(name)

    first = fit.build()
    second = fit.build()
    encode = lambda value: (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    check("Repeated actual-data fits are byte-identical", encode(first) == encode(second))
    check("All real margins reconstructed below one-millionth person", max(first["validation"]["maximum_absolute_margin_errors"].values()) < 1e-6, first["validation"]["maximum_absolute_margin_errors"])
    check("Actual source population and seven-state counts are nonnegative and finite", first["validation"]["no_negative_or_nonfinite_cells"])
    for row in first["estimated_exact_age_joint"]:
        if row["population"]:
            check("Conditional probability normalization:" + str((row["sex_code"], row["age"], row["education_code"])), abs(sum(row["estimated_probabilities"].values()) - 1) < 1e-10)
        else:
            check("Zero population has no invented conditional:" + str((row["sex_code"], row["age"], row["education_code"])), row["estimated_probabilities"] is None and sum(row["estimated_counts"].values()) == 0)
    check("Unknown education retained", sum(r["education_code"] == "US" for r in first["estimated_exact_age_joint"]) == 98)
    check("Incomplete65–69 source vectors remain unfitted/null", len(first["retained_unfitted"]) == 2 and all(r["fitted"] is False and r["observed_counts_retained"]["registered_unemployed"] is None for r in first["retained_unfitted"]))
    check("Research-only artifact remains inactive", first["activation_status"] == "RESEARCH_ONLY_NOT_ACTIVATED")
    for sex, expected in (("1", 65409), ("2", 83367)):
        row = next(t for t in first["observed_margin_targets_and_adjustments"] if t["sex_code"] == sex and t["age_band"] == "16-19")
        check("Derived youth covered target:" + sex, row["fitted_state_targets"]["yreg_covered_employed"] == expected and expected < row["normalized_activity_counts"]["employed"])

    # Small genuinely constrained table: zero-support categories are retained;
    # feasible and impossible margins must lead to different outcomes.
    populations = {(g, e): 0.0 for g in (0, 1) for e in fit.EDUCATION}
    populations.update({(0, "1"): 30., (1, "1"): 70., (0, "2"): 70., (1, "2"): 30.})
    coverage = {e: 0.0 for e in fit.EDUCATION}
    coverage.update({"1": 40., "2": 60.})
    values, diag = fit.fit_youth(populations, coverage, 40.)
    check("Toy fit respects changed age target", abs(sum(values[0, e, 0] for e in fit.EDUCATION) - 40) < 1e-6)
    check("Toy fit respects fixed education margins", all(abs(sum(values[g, e, 0] for g in (0, 1)) - coverage[e]) < 1e-6 for e in fit.EDUCATION))
    check("Toy zero-population support remains zero", all(values[g, e, k] == 0 for g in (0, 1) for e in fit.EDUCATION[2:] for k in (0, 1)))
    rejected = False
    try:
        fit.fit_youth(populations, coverage, 29.)
    except ValueError:
        rejected = True
    check("Impossible age target rejected rather than clipped", rejected)
    rejected = False
    try:
        fit.fit_youth(populations, {**coverage, "1": 101.}, 40.)
    except ValueError:
        rejected = True
    check("Impossible education numerator rejected rather than normalized", rejected)

    for path, expected in first["source_sha256"].items():
        check("Source hash:" + path, fit.digest(fit.ROOT / path) == expected)
    output = HERE / "bas_yreg_joint_fit.json"
    output.write_bytes(encode(first))
    report = {"schema_version": "bas-yreg-joint-fit-validation-0.1", "status": "passed_bounded_numerical_checks",
        "command": ".venv/bin/python research/rich_personas/activity_status/validate_bas_yreg_joint_fit.py",
        "checks_count": len(checks), "checks_passed": sum(x["passed"] for x in checks), "checks": checks,
        "actual_data_validation": first["validation"], "source_sha256": first["source_sha256"],
        "artifact_sha256": fit.digest(output), "validation_script_sha256": fit.digest(__file__),
        "limits": "Numerical feasibility and replay checks do not validate the unobserved joint assumptions, exact-age occupation distribution, individual universe crosswalk or transport to2025. No new people sampled."}
    fit.dump(HERE / "joint_fit_validation.json", report)
    print(json.dumps({k: report[k] for k in ("status", "checks_count", "checks_passed", "actual_data_validation", "artifact_sha256")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
