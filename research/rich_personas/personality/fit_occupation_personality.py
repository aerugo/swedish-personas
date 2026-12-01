"""Research-only Swedish PIAAC employee/occupation joint model. No production activation."""
import csv
import hashlib
import json
import math
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

from build_piaac_model import RAW, SOURCE_SHA256, TRAITS

HERE = Path(__file__).resolve().parent
CODEBOOK = HERE / "raw/piaac-cy2-international-codebook.xlsx"
CODEBOOK_SHA = "02bb30f84763ba27871daee7ee1133c3c98e26d716173272e313e596ce7908d2"
CODEBOOK_URL = "https://www.oecd.org/content/dam/oecd/en/about/programmes/edu/piaac/data-materials/cycle-2/piaac-cy2-international-codebook.xlsx"
MANUAL_URL = "https://www.oecd.org/content/dam/oecd/en/publications/reports/2025/03/survey-of-adult-skills-2023-data-analysis-manual_07d531f6/25a87a9d-en.pdf"
CELLS = [(a, s) for a in range(1, 6) for s in (1, 2)]
BASE_FEATURES = ["intercept"] + [f"age_sex_{a}_{s}" for a, s in CELLS[1:]] + [f"education_{e}" for e in range(2, 7)]
FEATURES = BASE_FEATURES + [f"occupation_{o}" for o in range(2, 5)]
PENALTIES = (0, .001, .01, .1, 1)


def hash_bin(scope, ident, bins=5):
    return int(hashlib.sha256((scope + ":" + ident).encode()).hexdigest(), 16) % bins


def codebook_rows():
    if hashlib.sha256(CODEBOOK.read_bytes()).hexdigest() != CODEBOOK_SHA:
        raise ValueError("OECD codebook changed")
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    keys = {"C2_D05", "D2_Q04", "ISCOSKIL4", "EDCAT6_TC1", "VEMETHODN", "VENREPS", "VEFAYFAC"}
    found = {}
    with zipfile.ZipFile(CODEBOOK) as archive:
        strings = ["".join(node.itertext()) for node in ET.fromstring(archive.read("xl/sharedStrings.xml")).findall("s:si", ns)]
        for row in ET.fromstring(archive.read("xl/worksheets/sheet1.xml")).findall(".//s:row", ns):
            cells = {}
            for cell in row.findall("s:c", ns):
                value = cell.find("s:v", ns)
                value = "" if value is None else value.text
                if cell.get("t") == "s":
                    value = strings[int(value)]
                cells["".join(filter(str.isalpha, cell.get("r")))] = value
            if cells.get("B") in keys:
                found[cells["B"]] = {"sheet": "sheet1", "row": int(row.get("r")),
                    "label": cells.get("C"), "value_labels": cells.get("I"),
                    "missing_codes": cells.get("K")}
    if set(found) != keys:
        raise ValueError("Codebook metadata incomplete")
    return found


def read_rows():
    if hashlib.sha256(RAW.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Swedish PIAAC data changed")
    result, excluded = [], Counter()
    with RAW.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            if row["C2_D05"] != "1":
                excluded["not_known_currently_employed"] += 1
                continue
            if row["D2_Q04"] != "1":
                excluded["not_known_current_employee"] += 1
                continue
            if row["ISCOSKIL4"] not in ("1", "2", "3", "4"):
                excluded["occupation_missing"] += 1
                continue
            if row["EDCAT6_TC1"] not in tuple(map(str, range(1, 7))):
                excluded["education_missing"] += 1
                continue
            try:
                age, sex = int(row["AGEG10LFS"]), int(row["GENDER_R"])
                y = [float(row[t]) for t in TRAITS]
                weights = [float(row[f"SPFWT{i}"]) for i in range(81)]
                if ((age, sex) not in CELLS or not all(map(math.isfinite, y + weights))
                        or weights[0] <= 0 or any(w < 0 for w in weights)):
                    raise ValueError
            except ValueError:
                excluded["personality_demographic_or_weight_missing"] += 1
                continue
            if (row["VEMETHODN"], row["VENREPS"], row["VEFAYFAC"]) != ("4", "80", "0.3"):
                raise ValueError("Unexpected Swedish replicate-weight design")
            education, occupation = int(row["EDCAT6_TC1"]), int(row["ISCOSKIL4"])
            x = [1.] + [float((age, sex) == cell) for cell in CELLS[1:]]
            x += [float(education == e) for e in range(2, 7)]
            x += [float(occupation == o) for o in range(2, 5)]
            result.append({"id": row["SEQID"], "x": x, "y": y, "weights": weights,
                           "occupation": occupation, "cell": f"{age}:{sex}", "education": education})
    if len({r["id"] for r in result}) != len(result):
        raise ValueError("Duplicate respondent IDs in source")
    return result, dict(excluded)


def solve_multiple(matrix, rhs):
    n, m = len(matrix), len(rhs[0])
    work = [list(row) + list(rhs[i]) for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda i: abs(work[i][col]))
        if abs(work[pivot][col]) < 1e-12:
            raise ValueError("Singular conditional design")
        work[col], work[pivot] = work[pivot], work[col]
        scale = work[col][col]
        work[col] = [v / scale for v in work[col]]
        for i in range(n):
            if i != col:
                scale = work[i][col]
                work[i] = [a - scale * b for a, b in zip(work[i], work[col])]
    return [row[n:n + m] for row in work]


def fit(rows, penalty=0, with_occupation=True, weight_index=0):
    n = len(FEATURES if with_occupation else BASE_FEATURES)
    weight = sum(row["weights"][weight_index] for row in rows)
    gram, target = [[0.] * n for _ in range(n)], [[0.] * 5 for _ in range(n)]
    for row in rows:
        w = row["weights"][weight_index] / weight
        active = [i for i, v in enumerate(row["x"][:n]) if v]
        for i in active:
            for j in active:
                gram[i][j] += w
            for t in range(5):
                target[i][t] += w * row["y"][t]
    for i in range(len(BASE_FEATURES), n):
        gram[i][i] += penalty
    coef = solve_multiple(gram, target)
    error = max(abs(sum(gram[i][j] * coef[j][t] for j in range(n)) - target[i][t])
                for i in range(n) for t in range(5))
    if error > 1e-8:
        raise ValueError("Weighted normal equations not satisfied")
    return coef


def predict(row, coef):
    return [sum(row["x"][i] * coef[i][t] for i in range(len(coef))) for t in range(5)]


def mse(rows, coef):
    weights = sum(row["weights"][0] for row in rows)
    errors = [0.] * 5
    for row in rows:
        predicted = predict(row, coef)
        for t in range(5):
            errors[t] += row["weights"][0] * (row["y"][t] - predicted[t]) ** 2 / weights
    return errors


def support(rows):
    output = {}
    for group in range(1, 5):
        sub = [r for r in rows if r["occupation"] == group]
        weights = [r["weights"][0] for r in sub]
        output[str(group)] = {"n": len(sub), "weighted_total": sum(weights),
                             "kish_effective_n": sum(weights) ** 2 / sum(w * w for w in weights)}
    return output


def main():
    metadata = codebook_rows()
    rows, excluded = read_rows()
    train = [r for r in rows if hash_bin("occupation-test", r["id"]) != 0]
    test = [r for r in rows if hash_bin("occupation-test", r["id"]) == 0]
    crossval = []
    for penalty in PENALTIES:
        losses = []
        for fold in range(5):
            fitting = [r for r in train if hash_bin("occupation-fold", r["id"]) != fold]
            validation = [r for r in train if hash_bin("occupation-fold", r["id"]) == fold]
            losses.append(sum(mse(validation, fit(fitting, penalty))) / 5)
        crossval.append({"penalty": penalty, "fold_loss": losses, "mean_loss": sum(losses) / 5})
    selected = min(crossval, key=lambda r: (r["mean_loss"], -r["penalty"]))["penalty"]
    test_full = mse(test, fit(train, selected))
    test_base = mse(test, fit(train, with_occupation=False))
    coef = fit(rows, selected)
    flattened = [v for row in coef for v in row]
    replicas = [fit(rows, selected, weight_index=i) for i in range(1, 81)]
    diffs = [[v - flattened[k] for k, v in enumerate([v for line in beta for v in line])]
             for beta in replicas]
    factor = 1 / (80 * (1 - .3) ** 2)
    covariance = [[factor * sum(d[i] * d[j] for d in diffs) for j in range(len(flattened))]
                  for i in range(len(flattened))]
    total_weight = sum(row["weights"][0] for row in rows)
    residual = [[0.] * 5 for _ in range(5)]
    for row in rows:
        e = [a - b for a, b in zip(row["y"], predict(row, coef))]
        for i in range(5):
            for j in range(5):
                residual[i][j] += row["weights"][0] * e[i] * e[j] / total_weight
    out = {"version": "piaac-occupation-research-0.1", "active": False,
        "source_sha256": SOURCE_SHA256, "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_url": "https://webfs.oecd.org/piaac/cy2-puf-data/CSV/prgswep2.csv",
        "codebook": {"url": CODEBOOK_URL, "sha256": CODEBOOK_SHA, "rows": metadata},
        "variance_method": {"method": "Fay BRR", "replicates": 80, "fay": .3,
                            "factor": factor, "manual_url": MANUAL_URL},
        "scope": "Complete-case current employees age 16–65 in Swedish PIAAC 2023; C2_D05=1 and D2_Q04=1",
        "n": len(rows), "excluded_by_first_reason": excluded, "support": support(rows),
        "split": {"n_train": len(train), "n_test": len(test), "train_groups": support(train),
                  "test_groups": support(test), "hash_rule": "sha256('occupation-test:'+SEQID) modulo 5 == 0 is held out"},
        "traits": list(TRAITS), "features": FEATURES, "selected_penalty": selected, "cross_validation": crossval,
        "held_out_mse": {"without_occupation": test_base, "with_occupation": test_full,
                         "mean_gain_fraction": 1 - sum(test_full) / sum(test_base)},
        "coefficients": coef, "coefficient_covariance_order": "feature-major, trait-minor",
        "coefficient_covariance": covariance, "residual_covariance": residual,
        "limitations": ["Source association, not causal influence or population-calibrated synthetic sampling.",
            "Fixed-penalty BRR does not propagate model-selection, missingness, measurement or transport uncertainty.",
            "Complete-case employee sample excludes other employment statuses and cannot be applied as their model.",
            "SSYK and education crosswalks, target-mixture calibration and all ten-aspect propagation remain pending.",
            "Pooled Gaussian residuals and additive categorical mean shifts are modeling assumptions; no aspect effects estimated."]}
    path = HERE / "piaac_occupation_fit_2026-11-29.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(path), "n": len(rows), "selected_penalty": selected,
                      "held_out": out["held_out_mse"], "support": out["support"]}))


if __name__ == "__main__":
    main()
