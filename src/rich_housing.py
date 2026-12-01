"""Person-level registered housing form from SCB's 2025 count table.

This standalone adapter does not alter the population pipeline or its RNGs.
Property-based tenure categories do not establish personal ownership or a
first-hand tenancy. Unknown housing is a sampled category, not homelessness.
"""
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path

from rich_households import JsonStatTable


ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-housing-0.2"
MEASUREMENT_SEMANTICS_VERSION = "scb-registered-housing-2025-0.1"
COMPONENT_ID = "person_registered_housing_form"
SOURCE_ID = "scb_person_housing_form_2025"
RAW = "research/rich_personas/housing_2025/raw"
TABLE_URL = "https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__HE__HE0111__HE0111A/HushallT21B/"
API_URL = "https://api.scb.se/OV0104/v1/doris/sv/ssd/HE/HE0111/HE0111A/HushallT21B"
QUALITY_URL = "https://www.scb.se/contentassets/866982b77909451caf1adfc01409ee79/he0111_kd_2025_260417.pdf"
COUNTIES = ("01", "03", "04", "05", "06", "07", "08", "09", "10", "12", "13",
            "14", "17", "18", "19", "20", "21", "22", "23", "24", "25")
STATES = ("SMAG", "SMBO", "SMHY0", "FBBO", "FBHY0", "SPBO", "OB", "ÖVRIGT")
# Choose one disjoint partition. The source also contains overlapping bands,
# duplicate aliases and all-age totals, none of which is an additional state.
AGE_BANDS = (("-5", 0, 5), ("6-12", 6, 12), ("13-19", 13, 19),
             ("20-24", 20, 24), ("25-29", 25, 29), ("30-39", 30, 39),
             ("40-49", 40, 49), ("50-59", 50, 59), ("060-64", 60, 64),
             ("065-69", 65, 69), ("70-79", 70, 79), ("80+", 80, None))
SEX_CODES = ("1", "2")
ASSUMPTIONS = (
    "Person counts conditional on county, year-end age band and registered legal sex, at 31 December 2025; not household prevalence.",
    "The age-band distribution is transported to the person's exact age. Within-band age differences are unmeasured; 80+ remains open-ended.",
    "Housing is joined independently of other assignments conditional on county/age band/registered sex. Relations with municipality, household composition, income, origin, health and work are unmeasured.",
    "Registered housing can differ from actual residence. The target population is the registered population, excluding asylum seekers and undocumented residents outside that frame.",
    "Tenure is classified from property ownership, not the resident's personal ownership or first-hand/second-hand lease. Small-house categories do not distinguish a detached house from a row house.",
    "Other housing (OB), unknown housing (ÖVRIGT) and special housing (SPBO) are distinct. Unknown does not establish homelessness; special housing does not establish student status, retirement or diagnosis.",
    "Other housing (OB) combines owner-occupied apartments, homes in primarily nonresidential buildings, and cases with missing tenure information. No particular subcategory or unusual living arrangement follows.",
    "Published cells use disclosure-control perturbation (CKM). Normalize the eight state counts, retain the published total and discrepancy, and do not treat either as an unperturbed census count.",
    "This is one focal person's housing assignment. A future linked household must share its housing; this adapter does not independently construct a family joint distribution.",
)
NARRATIVE_POLICY = (
    "Boendeformen bygger på folkbokföring och fastighetens ägarform. Den visar inte om personen "
    "själv äger bostaden eller har ett förstahandskontrakt. Uppgift saknas fastställer ingen viss "
    "bostadssituation. Specialbostad anger inte vilken målgrupp bostaden tillhör eller någon diagnos. "
    "Övrigt boende är en sammanslagen kategori för ägarlägenheter, bostäder i byggnader som främst "
    "används till annat och fall där upplåtelseformen saknas; ingen av delgrupperna är utpekad. "
    "Boendeformen måste inte nämnas. Förenliga vardagsdetaljer får utvecklas som fiktion; antal rum, "
    "hyra, bolån och flyttdatum är inte fastställda av denna tilldelning."
)


def age_band(age):
    """Return the one applicable source band, or None for unsupported input."""
    if isinstance(age, bool) or not isinstance(age, int) or age < 0:
        return None
    return next(code for code, low, high in AGE_BANDS
                if age >= low and (high is None or age <= high))


class HousingSampler:
    """Load and validate every supported slice before any random draw.

    ``sample(base, rng)`` reads county_code, age and registered_sex_code only.
    It never infers a source category from names, pronouns or gender identity.
    Supported inputs consume exactly one draw from the caller's RNG; unsupported
    inputs return an explicit unavailable result without consuming it. Supply a
    separate RNG stream to preserve existing population/component draws.
    """

    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.input_hashes = {}
        documents = {}
        for suffix in ("data", "metadata", "query"):
            relative = f"{RAW}/scb_housing_persons_{suffix}.json"
            raw = (self.root / relative).read_bytes()
            self.input_hashes[relative] = hashlib.sha256(raw).hexdigest()
            documents[suffix] = json.loads(raw)
        self.table = JsonStatTable(documents["data"])
        required = {"Region", "Boendeform", "Kon", "Alder", "ContentsCode", "Tid"}
        if set(self.table.ids) != required:
            raise ValueError("Housing source must contain all six expected dimensions")
        metadata = {v["code"]: v for v in documents["metadata"]["variables"]}
        self.value_labels = {}
        for state in STATES:
            try:
                label = self.table.labels["Boendeform"][state]
                meta = metadata["Boendeform"]
                expected = meta["valueTexts"][meta["values"].index(state)]
            except (KeyError, ValueError, IndexError) as exc:
                raise ValueError(f"Missing housing label: {state}") from exc
            if not isinstance(label, str) or not label or label != expected:
                raise ValueError(f"Housing label disagrees with source metadata: {state}")
            self.value_labels[state] = label
        relative = f"{RAW}/scb_housing_persons_data.json"
        self.sources = {SOURCE_ID: {
            "id": SOURCE_ID, "title": documents["metadata"]["title"], "publisher": "SCB",
            "table": "HushallT21B", "unit": "person", "reference_year": 2025,
            "reference_period": "31 December 2025", "url": TABLE_URL, "api_url": API_URL,
            "quality_url": QUALITY_URL, "cache": relative,
            "sha256": self.input_hashes[relative],
            "metadata_cache": f"{RAW}/scb_housing_persons_metadata.json",
            "query_cache": f"{RAW}/scb_housing_persons_query.json",
            "note": copy.deepcopy(documents["data"].get("note", [])),
            "limitations": list(ASSUMPTIONS),
        }}
        self._slices = {}
        for county, sex, (code, _, _) in itertools.product(COUNTIES, SEX_CODES, AGE_BANDS):
            coordinates = {"Region": county, "Kon": sex, "Alder": code,
                           "ContentsCode": "HE0111AA", "Tid": "2025"}
            counts = []
            for state in (*STATES, "TOT"):
                try:
                    count = self.table.get(**coordinates, Boendeform=state)
                except (KeyError, IndexError, ValueError) as exc:
                    raise ValueError(f"Invalid housing source cell {coordinates}, {state}") from exc
                if count is None or not float(count).is_integer():
                    raise ValueError(f"Missing or noninteger housing source cell {coordinates}, {state}")
                counts.append(count)
            denominator = sum(counts[:-1])
            if denominator <= 0:
                raise ValueError(f"Housing slice has no positive state counts: {coordinates}")
            self._slices[(county, sex, code)] = {
                "coordinates": coordinates,
                "state_counts": [{"value": state, "count": count}
                                 for state, count in zip(STATES, counts[:-1])],
                "denominator": denominator, "published_total": counts[-1],
                "sum_minus_published_total": denominator - counts[-1],
            }

    def registry_metadata(self):
        return {
            "version": VERSION, "sampling_unit": "person", "source_ids": [SOURCE_ID],
            "reference_period": "31 December 2025",
            "components": [{"id": COMPONENT_ID, "label_sv": "Registrerad boendeform",
                            "unit": "person", "domain": "housing", "enabled": True,
                            "measurement_semantics_version": MEASUREMENT_SEMANTICS_VERSION,
                            "source_ids": [SOURCE_ID], "narrative_policy": NARRATIVE_POLICY}],
            "county_codes": list(COUNTIES), "registered_sex_codes": list(SEX_CODES),
            "age_bands": [{"code": code, "minimum": low, "maximum": high}
                          for code, low, high in AGE_BANDS],
            "states": list(STATES), "value_labels": dict(self.value_labels),
            "normalization": "eight state counts including unknown; published TOT is retained separately",
            "rng_contract": "one caller-owned draw for supported input; no draw for unsupported input",
            "limitations": list(ASSUMPTIONS),
        }

    def audit_slices(self):
        """Return source-bound counts and CKM discrepancies for all 504 slices."""
        slices = copy.deepcopy(list(self._slices.values()))
        deltas = [s["sum_minus_published_total"] for s in slices]
        return {"adapter_version": VERSION, "source_id": SOURCE_ID,
                "input_hashes": dict(self.input_hashes), "slice_count": len(slices),
                "state_cell_count": len(slices) * len(STATES),
                "missing_cells": 0, "positive_denominators": len(slices),
                "normalization": "sum of eight state counts, not published TOT",
                "nonzero_total_discrepancies": sum(delta != 0 for delta in deltas),
                "minimum_total_discrepancy": min(deltas), "maximum_total_discrepancy": max(deltas),
                "slices": slices}

    def sample(self, base, rng):
        county, sex, age = (base.get(k) for k in ("county_code", "registered_sex_code", "age"))
        code = age_band(age)
        reasons = []
        if county not in COUNTIES:
            reasons.append("unsupported county_code; no national or municipality fallback")
        if sex not in SEX_CODES:
            reasons.append("unsupported registered_sex_code; not inferred from identity or name")
        if code is None:
            reasons.append("age must be a nonnegative integer for the year-end age bands")
        result = {"assignments": [], "unavailable": [], "assumptions": list(ASSUMPTIONS),
                  "receipt": {"adapter_version": VERSION, "source_ids": [SOURCE_ID],
                              "input_hashes": dict(self.input_hashes)}}
        if reasons:
            result["unavailable"].append({"id": COMPONENT_ID, "source_ids": [SOURCE_ID],
                                          "reason": "; ".join(reasons)})
            result["receipt"].update(status="unavailable", rng_draws=0)
            return result
        cell = copy.deepcopy(self._slices[(county, sex, code)])
        uniform = rng.random()
        if (isinstance(uniform, bool) or not isinstance(uniform, (int, float))
                or not math.isfinite(uniform) or not 0 <= uniform < 1):
            raise ValueError("Housing RNG must return a finite number in [0,1)")
        target, cumulative = uniform * cell["denominator"], 0
        for item in cell["state_counts"]:
            cumulative += item["count"]
            if target < cumulative:
                value, count = item["value"], item["count"]
                break
        else:
            raise ValueError("Housing population draw failed")
        distribution = {"states": list(STATES), "state_counts": cell["state_counts"],
                        "denominator": cell["denominator"], "selected_count": count,
                        "selected_probability": count / cell["denominator"],
                        "published_total": cell["published_total"],
                        "sum_minus_published_total": cell["sum_minus_published_total"]}
        coordinates = {**cell["coordinates"], "Boendeform": value}
        result["assignments"].append({
            "id": COMPONENT_ID, "label_sv": "Registrerad boendeform", "value": value,
            "value_sv": self.value_labels[value], "value_labels": dict(self.value_labels),
            "origin": "empirical_assignment", "unit": "person", "reference_period": "31 December 2025",
            "reference_year": 2025, "measurement_semantics_version": MEASUREMENT_SEMANTICS_VERSION,
            "source_ids": [SOURCE_ID], "conditioning": {"county_code": county, "age_band": code,
                                                           "registered_sex": sex},
            "source_cell": coordinates, "distribution": distribution, "draw": uniform,
            "notes": [*ASSUMPTIONS, NARRATIVE_POLICY],
        })
        result["receipt"].update(status="assigned", rng_draws=1, coordinates=coordinates,
                                  exact_age=age, draw=uniform, state_sum=cell["denominator"],
                                  published_total=cell["published_total"],
                                  sum_minus_published_total=cell["sum_minus_published_total"])
        return result
