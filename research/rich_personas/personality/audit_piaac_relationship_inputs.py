"""Aggregate availability audit; never exports survey respondent records."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from build_piaac_model import RAW, SOURCE_SHA256, TRAITS

HERE = Path(__file__).resolve().parent
OUT = HERE / "piaac_relationship_input_audit_2026-11-29.json"


def eligible(row):
    try:
        return (int(row["AGEG10LFS"]) in range(1, 6) and int(row["GENDER_R"]) in (1, 2)
                and math.isfinite(float(row["SPFWT0"])) and float(row["SPFWT0"]) > 0
                and all(math.isfinite(float(row[t])) for t in TRAITS))
    except ValueError:
        return False


def main():
    raw_hash = hashlib.sha256(RAW.read_bytes()).hexdigest()
    if raw_hash != SOURCE_SHA256:
        raise ValueError("Swedish PIAAC input changed")
    with RAW.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=";")
        columns = reader.fieldnames
        rows = list(reader)
    selected = [row for row in rows if eligible(row)]
    codes = ("ISCO08_C", "ISCO08_L", "ISCO1C", "ISCO2C", "ISCO1L", "ISCO2L",
             "ISCOSKIL4", "C2_D05", "C2_D06", "PAIDWORK5", "PAIDWORK12")
    result = {
        "date": "2026-11-29", "source_sha256": raw_hash,
        "source_url": "https://webfs.oecd.org/piaac/cy2-puf-data/CSV/prgswep2.csv",
        "rows": len(rows), "personality_eligible_rows": len(selected),
        "weight_columns_including_main": len([key for key in columns if key.startswith("SPFWT")]),
        "all_rows_code_counts": {key: dict(sorted(Counter(r[key] for r in rows).items())) for key in codes},
        "personality_eligible_code_counts": {key: dict(sorted(Counter(r[key] for r in selected).items())) for key in codes},
        "interpretation": {
            "ISCO_detail": "No usable occupation categories in inspected current/last one-, two- or full-code columns: only 996/999 or 9996/9999.",
            "ISCOSKIL4": "Four populated codes. OECD manual defines current OR last job; resolve current-employment routing and official value labels before fitting.",
            "C2_D05": "Populated candidate status variable; verify labels against codebook. C2_D06 is entirely .n.",
            "limits": "Availability and unweighted counts only, not effect estimates, national frequencies or conditional support after covariate splits."
        }
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(OUT), "rows": len(rows), "personality_eligible": len(selected)}))


if __name__ == "__main__":
    main()
