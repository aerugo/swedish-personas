"""Extract two declared Gaussian measurement scenarios, not Swedish norms."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rich_personality_aspects import cholesky, solve
from rich_personality import TRAITS

SOURCE = HERE / "crime_links_sources/bridge_data_ma_big5_hexaco.csv"
SHA = "a7ed6c56d457e6453b4fb5cfaeedd73a158c54028ed1b91b64651fb7de93d561"
BIG = ["big5 op", "big5 co", "big5 ex", "big5 ag", "big5 ne"]
HEX = ["hex hh", "hex em", "hex ex", "hex ag", "hex co", "hex op"]


def build():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA:
        raise ValueError("Changed measurement source")
    rows = list(csv.DictReader(io.StringIO(SOURCE.read_text(encoding="cp1252"))))
    mappings = {}
    for ident, study in [("kandler2019", "sr sample"), ("schäfer2019", "0")]:
        selected = [(i+2, r) for i, r in enumerate(rows) if r["RefID"] == ident and r["StudyNr"] == study
                    and r["Subgroup"] == "0" and r["RatingTypeX"] == r["RatingTypeY"] == "sr"]
        if len(selected) != 55:
            raise ValueError("Expected complete 11-score block")
        estimates = {}
        for _, r in selected:
            if r["EffectType"] != "ro":
                raise ValueError("Do not mix observed and corrected correlations")
            key = tuple(sorted((r["Predictor"], r["Criterion"])))
            if key in estimates:
                raise ValueError("Duplicate correlation")
            estimates[key] = float(r["Effect"])
        def matrix(names):
            return [[1.0 if a == b else estimates[tuple(sorted((a,b)))] for b in names] for a in names]
        full = matrix(BIG + HEX)
        cholesky(full)
        cov = matrix(BIG)
        cross = [estimates[tuple(sorted((a, "hex co")))] for a in BIG]
        loading = solve(cov, cross)
        residual = 1-sum(a*b for a,b in zip(loading,cross))
        if residual <= 0:
            raise ValueError("Nonpositive conditional measurement variance")
        n = sorted({r["n"] for _,r in selected})
        if len(n) != 1:
            raise ValueError("Pairwise source denominators differ; do not assume one complete covariance")
        row = selected[0][1]
        mappings[ident] = {
            "version": "history-measurement-scenario-0.1", "source_id": "thielmann_2022_"+ident,
            "source_url": "https://osf.io/download/zv7mb/", "source_sha256": SHA,
            "reference_id": ident, "study": study, "reported_n": int(n[0]),
            "country": row["StudyCountry"], "source_mean_age": float(row["Age_M"]),
            "instruments": ["full BFI-2", "HEXACO-60"], "rating_type": "self-report",
            "domain_order": list(TRAITS), "source_domain_labels": BIG,
            "source_domain_covariance": cov, "source_hexaco_c_cross_covariance": cross,
            "loading": loading, "residual_variance": residual,
            "full_11_score_correlation": full, "full_11_score_order": BIG+HEX,
            "source_rows": [{"csv_line_1based": i, **r} for i,r in selected],
            "assumptions": [
                "Joint Gaussian shape for observed-score relationships; conditional residual variance is transported.",
                "German full-BFI-2 standard units are mapped to Swedish BFI-2-XS standard units without a measured short-form bridge.",
                "Age, occupation and cohort invariance of this measurement relation are not established.",
                "Printed observed-score correlations are retained; this is not a reliability-corrected latent-factor model.",
                "Sample selection and between-study transport uncertainty are not confidence intervals from these two scenarios."
            ],
            "frame_limit": ("Included reference is SPeADy twin-family paper (wave reported N=1962); relation to meta-analysis N=2288 unresolved."
                            if ident == "kandler2019" else "Included reference is a manuscript in preparation; original sampling frame unverified."),
            "status": "conditional_measurement_scenario_not_validated_for_sweden",
        }
    output = {"version": "history-measurement-scenarios-0.1", "reviewed": "2026-11-29",
              "source_sha256": SHA, "mappings": mappings,
              "derivation": "L=R_DD^-1 r_DZ; residual variance=1-r_ZD L. No correlation-times-logistic-coefficient shortcut.",
              "production_active": False}
    path = HERE / "history_measurement_mappings_2026-11-29.json"
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({k: {"loading":m["loading"],"residual_variance":m["residual_variance"],"reported_n":m["reported_n"]} for k,m in mappings.items()}, indent=2))


if __name__ == "__main__":
    build()
