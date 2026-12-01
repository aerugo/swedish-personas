"""Read-only independent SCB housing adapter audit; no inference or sampling edits."""
import argparse
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from rich_housing import AGE_BANDS, COUNTIES, SEX_CODES, STATES, HousingSampler, age_band


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


class FixedDraw:
    def __init__(self, value):
        self.value, self.calls = value, 0

    def random(self):
        self.calls += 1
        return self.value


def audit():
    source_dir = ROOT / "research/rich_personas/housing_2025"
    manifest = json.loads((source_dir / "source_manifest.json").read_text())
    documents = [manifest["query"], *manifest["receipts"], manifest["availability_audit"]]
    bound_hashes = {}
    for item in documents:
        actual = sha(ROOT / item["path"])
        require(actual == item["sha256"], "Source manifest hash differs: " + item["path"])
        bound_hashes[item["path"]] = actual

    sampler = HousingSampler(root=ROOT)
    raw = json.loads((source_dir / "raw/scb_housing_persons_data.json").read_text())

    def independent_cell(coordinates):
        # Deliberately do not call JsonStatTable.get(): reconstruct the array
        # offset from explicit source indices and remaining dimension sizes.
        positions = []
        for dimension in raw["id"]:
            index = raw["dimension"][dimension]["category"]["index"]
            positions.append(index[coordinates[dimension]] if isinstance(index, dict)
                             else index.index(coordinates[dimension]))
        offset = sum(position * math.prod(raw["size"][i + 1:])
                     for i, position in enumerate(positions))
        values = raw["value"]
        return values[str(offset)] if isinstance(values, dict) else values[offset]

    slice_count = forced_draws = zero_cells = 0
    for county, sex, (code, low, _) in itertools.product(COUNTIES, SEX_CODES, AGE_BANDS):
        coordinates = {"Region": county, "Kon": sex, "Alder": code,
                       "ContentsCode": "HE0111AA", "Tid": "2025"}
        expected = [independent_cell(dict(coordinates, Boendeform=state)) for state in STATES]
        denominator, cumulative = sum(expected), 0
        published_total = independent_cell(dict(coordinates, Boendeform="TOT"))
        for state, count in zip(STATES, expected):
            if count == 0:
                zero_cells += 1
                continue
            rng = FixedDraw((cumulative + count / 2) / denominator)
            base = {"county_code": county, "registered_sex_code": sex, "age": low}
            original = copy.deepcopy(base)
            result = sampler.sample(base, rng)
            assignment = result["assignments"][0]
            distribution = assignment["distribution"]
            require(base == original, "Sampler mutated caller input")
            require(rng.calls == result["receipt"]["rng_draws"] == 1, "Wrong RNG consumption")
            require(assignment["value"] == state, "Midpoint selected another state")
            require(distribution["states"] == list(STATES), "State partition differs")
            require([item["count"] for item in distribution["state_counts"]] == expected,
                    "Independent state counts differ")
            require(distribution["denominator"] == denominator, "Wrong normalization denominator")
            require(distribution["published_total"] == published_total, "Published total differs")
            require(distribution["sum_minus_published_total"] == denominator - published_total,
                    "CKM discrepancy differs")
            require(distribution["selected_probability"] == count / denominator,
                    "Selected probability differs")
            require(assignment["source_cell"] == dict(coordinates, Boendeform=state),
                    "Selected source coordinates differ")
            cumulative += count
            forced_draws += 1
        slice_count += 1

    for age in range(151):
        expected = [code for code, low, high in AGE_BANDS
                    if age >= low and (high is None or age <= high)]
        require(len(expected) == 1 and age_band(age) == expected[0], "Age partition differs")

    unsupported = ({"age": -1}, {"age": 3.5}, {"age": True}, {"age": "3"}, {"age": None},
                   {"county_code": "00"}, {"county_code": "1280"}, {"county_code": 1},
                   {"registered_sex_code": "4"}, {"registered_sex_code": "nonbinary"},
                   {"registered_sex_code": True})
    for changes in unsupported:
        base = {"county_code": "12", "registered_sex_code": "2", "age": 3, **changes}
        rng = FixedDraw(0.5)
        result = sampler.sample(base, rng)
        require(not result["assignments"] and bool(result["unavailable"]),
                "Unsupported input was assigned or not explained")
        require(rng.calls == result["receipt"]["rng_draws"] == 0,
                "Unsupported input consumed RNG")

    for relative, expected in sampler.input_hashes.items():
        require(sha(ROOT / relative) == expected, "Adapter source hash differs")
    prior = json.loads((source_dir / "table_audit.json").read_text())
    current = sampler.audit_slices()
    require(len(prior["slices"]) == current["slice_count"] == 504, "Slice count differs")
    for actual, expected in zip(current["slices"], prior["slices"]):
        require(actual["coordinates"]["Region"] == expected["region"] and
                actual["coordinates"]["Kon"] == expected["sex"] and
                actual["coordinates"]["Alder"] == expected["age"], "Archived slice coordinate differs")
        require({item["value"]: item["count"] for item in actual["state_counts"]} == expected["state_counts"],
                "Archived slice counts differ")
        require(actual["denominator"] == expected["state_sum"] and
                actual["published_total"] == expected["published_total"], "Archived totals differ")

    for relative in ("src/rich_housing.py", "src/rich_households.py",
                     "research/rich_personas/housing_2025/source_manifest.json",
                     "research/rich_personas/methods/audit_housing_independent.py"):
        bound_hashes[relative] = sha(ROOT / relative)
    return {
        "audit_version": "housing-independent-0.1", "audit_passed": True,
        "method": "Independent flat JSON-stat coordinate reconstruction, deterministic midpoint draws, age and unsupported-input checks, archived table comparison and file-hash readback. No network, inference or production mutation.",
        "checks": {"conditional_slices": slice_count, "state_cells": slice_count * len(STATES),
                   "published_total_cells": slice_count, "positive_state_midpoint_draws": forced_draws,
                   "zero_count_states_retained": zero_cells, "age_values_checked": 151,
                   "age_range_inclusive": [0, 150], "disjoint_age_bands": len(AGE_BANDS),
                   "unsupported_zero_draw_cases": len(unsupported), "adapter_source_hashes": len(sampler.input_hashes),
                   "manifest_source_query_audit_hashes": len(documents),
                   "all_504_slices_match_archived_availability_audit": True,
                   "caller_input_unchanged": True, "supported_rng_calls_per_sample": 1},
        "source_sha256": bound_hashes,
        "measurement_review": {
            "primary_table": "research/rich_personas/housing_2025/raw/scb_housing_persons_table.html",
            "locators": {"unknown_housing": "line 1639", "property_based_tenure": "line 1641",
                         "other_housing_composite": "line 1645"},
            "findings": [
                "Person-level registered housing conditional on county, year-end age band and legal sex; not household prevalence.",
                "Tenure describes property ownership, not the resident's own legal ownership or first-hand lease.",
                "Unknown housing remains an eight-state category and does not establish homelessness.",
                "Other housing includes owner apartments, homes in buildings not mainly for housing, and missing tenure; it does not establish one unusual living arrangement.",
                "Special housing does not determine student status, diagnosis or the individual resident's age.",
                "The eight perturbed state counts are normalized; the published CKM total and discrepancy remain visible."
            ]},
        "limitations": [
            "Bounded audit of this cached 2025 source and current standalone adapter; not a claim that all possible malformed JSON-stat documents are rejected.",
            "Midpoints exercise every positive state, not every possible random floating-point input.",
            "No measured full joint distribution with municipality, household composition, income, origin, health or work is established.",
            "Pipeline activation, preservation of pre-existing production RNG streams, linked-household coherence, life/writer scope projection, exported profiles and prose quality were not tested here.",
            "Any later source or adapter changes require a new hash-bound audit."
        ],
        "reproduce": ".venv/bin/python research/rich_personas/methods/audit_housing_independent.py"
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "artifacts/rich/housing_adapter_independent_audit_2026_11_29.json")
    args = parser.parse_args()
    result = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"path": str(args.output), "sha256": sha(args.output), "checks": result["checks"]}))
