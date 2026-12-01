"""Derive compact Swedish adult Big Five moments from the OECD PIAAC 2023 PUF.

The output has no respondent rows. Run with the exact public CSV downloaded from
https://webfs.oecd.org/piaac/cy2-puf-data/CSV/prgswep2.csv .
"""
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw/oecd_piaac_2023_swe.csv"
OUT = HERE / "piaac_big_five_moments.json"
TRAITS = ("OPEM", "CONS", "EXTR", "AGRE", "EMOS")
SOURCE_SHA256 = "ef813901bbb79435e25b91e9eac852db3b12f27f566414a752149e11b52c439c"


def moments(rows):
    weight = sum(r[0] for r in rows)
    mean = [sum(w * x[i] for w, x in rows) / weight for i in range(5)]
    covariance = [[sum(w * (x[i] - mean[i]) * (x[j] - mean[j]) for w, x in rows) / weight
                   for j in range(5)] for i in range(5)]
    return {"n": len(rows), "weight_sum": round(weight, 5),
            "mean": [round(v, 8) for v in mean],
            "covariance": [[round(v, 8) for v in line] for line in covariance]}


def main():
    if hashlib.sha256(RAW.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("PIAAC input SHA-256 differs from documented 2023 Swedish PUF")
    groups = {(a, s): [] for a in range(1, 6) for s in (1, 2)}
    excluded = 0
    with RAW.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            try:
                a, s = int(row["AGEG10LFS"]), int(row["GENDER_R"])
                w = float(row["SPFWT0"])
                x = [float(row[t]) for t in TRAITS]
                if (a, s) not in groups or not math.isfinite(w) or w <= 0 or not all(map(math.isfinite, x)):
                    raise ValueError
            except ValueError:
                excluded += 1
                continue
            groups[a, s].append((w, x))
    data = {"version": "piaac-big-five-moments-0.1", "source_id": "oecd_piaac_2023_swe_puf",
            "source_url": "https://webfs.oecd.org/piaac/cy2-puf-data/CSV/prgswep2.csv",
            "source_sha256": SOURCE_SHA256, "source_year": 2023,
            "survey_scope": "Sweden, 16–65 years, PIAAC Cycle 2 public use file",
            "scores": "Within-Sweden weighted z scores for BFI-2-XS domains; OPEM CONS EXTR AGRE EMOS",
            "traits": list(TRAITS), "weight_column": "SPFWT0", "age_column": "AGEG10LFS",
            "reported_gender_column": "GENDER_R", "age_bins": {"1": [16, 24], "2": [25, 34],
                "3": [35, 44], "4": [45, 54], "5": [55, 65]},
            "eligible_n": sum(map(len, groups.values())), "excluded_n": excluded,
            "national": moments([r for g in groups.values() for r in g]),
            "cells": {f"{a}:{s}": moments(groups[a, s]) for a in range(1, 6) for s in (1, 2)},
            "limitations": ["Moment-matched multivariate normal is a model, not exact survey microdata resampling.",
                "PIAAC's 15-item form identifies domains, not separately reliable facets such as volatility.",
                "Reported binary survey gender is only a proxy for the base registered-sex field.",
                "There are no measured PIAAC scores outside ages 16–65; older use requires explicit transport.",
                "Survey nonresponse, short-scale measurement error and demographic matching uncertainty remain."]}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"eligible": data["eligible_n"], "excluded": excluded, "cells": len(data["cells"]),
                      "output": str(OUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
