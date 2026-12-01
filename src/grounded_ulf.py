"""Source-bounded ULF observations; questionnaire selection is not population prevalence.

The missing joint distribution is NOT estimated here. Each person's observed
indicator is drawn independently conditional on age and registered sex. We keep
that modelling assumption visible and do not claim a representative joint model.
"""
import copy
import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/grounded_ulf"
LEISURE = {
    "F555": ("har varit ute i skog och mark på fritiden varje vecka under det senaste året", "hobbies_and_interests"),
    "F569": ("har idrottat eller motionerat varje vecka under det senaste året", "sports_persona"),
    "F586": ("har läst böcker på fritiden varje vecka under det senaste året", "arts_persona"),
}
ASSUMPTION = "Conditional independence from other sampled attributes given age band and registered sex; survey joints are not established."
DISCLOSURE = "One uniformly selected leisure indicator and one uniformly selected life-context topic per eligible person; negative thresholds and residual categories are recorded but not expanded into claims. This is a text-coverage policy, not a measured disclosure distribution."


def age_band(age):
    if age < 16:
        return None
    if age < 25:
        return "16-24"
    if age >= 85:
        return "85+"
    low = ((age - 25) // 10) * 10 + 25
    return f"{low}-{low + 9}"


def load_sources():
    manifest = json.loads((CACHE / "manifest.json").read_text(encoding="utf-8"))
    tables, sources = {}, {}
    for name, source in manifest["sources"].items():
        for relative, expected in source["artifacts"].items():
            if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
                raise ValueError("ULF artifact hash mismatch: " + relative)
        meta = json.loads((CACHE / (name + "_metadata.json")).read_text(encoding="utf-8-sig"))
        labels = next(v for v in meta["variables"] if v["code"] == "Indikator")
        labels = dict(zip(labels["values"], labels["valueTexts"]))
        raw = json.loads((CACHE / (name + "_2025.json")).read_text(encoding="utf-8-sig"))
        table = {}
        for row in raw["data"]:
            key = row["key"]
            values = row["values"]
            if any(v in {"..", ".", "", ":"} for v in values):
                continue  # suppressed/unmeasured values NEVER become zero
            p, margin = map(float, values)
            if not 0 <= p <= 100 or not 0 <= margin <= 100:
                raise ValueError("Invalid ULF percentage/margin")
            table[tuple(key[:3])] = {"key": key, "estimate_percent": p,
                                    "margin_percentage_points": margin, "label": labels[key[0]]}
        tables[name] = table
        sources["scb_ulf_2025_" + name] = {**source, "assumptions": [ASSUMPTION],
                                         "disclosure_policy": DISCLOSURE}
    return tables, sources


def enrich_population(rows, seed):
    tables, sources = load_sources()
    for row in rows:
        dossier = row["grounded_dossier"]
        dossier.setdefault("sampling", {}).setdefault("extensions", {})["ulf"] = {
            "algorithm": "ulf-sparse-observations-v1", "seed": seed,
            "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "manifest_sha256": hashlib.sha256((CACHE / "manifest.json").read_bytes()).hexdigest()}
        dossier["sources"].update(copy.deepcopy(sources))
        dossier.setdefault("limitations", []).extend([ASSUMPTION, DISCLOSURE])
        band = age_band(row["age"])
        if band is None:
            continue
        sex = {"Kvinna": "030", "Man": "020"}.get(row.get("sex"))
        if sex is None:
            continue
        rng = random.Random(f"ulf:{seed}:{row['uuid']}")
        name = dossier["identity"]["name"]

        def add_fact(identifier, text, fields, receipt):
            fact = {"id": "ulf_" + identifier, "text": f"{name} {text}.", "fields": fields,
                    "source_ids": receipt["source_ids"], "provenance": copy.deepcopy(receipt)}
            if identifier == "F555":
                fact["list_values"] = {"hobbies_and_interests_list": ["varit ute i skog och mark"]}
            dossier["facts"].append(fact)
            for field in fields:
                dossier["field_states"][field] = "known"

        # Selection precedes outcome; the LLM never sees an unfilled topic prompt.
        code = rng.choice(sorted(LEISURE))
        cell = tables["leisure"].get((code, band, sex))
        if cell:
            probability = cell["estimate_percent"] / 100
            draw = rng.random()
            outcome = draw < probability
            receipt = {"attribute": "ulf_" + code, "value": outcome,
                       "source_ids": ["scb_ulf_2025_leisure"], "cell": cell,
                       "probability": probability, "draw": draw, "denominator": {"age_band": band, "registered_sex": sex},
                       "interpretation": "True meets this exact threshold; False is not absence of the activity.",
                       "assumptions": [ASSUMPTION], "selection_probability": 1 / len(LEISURE)}
            dossier.setdefault("assignments", []).append(receipt)
            if outcome:
                text, field = LEISURE[code]
                add_fact(code, text, ["persona", field], receipt)

        topic = rng.choice(["economy", "wellbeing"])
        codes = ["E210", "E211"] if topic == "economy" else ["R830", "R840"]
        cells = [tables[topic].get((c, band, sex)) for c in codes]
        if not all(cells):
            continue
        probabilities = [c["estimate_percent"] / 100 for c in cells]
        if sum(probabilities) > 1 + 1e-9:
            raise ValueError("Mutually exclusive ULF categories exceed 100%")
        draw = rng.random()
        selected = codes[0] if draw < probabilities[0] else codes[1] if draw < sum(probabilities) else "unexpanded_remainder"
        receipt = {"attribute": "ulf_" + topic, "value": selected,
                   "source_ids": ["scb_ulf_2025_" + topic], "cells": cells,
                   "probabilities": dict(zip(codes + ["unexpanded_remainder"], probabilities + [1-sum(probabilities)])),
                   "draw": draw, "denominator": {"age_band": band, "registered_sex": sex},
                   "interpretation": "The residual category is not interpreted as neutrality, good health or a defined emotional state.",
                   "assumptions": [ASSUMPTION], "selection_probability": 0.5}
        dossier.setdefault("assignments", []).append(receipt)
        text = {
            "E210": "tycker att det är svårt eller mycket svårt att få ekonomin att gå ihop",
            "E211": "tycker att det är lätt eller mycket lätt att få ekonomin att gå ihop",
            "R830": "har känt sig glad hela tiden eller för det mesta under de senaste fyra veckorna",
            "R840": "har sällan eller aldrig känt sig glad under de senaste fyra veckorna",
        }.get(selected)
        if text:
            add_fact(selected, text, ["persona"], receipt)
    return rows


def audit_ulf(rows):
    """Expected counts use each drawn person's eligible source cell, not a national quota."""
    buckets = defaultdict(lambda: {"n": 0, "expected": 0.0, "observed": 0, "variance": 0.0})
    for row in rows:
        for assignment in row["grounded_dossier"].get("assignments", []):
            if not assignment["attribute"].startswith("ulf_"):
                continue
            probs = assignment.get("probabilities")
            if probs:
                outcomes = [(category, p, assignment["value"] == category) for category, p in probs.items()]
            else:
                outcomes = [("threshold_met", assignment["probability"], assignment["value"])]
            for category, p, observed in outcomes:
                key = assignment["attribute"] + ":" + category
                b = buckets[key]
                b["n"] += 1
                b["expected"] += p
                b["observed"] += int(observed)
                b["variance"] += p * (1 - p)
    for b in buckets.values():
        b["simulation_tolerance_count"] = max(5.0, 5 * math.sqrt(b["variance"]))
        b["within_simulation_tolerance"] = abs(b["observed"] - b["expected"]) <= b["simulation_tolerance_count"]
    return {"observations": dict(buckets), "all_within_simulation_tolerance": all(b["within_simulation_tolerance"] for b in buckets.values()) if buckets else None,
            "meaning": "Monte Carlo implementation check conditional on selected questions. Not population representativeness or source uncertainty validation.",
            "dependence_assumption": ASSUMPTION, "disclosure_policy": DISCLOSURE}
