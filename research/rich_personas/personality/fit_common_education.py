"""Separate mapping-driven fit; the previously inspected test set is diagnostic."""
import hashlib
import json
from pathlib import Path

from audit_education_crosswalk import PIAAC_COMMON, audit
from fit_occupation_personality import (CELLS, PENALTIES, SOURCE_SHA256, TRAITS,
    codebook_rows, hash_bin, mse, predict, read_rows, solve_multiple, support)

HERE = Path(__file__).resolve().parent
BASE_FEATURES = ["intercept"] + [f"age_sex_{a}_{s}" for a, s in CELLS[1:]] + ["education_common_1", "education_common_2"]
FEATURES = BASE_FEATURES + [f"occupation_{o}" for o in range(2, 5)]


def design(cell, education, occupation):
    if cell not in CELLS or education not in (0, 1, 2) or occupation not in (1, 2, 3, 4):
        raise ValueError("Unsupported common-education design")
    return [1.] + [float(cell == c) for c in CELLS[1:]] + [float(education == e) for e in (1, 2)] + [float(occupation == o) for o in (2, 3, 4)]


def fit(rows, penalty=0, with_occupation=True, weight_index=0):
    n = len(FEATURES if with_occupation else BASE_FEATURES)
    total = sum(r["weights"][weight_index] for r in rows)
    if total <= 0:
        raise ValueError("Empty weighted design")
    gram, rhs = [[0.] * n for _ in range(n)], [[0.] * 5 for _ in range(n)]
    for r in rows:
        w = r["weights"][weight_index] / total
        active = [i for i, v in enumerate(r["x"][:n]) if v]
        for i in active:
            for j in active:
                gram[i][j] += w
            for t in range(5):
                rhs[i][t] += w * r["y"][t]
    for i in range(len(BASE_FEATURES), n):
        gram[i][i] += penalty
    beta = solve_multiple(gram, rhs)
    if max(abs(sum(gram[i][j] * beta[j][t] for j in range(n)) - rhs[i][t]) for i in range(n) for t in range(5)) > 1e-8:
        raise ValueError("Weighted normal equations not satisfied")
    return beta


def main():
    mapping = audit()
    rows, excluded = read_rows()
    for r in rows:
        r["common_education"] = PIAAC_COMMON[r["education"]]
        r["x"] = design(tuple(map(int, r["cell"].split(":"))), r["common_education"], r["occupation"])
    train = [r for r in rows if hash_bin("occupation-test", r["id"]) != 0]
    test = [r for r in rows if hash_bin("occupation-test", r["id"]) == 0]
    crossval = []
    for penalty in PENALTIES:
        losses = []
        for fold in range(5):
            fitting = [r for r in train if hash_bin("occupation-fold", r["id"]) != fold]
            validating = [r for r in train if hash_bin("occupation-fold", r["id"]) == fold]
            losses.append(sum(mse(validating, fit(fitting, penalty))) / 5)
        crossval.append({"penalty": penalty, "fold_loss": losses, "mean_loss": sum(losses) / 5})
    selected = min(crossval, key=lambda r: (r["mean_loss"], -r["penalty"]))["penalty"]
    base_error, full_error = mse(test, fit(train, with_occupation=False)), mse(test, fit(train, selected))
    beta = fit(rows, selected)
    flat = [v for line in beta for v in line]
    replicas = [fit(rows, selected, weight_index=i) for i in range(1, 81)]
    diffs = [[v - flat[k] for k, v in enumerate([v for line in b for v in line])] for b in replicas]
    factor = 1 / (80 * (1 - .3) ** 2)
    covariance = [[factor * sum(d[i] * d[j] for d in diffs) for j in range(len(flat))] for i in range(len(flat))]
    total = sum(r["weights"][0] for r in rows)
    residual = [[0.] * 5 for _ in range(5)]
    for r in rows:
        e = [a - b for a, b in zip(r["y"], predict(r, beta))]
        for i in range(5):
            for j in range(5):
                residual[i][j] += r["weights"][0] / total * e[i] * e[j]
    source_support = {}
    for education in range(3):
        for occupation in range(1, 5):
            weights = [r["weights"][0] for r in rows if r["common_education"] == education and r["occupation"] == occupation]
            source_support[f"{education}:{occupation}"] = {"n": len(weights), "weight": sum(weights),
                "kish_effective_n": sum(weights) ** 2 / sum(w*w for w in weights) if weights else 0}
    paths = [Path(__file__), HERE / "fit_occupation_personality.py", HERE / "audit_education_crosswalk.py", HERE / "COMMON_EDUCATION_PLAN_2026-11-29.md"]
    out = {"version": "piaac-occupation-common-education-0.1", "active": False,
        "source_sha256": SOURCE_SHA256, "source_url": "https://webfs.oecd.org/piaac/cy2-puf-data/CSV/prgswep2.csv",
        "code_and_plan_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        "education_mapping": mapping, "codebook_rows": codebook_rows(),
        "scope": "Complete-case Swedish current employees age 16–65, PIAAC 2023",
        "traits": list(TRAITS), "features": FEATURES, "n": len(rows), "excluded_by_first_reason": excluded,
        "support": support(rows), "education_occupation_support": source_support,
        "split": {"n_train": len(train), "n_test": len(test),
            "qualification": "Same previously inspected partition; reused diagnostic, not independent acceptance",
            "rule": "sha256('occupation-test:'+SEQID) modulo 5 == 0"},
        "cross_validation": crossval, "selected_penalty": selected,
        "reused_test_mse": {"without_occupation": base_error, "with_occupation": full_error,
            "mean_gain_fraction": 1 - sum(full_error) / sum(base_error)},
        "coefficients": beta, "replicate_coefficients": replicas,
        "coefficient_covariance": covariance, "coefficient_covariance_order": "feature-major, trait-minor",
        "variance_method": {"method": "Fay BRR", "replicates": 80, "fay": .3, "factor": factor},
        "residual_covariance": residual,
        "limitations": ["Mapping-driven coarsening changes the adjustment set; not the old six-category estimator.",
            "Cross-sectional association, not causation; category alignment does not remove survey/register differences.",
            "Fixed-penalty BRR excludes model-selection, nonresponse, instrument and transport uncertainty.",
            "Additive contrasts and pooled residual covariance; no directly fitted BFAS aspect effects.",
            "Production activation and fresh complete-portrait acceptance remain pending."]}
    target = HERE / "piaac_common_education_fit_2026-11-29.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"n": len(rows), "penalty": selected, "reused_test": out["reused_test_mse"], "output": str(target)}))


if __name__ == "__main__":
    main()
