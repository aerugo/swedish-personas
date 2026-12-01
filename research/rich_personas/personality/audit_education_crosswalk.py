"""Reconcile actual SUN/ISCED97 key rows at a shared, non-invented resolution."""
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEYS = {
    "sun2020_isced2011_isced97.xlsx": (
        "abe9b7f9f44d93a40c7cf09747e3eb17d5138b75a2f0705cb4c247dbfc5cfe8f",
        "https://www.scb.se/contentassets/aeeedec0e28c465aa524429407dcd5ba/nyckel-sun-2020_isced2011_isced97.xlsx"),
    "sun2020_niva_old.xlsx": (
        "492d5c6440f6c76d66c34a9d6726c2ae5e57039ed40fe8b35045d6a53c9c182f",
        "https://www.scb.se/contentassets/aeeedec0e28c465aa524429407dcd5ba/nyckel_sun_2020-sun_niva_old.xlsx"),
}
SCB_COMMON = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 1, "6": 2, "7": 2}
PIAAC_COMMON = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 2}


def extract(filename, sheet):
    path = HERE / "raw" / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != KEYS[filename][0]:
        raise ValueError("SCB education key changed")
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    result = {}
    with zipfile.ZipFile(path) as z:
        strings = ["".join(x.itertext()) for x in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("s:si", ns)]
        for row in ET.fromstring(z.read(f"xl/worksheets/sheet{sheet}.xml")).findall(".//s:row", ns):
            cells = {}
            for cell in row.findall("s:c", ns):
                value = cell.find("s:v", ns)
                if value is not None:
                    cells[re.sub("[0-9]", "", cell.get("r"))] = strings[int(value.text)] if cell.get("t") == "s" else value.text
            if re.fullmatch(r"\d{3}", cells.get("A", "")):
                if cells["A"] in result:
                    raise ValueError("Duplicate SUN code")
                result[cells["A"]] = {"label": cells["B"], "code": cells["C"], "row": int(row.get("r"))}
    return result


def audit():
    # The official workbook explicitly names sheet 2 SUN2000/ISCED97.
    # SUN2020 leaves its level structure unchanged (SCB manual pp.2,13–14).
    isced = extract("sun2020_isced2011_isced97.xlsx", 2)
    old = extract("sun2020_niva_old.xlsx", 1)
    known = {c for c, r in old.items() if r["code"] in SCB_COMMON}
    if len(known) != 47 or not known.issubset(isced):
        raise ValueError("Unexpected detailed SUN coverage")
    rows, possibilities = [], defaultdict(set)
    for code in sorted(known):
        category = isced[code]["code"]
        # Conservative unions where this key does not distinguish PIAAC subtypes.
        candidates = {"1": [1], "2": [1], "3C": [1, 2], "3A": [2],
                      "4A": [3], "4C": [3], "5B": [4], "5A": [5, 6], "6": [6]}[category]
        scb = old[code]["code"]
        common = {PIAAC_COMMON[c] for c in candidates}
        if common != {SCB_COMMON[scb]}:
            raise ValueError("Merged classification crosses a boundary")
        possibilities[scb].update(candidates)
        rows.append({"sun_code": code, "scb_group": scb, "isced97": category,
                     "possible_piaac_categories": candidates, "common_group": SCB_COMMON[scb],
                     "niva_old_sheet": 1, "niva_old_row": old[code]["row"],
                     "isced97_sheet": 2, "isced97_row": isced[code]["row"]})
    return {"version": "sun-piaac-common-education-0.1", "active": False,
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "sources": {k: {"sha256": v[0], "url": v[1]} for k, v in KEYS.items()},
        "piaac_codebook_locator": "EDCAT6_TC1, sheet1 row2199; verified in occupation fit codebook receipt",
        "sun_level_continuity_source": "https://www.scb.se/dokumentation/klassifikationer-och-standarder/svensk-utbildningsnomenklatur-sun/",
        "scb_to_common": SCB_COMMON, "piaac_to_common": PIAAC_COMMON,
        "common_groups": {"0": "ISCED97 below postsecondary, merged",
                          "1": "ISCED97 4 and 5B, merged",
                          "2": "ISCED97 5A and 6, merged"},
        "scb_possible_piaac": {k: sorted(v) for k, v in possibilities.items()},
        "rows": rows,
        "limitations": ["Aligned classification groups do not equate register and self-reported attainment.",
            "No unobserved degree, exact duration or qualification is assigned to a persona.",
            "Unknown/missing education stays unmapped; ISCED2011 is not substituted for ISCED97."]}


if __name__ == "__main__":
    result = audit()
    (HERE / "education_crosswalk_audit_2026-11-29.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"checked_detailed_codes": len(result["rows"]), "mapping": result["scb_to_common"]}))
