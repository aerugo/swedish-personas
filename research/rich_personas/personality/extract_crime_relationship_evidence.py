"""Reproduce the bounded source extraction; never changes the persona sampler.

Run with the bundled Python containing pypdf. Source R files are inspected as
text, not executed; private Danish respondent/register data are not available.
"""

import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / "crime_links_sources"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    (ROOT / name).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def extract_danish():
    pdf = SOURCES / "bader_additional_4.pdf"
    expected = "6766250707c0819d9530e642053f1ace2c0ca7490dd550dc6d9cd251479d5288"
    assert sha(pdf) == expected, "Source changed: review the PDF before extracting"
    pages = [p.extract_text() for p in PdfReader(pdf).pages]
    assert len(pages) == 4
    assert "12,409" in pages[3] and "z-standardized" in pages[3]
    labels = [
        ("HH", "Honesty-Humility", 1),
        ("EM", "Emotionality", 1),
        ("EX", "EX.z", 2),
        ("AG", "AG.z", 2),
        ("CO", "CO.z", 3),
        ("OP", "OP.z", 3),
    ]
    number = r"-?(?:\d*\.\d+|\d+)"
    ci = r"\[(" + number + r"),\s*(" + number + r")\]"
    suffix = (
        r"\s+(" + number + r")\s+(" + number + r")\s+(" + number
        + r")\s+(<\s*\.001|" + number + r")\s+" + ci
        + r"\s+(" + number + r")\s+" + ci + r"\s+" + ci + r"\s*$"
    )
    rows = []
    for domain, label, page in labels:
        matches = list(re.finditer(r"^\s*" + re.escape(label) + suffix, pages[page-1], re.M))
        assert len(matches) == 1, (domain, len(matches))
        match = matches[0]
        values = match.groups()
        row = {
            "model_id": "single_" + domain.lower() + "_plus_all_background",
            "domain": domain, "source_row_label": label, "pdf_page_1based": page,
            "b_log_odds": float(values[0]), "se_b": float(values[1]),
            "z_statistic": float(values[2]), "p_as_printed": values[3],
            "ci95_b": [float(x) for x in values[4:6]],
            "odds_ratio": float(values[6]),
            "ci95_or": [float(x) for x in values[7:9]],
            "ci90_or": [float(x) for x in values[9:11]],
            "mutually_adjusted_for_other_personality_domains": False,
            "rendered_table_visually_checked": True,
            "source_row": " ".join(match.group().split()),
        }
        assert row["ci95_b"][0] < row["b_log_odds"] < row["ci95_b"][1]
        assert row["ci95_or"][0] < row["odds_ratio"] < row["ci95_or"][1]
        # Rounded tables need tolerance; do not reconstruct extra precision.
        assert abs(math.exp(row["b_log_odds"]) - row["odds_ratio"]) < .011
        assert all(abs(math.exp(b) - o) < .011 for b, o in zip(row["ci95_b"], row["ci95_or"]))
        rows.append(row)
    script = SOURCES / "bader_02_logistic_regression_hexaco.R"
    code = script.read_text()
    probes = {
        "observed_scores_standardized": "data[, sHEXACOtraits.z] <- scale(data[, sHEXACOtraits])",
        "six_separate_adjusted_formulas": "paste0(sHEXACOtraits.z, ' + ', paste0(unlist(covariates), collapse = ' + '))",
        "binary_logistic_family": "family = 'binomial'",
        "nontraffic_outcome_variable": "CONVICTED_ALL_wo_C2",
        "confidence_intervals_call": "confint(res, level = .95)",
        "education_ordinal_score": "ordered variable treated as continous",
    }
    assert all(text in code for text in probes.values())
    return {
        "version": "bader-crime-source-extraction-0.1", "reviewed": "2026-11-29",
        "status": "extracted_not_activated",
        "source": {
            "doi": "10.1037/pspp0000537", "publication_year": 2025,
            "institutional_url": "https://researchprofiles.ku.dk/da/publications/basic-personality-and-actual-criminal-convictions/",
            "table_url": "https://osf.io/download/pc679/",
            "table_file": str(pdf.relative_to(ROOT)), "table_sha256": sha(pdf),
            "table_title": "Additional Materials 4: background-adjusted logistic models",
            "script_url": "https://osf.io/download/8jzs9/",
            "script_file": str(script.relative_to(ROOT)), "script_sha256": sha(script),
            "source_data_available_locally": False,
            "extraction_is_a_refit": False,
        },
        "population": {
            "country": "Denmark", "n_analysis": 12409, "n_before_covariate_deletion": 12496,
            "recruitment": "Voluntary POSAP respondents to a random adult-population invitation; 14% response before attention exclusions. Do not label the respondent sample representative by invitation alone.",
            "measurement": "Danish self-report HEXACO-60, Oct 2021-Jan 2022; ten items per domain; observed means standardized before regression.",
        },
        "outcome": {
            "source_variable": "CONVICTED_ALL_wo_C2",
            "definition": "At least one registered conviction, 1980-2021, excluding traffic-law offenses; not Swedish lagforing or financial-crime history.",
            "timing": "Current personality linked to retrospective registered history; no causal or past-personality estimate.",
        },
        "model": {
            "family": "binomial_logit",
            "specification": "Six separate models: one standardized domain plus the same background covariates. Do not concatenate into a six-trait model.",
            "adjustment_set": ["age", "sex", "immigration status", "Danish region", "urban residence", "education (1-5 linear score)", "employment status", "mean unemployment over 13 years", "mean income over 20 years"],
            "uncertainty": "Printed coefficient SE and 95% coefficient/OR intervals plus 90% OR intervals. Source script calls confint on glm fits; do not treat intervals as b +/- 1.96 times rounded SE.",
            "coefficient_covariance": None,
            "precision": "Source values retained at printed precision; exact estimates and joint uncertainty cannot be recovered from this table.",
        },
        "effects": rows,
        "script_checks": {key: {"present": True, "line_1based": next(i+1 for i, line in enumerate(code.splitlines()) if text in line)} for key, text in probes.items()},
        "transport_gaps": [
            "HEXACO-60 is not BFI-2-XS or BFAS; names alone do not supply an instrument crosswalk.",
            "Danish nontraffic convictions in a fixed calendar window differ from Swedish cohort-age lagforing history including wider decision types.",
            "Adjusted associations must be reconciled with the occupation/education joint; stacking separately adjusted effects can double-count associations.",
            "One-domain models do not identify separate BFAS aspect coefficients or an all-six personality effect vector.",
            "Sampling/transport/model uncertainty is not exhausted by a printed coefficient SE."
        ],
        "production_changes": False,
    }


def audit_bridge():
    path = SOURCES / "bridge_data_ma_big5_hexaco.csv"
    expected = "a7ed6c56d457e6453b4fb5cfaeedd73a158c54028ed1b91b64651fb7de93d561"
    assert sha(path) == expected, "Review changed meta-analysis data"
    # The public file is not UTF-8 (e.g. the Norwegian author name).
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="cp1252"))))
    assert len(rows) == 6828
    assert {r["EffectType"] for r in rows} == {"ro"}
    assert all(-1 <= float(r["Effect"]) <= 1 for r in rows)
    nordic = [r for r in rows if r["StudyCountry"] in {"se", "no", "dk", "fi", "is"}]
    paired = [r for r in rows if r["Big5version"] == "bfi-2" and r["HEXversion"] == "hex-60" and r["CorrClass"] == "int" and r["RatingTypeX"] == r["RatingTypeY"] == "sr"]
    cc = [r for r in paired if {r["Predictor"], r["Criterion"]} == {"hex co", "big5 co"}]
    groups = {}
    for r in nordic:
        key = (r["RefID"], r["StudyNr"], r["Subgroup"])
        g = groups.setdefault(key, {"reference_id": r["RefID"], "study": r["StudyNr"], "subgroup": r["Subgroup"], "country": r["StudyCountry"], "authors": r["Authors"], "year": r["Year"], "reported_N": r["N"], "effect_rows": 0, "big_five_instruments": set(), "hexaco_instruments": set(), "pairs": set()})
        g["effect_rows"] += 1
        for col, out in [("Big5version", "big_five_instruments"), ("HEXversion", "hexaco_instruments")]:
            if r[col] != "NA": g[out].add(r[col])
        if r["CorrClass"] == "int": g["pairs"].add((r["Predictor"], r["Criterion"]))
    for g in groups.values():
        for k in ["big_five_instruments", "hexaco_instruments", "pairs"]: g[k] = sorted(g[k])
    return {
        "version": "personality-instrument-bridge-availability-0.1", "reviewed": "2026-11-29",
        "source_doi": "10.1177/08902070211026793", "source_url": "https://osf.io/download/zv7mb/",
        "source_file": str(path.relative_to(ROOT)), "sha256": sha(path),
        "coding_guide": "crime_links_sources/bridge_coding_scheme.pdf",
        "rows_are": "Study-level reported correlation effects, not individual respondents; overlapping effects must not be counted as independent people or samples.",
        "effect_rows_total": len(rows), "effect_type": "observed Pearson correlations per coding guide",
        "nordic_effect_rows": len(nordic), "nordic_groups": list(groups.values()),
        "bfi2_hex60_selfreport_cross_instrument_rows": len(paired),
        "bfi2_hex60_selfreport_conscientiousness_rows": [{**{k: r[k] for k in ["RefID", "StudyNr", "Subgroup", "StudyCountry", "N", "n", "Age_M", "Predictor", "Criterion", "AlphaX", "AlphaY"]}, "observed_r": float(r["Effect"])} for r in cc],
        "exact_xs_labels_found": sorted({r["Big5version"] for r in rows if "xs" in r["Big5version"].lower()}),
        "limitations": [
            "No exact BFI-2-XS inventory label in this source file; full BFI-2 observations do not establish an XS bridge.",
            "Instrument-specific, country-specific and self/observer differences require separate inspection before pooling.",
            "Raw observed correlations and reliability-corrected meta-analysis estimates are different quantities; neither is a logistic coefficient multiplier.",
            "No bridge has been fitted or accepted by this availability audit."
        ],
        "production_changes": False,
    }


def main():
    danish = extract_danish()
    bridge = audit_bridge()
    save("crime_relationship_extraction_2026-11-29.json", danish)
    save("instrument_bridge_availability_2026-11-29.json", bridge)
    verification = {
        "reviewed": "2026-11-29", "passed": True,
        "checks": ["Frozen source hashes", "Six unique trait rows on stated PDF pages", "Coefficient and odds-ratio intervals contain estimates", "Exponentiated coefficients/intervals agree within printed rounding", "All four rendered source pages visually inspected", "Source-script model, scale and outcome checks", "Meta-analysis row count, coding and correlation bounds"],
        "extracted_effects": len(danish["effects"]),
        "source_model_n": danish["population"]["n_analysis"],
        "bridge_raw_effect_rows": bridge["effect_rows_total"],
        "bridge_cc_candidates": len(bridge["bfi2_hex60_selfreport_conscientiousness_rows"]),
        "is_reanalysis_of_danish_individual_data": False,
        "is_validation_of_swedish_sampler": False,
        "output_hashes": {n: sha(ROOT / n) for n in ["crime_relationship_extraction_2026-11-29.json", "instrument_bridge_availability_2026-11-29.json"]},
    }
    save("crime_relationship_verification_2026-11-29.json", verification)
    print(json.dumps(verification, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
