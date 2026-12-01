"""Read the public Swiss BFAS archive; no fitting or persona generation.

Run with rdata 0.11.2, numpy 2.0.2 and pandas 2.3.3 in an isolated environment.
The authors' R code is inspected as text, never executed by this audit.
"""
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import warnings
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd
import rdata

ROOT = Path(__file__).resolve().parent / "item_level_sources"
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def sheet(filename, number):
    with zipfile.ZipFile(ROOT / filename) as z:
        strings = ["".join(si.itertext()) for si in
                   ET.fromstring(z.read("xl/sharedStrings.xml")).findall("s:si", NS)]
        rows = []
        tree = ET.fromstring(z.read("xl/worksheets/sheet%d.xml" % number))
        for row in tree.findall("s:sheetData/s:row", NS):
            out = {}
            for cell in row.findall("s:c", NS):
                value = cell.find("s:v", NS)
                if value is not None:
                    text = value.text
                    if cell.get("t") == "s":
                        text = strings[int(text)]
                    out[re.sub(r"\d", "", cell.get("r"))] = text
            if out:
                rows.append(out)
        return rows


def longest(values):
    """Equivalent longest-run convention: missing values break runs.

    The reviewed careless::longstring uses R's rle, whose missing entries are
    unequal even to a preceding missing entry. Preserve source column order.
    """
    best = length = 0
    last = None
    for value in values:
        if pd.isna(value):
            length, last = 1, None
        else:
            length = length + 1 if last is not None and value == last else 1
            last = value
        best = max(best, length)
    return best


def main():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        raw = rdata.read_rda(ROOT / "percival_raw.RData")["percival_raw"]
    item_cols = [str(c) for c in raw.columns if c.startswith("bfas_")]
    before = raw[(raw.survey_wave.astype(str) == "1") &
                 (raw.survey_progress == 100)].copy()
    flags = np.column_stack([
        np.array([longest(row) for row in before.filter(regex="^" + prefix).to_numpy()]) > threshold
        for prefix, threshold in [("bfas", 32), ("swls", 4), ("rses", 8)]
    ])
    frame = before[flags.sum(axis=1) <= 1].copy()
    source_code = (ROOT / "01 Data Preparation Extern.R").read_text()
    reverse = set(re.findall(r"raw\$(bfas_\w+) <- 6 - raw\$", source_code))
    book = sheet("PERCIVAL_Codebook_BFAS.xlsx", 4)[1:]
    items = []
    for row in book:
        aspect = row["F"].lower()
        name = "bfas_%s_%02d" % (aspect, int(row["D"]))
        items.append({"column": name, "aspect": aspect, "domain": row["E"],
                      "english": row["G"], "reverse": row["C"] == "1",
                      "short": row["B"] == "1"})
    standalone = sheet("BFAS_Items.xlsx", 1)[1:]
    independent_map = {}
    counts = Counter()
    for row in standalone:
        aspect = row["A"].lower()
        counts[aspect] += 1
        independent_map["bfas_%s_%02d" % (aspect, counts[aspect])] = row
    wording_differences = [
        {"column": x["column"], "codebook": x["english"],
         "standalone": independent_map[x["column"]]["B"]}
        for x in items if independent_map[x["column"]]["B"] != x["english"]
    ]
    matrix = frame[item_cols].to_numpy(dtype=float, na_value=np.nan)
    checks = {
        "baseline_completed_4520": len(before) == 4520,
        "baseline_retained_4492": len(frame) == 4492,
        "unique_baseline_participants": frame.survey_id.nunique() == len(frame),
        "language_counts_reproduced": frame.demo_language_survey.value_counts().to_dict() ==
                                      {"German": 2977, "French": 774, "Italian": 741},
        "100_unique_mapped_items": len(items) == len({x["column"] for x in items}) == 100,
        "item_columns_exactly_match": set(item_cols) == {x["column"] for x in items},
        "ten_items_per_aspect": sorted(Counter(x["aspect"] for x in items).values()) == [10] * 10,
        "46_reverse_keys_match_author_code": {x["column"] for x in items if x["reverse"]} == reverse and len(reverse) == 46,
        "40_short_items": sum(x["short"] for x in items) == 40,
        "standalone_keys_match_by_aspect_item_order": all(
            (independent_map[x["column"]]["G"] == "1", independent_map[x["column"]]["F"] == "1") == (x["reverse"], x["short"])
            for x in items),
        "standalone_text_differences_are_declared_rarely_seldom": len(wording_differences) == 4 and all(
            d["codebook"].replace("Rarely", "Seldom") == d["standalone"] for d in wording_differences),
        "observed_items_are_1_to_5": set(np.unique(matrix[~np.isnan(matrix)])) == {1, 2, 3, 4, 5},
        "missing_values_not_imputed": int(np.isnan(matrix).sum()) == 2611,
    }
    evidence_names = ["percival_raw.RData", "PERCIVAL_Codebook_BFAS.xlsx", "BFAS_Items.xlsx",
                      "01 Data Preparation Extern.R", "node_metadata.json", "license.json"]
    out = {
        "status": "passed" if all(checks.values()) else "failed", "checks": checks,
        "scope": "Source and baseline preparation audit only; no fitted sampler or Swedish calibration",
        "source": "https://osf.io/8sv9k/", "license": json.loads((ROOT / "license.json").read_text())["data"]["attributes"]["name"],
        "raw_rows": len(raw), "raw_columns": len(raw.columns),
        "raw_rows_by_wave": {str(k): int(v) for k, v in raw.survey_wave.value_counts().items()},
        "completed_w1": len(before), "excluded_w1": len(before) - len(frame),
        "retained_w1": len(frame), "language_counts_w1": frame.demo_language_survey.value_counts().to_dict(),
        "age_range_w1": [float(frame.demo_age.min()), float(frame.demo_age.max())],
        "bfas_missing_cells_w1": int(np.isnan(matrix).sum()),
        "complete_100_item_profiles_w1": int((~np.isnan(matrix)).all(axis=1).sum()),
        "item_count": len(items), "reverse_count": len(reverse),
        "dictionary_wording_differences": wording_differences,
        "dictionary_note": "First exact-English join failed on four Rarely/Seldom differences. Preserve both texts; match by aspect and within-aspect item order, with all keys and remaining texts verified. No survey response was altered.",
        "missing_by_item": {c: int(frame[c].isna().sum()) for c in item_cols},
        "preparation": "W1, progress 100; longest raw identical-response runs >32 BFAS, >4 SWLS, >8 RSES; exclude >=2 flags. Follow the published preparation script, not a new threshold inferred from the article's prose.",
        "reader_warnings": sorted(set(str(w.message) for w in caught)),
        "warning_scope": "POSIX date constructors are unavailable; timestamps are unused by this audit.",
        "packages": {p: importlib.metadata.version(p) for p in ["rdata", "numpy", "pandas"]},
        "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in evidence_names},
        "audit_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "unresolved": ["Swedish item norms and instrument bridge", "Language non-invariance and transport",
                       "Missingness and measurement error", "Ordinal joint model and held-out validation",
                       "Age scope; these are adult data", "Tendency-to-fiction effect on complete portraits"],
    }
    (ROOT / "item_dictionary.json").write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n")
    (ROOT / "source_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": out["status"], "checks": checks, "retained": len(frame),
                      "complete_profiles": out["complete_100_item_profiles_w1"]}))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
