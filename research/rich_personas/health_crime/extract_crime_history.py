"""Extract published cumulative person rates; run with bundled openpyxl Python.

Reads untouched publisher workbooks. Does not write production code or require a
network connection. Source receipt hashes and exact sheet/cell locators survive.
"""
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "crime_history_sources"
SPECS = {
    2: (4, "any_lagforing"), 3: (5, "at_least_four_lagforingar"),
    4: (6, "violent_lagforing"), 5: (7, "theft_lagforing"),
    6: (8, "fraud_lagforing"), 7: (9, "minor_drug_lagforing"),
    8: (10, "nonminor_drug_lagforing"), 9: (11, "traffic_lagforing"),
    10: (12, "custodial_sentence"), 11: (13, "at_least_three_custodial_sentences"),
    12: (14, "prison_sentence_at_least_two_years"),
}
SOURCE_ID = "bra_birth_cohort_2025"


def extract():
    receipts = json.loads((RAW / "receipts.json").read_text())
    by_name = {Path(r["file"]).name: r for r in receipts}
    tables, checks = {}, []
    for index, (number, key) in SPECS.items():
        name = f"bra_cohort_table_{index:02d}.xlsx"
        path = RAW / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == by_name[name]["sha256"]
        workbook = load_workbook(path, data_only=True)
        cells = []
        for sheet in ("Samtliga", "Kvinnor", "Män"):
            ws = workbook[sheet]
            assert ws["A1"].value.startswith(f"Tabell {number} ")
            age_columns = {c.column: abs(c.value) for c in ws[2]
                           if type(c.value) is int and c.value < 0}
            assert list(age_columns.values()) == [15, 17, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65]
            for row in range(3, ws.max_row + 1):
                cohort = ws.cell(row, 1).value
                if type(cohort) is not int:
                    continue
                previous = -1
                for column, age in age_columns.items():
                    cell = ws.cell(row, column)
                    value = cell.value
                    if value is None or value in (".", ".."):
                        continue  # Unobserved ages never become zero.
                    is_zero_symbol = value in ("−", "–", "-")
                    value = 0 if is_zero_symbol else value
                    assert type(value) in (int, float) and 0 <= value <= 100
                    assert value >= previous
                    assert 1958 <= cohort <= 2007 and cohort + age <= 2023
                    previous = value
                    cells.append({"birth_year": cohort, "sex": sheet, "through_age": age,
                                  "percent": value, "cell": cell.coordinate,
                                  "number_format": cell.number_format,
                                  "explicit_zero_symbol": is_zero_symbol})
        tables[key] = {"table_number": number, "file": str(path.relative_to(ROOT)),
                       "url": by_name[name]["url"], "sha256": by_name[name]["sha256"],
                       "unit": "percent of age-15 source cohort, unique persons meeting this criterion",
                       "cells": cells}
        checks.append({"table": number, "cells": len(cells), "hash_and_monotonicity": "pass"})
    parents = {(c["birth_year"], c["sex"], c["through_age"]): c["percent"]
               for c in tables["any_lagforing"]["cells"]}
    for name, table in tables.items():
        for cell in table["cells"]:
            assert cell["percent"] <= parents[(cell["birth_year"], cell["sex"], cell["through_age"])]
    source = {
        "id": SOURCE_ID, "publisher": "Brottsförebyggande rådet",
        "title": "Födelsekohortstatistik: lagföringsbeslut bland personer folkbokförda i Sverige födda 1958–2007",
        "url": "https://bra.se/rapporter/arkiv/2025-12-02-fodelsekohortstatistik",
        "report_url": by_name["bra_cohort_report.pdf"]["url"], "published": "2025-12-02",
        "reference_year": 2023, "observation_years": [1973, 2023],
        "cohort_birth_years": [1958, 2007], "eligible_population": "Registered in Sweden on the 15th birthday; full identity number; decision made while registered in Sweden.",
        "denominator": "Cohort size at age 15, approximated by SCB population on December 31 before the year of the 15th birthday. Not adjusted for later death/emigration; not a surviving-current-resident denominator.",
        "measurement": "Unique people with a recorded lagföring by the attained-age cutoff; decision age, not offence age. Lagföring includes court decisions, approved penalty orders and prosecution waivers; excludes police summary fines.",
        "limitations": [
            "Not a measure of all actual offending or of current offending; a negative result does not establish innocence or a clean lifetime history.",
            "Adult immigrants are excluded, as are convictions abroad and decisions while not registered in Sweden.",
            "Fixed age-15 denominator means later death/emigration is not fully adjusted. Applying rates to living residents is a transport assumption.",
            "Published age checkpoints are 15,17,20,25 and five-year steps through65; no annual interpolation is identified by these cells.",
            "Figures are rounded to one decimal percentage point. A numerical zero can be rounded; missing cells are not zero.",
            "Offence definitions and enforcement changed during1973–2023. Broad lagföring must not automatically become a prison sentence or a conviction in court.",
            "Fraud covers BrB9 §§1,2,3,3a,3b and the entire Benefit Offences Act2007:612. It does not cover all accounting/tax/financial offences.",
        ],
        "method_pdf_pages": [15, 16, 17, 20, 21, 22, 23],
        "fraud_definition_pdf_page": 76,
    }
    result = {"schema_version": 1, "source": source, "tables": tables,
              "extraction_checks": checks, "subset_check": "all criterion rates <= any-lagföring rate",
              "raw_receipts": receipts}
    (ROOT / "crime_history_evidence.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"tables": len(tables), "cells": sum(len(t["cells"]) for t in tables.values()), "checks": "pass"}))


if __name__ == "__main__":
    extract()
