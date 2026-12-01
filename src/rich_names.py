"""Reuse v3's Swedish naming evidence without turning names into identities.

The output is a fictional identifier sampled from historical name data plus
explicit modeling. Municipal newborn patterns are not all-age municipal stocks.
This adapter does not assign ethnicity, religion, gender identity or heritage.
"""
import bisect
import copy
import csv
import hashlib
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from name_kommun import KommunNames, weight_exponent
from surname_tilt import COUNTY_LANDSDEL, SurnameTilt

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-names-0.1"
NAMING_PAGE = "https://www.scb.se/BE0001"
LOCAL_PAGE = ("https://www.scb.se/hitta-statistik/statistik-efter-amne/befolkning-och-levnadsforhallanden/"
              "ovrigt/namnstatistik/pong/tabell-och-diagram/nyfodda--tilltalsnamn-per-lan-och-kommun-uppdateras-ej/"
              "namn--nyfodda-per-lan-och-kommun-2012-2022/")
SURNAME_PAGE = "https://www.scb.se/hitta-statistik/redaktionellt/efternamn-som-slutar-pa--son-klart-vanligast/"
API = "https://api.scb.se/OV0104/v1/doris/sv/ssd/BE/BE0001/"

LIMITATIONS = [
    "Historical 2020–22 name evidence; SCB ceased name-statistics production in 2024. Not current full-population calibration.",
    "Given-name and surname pools omit names below publication thresholds; their joint distribution is modeled independently.",
    "Municipality is current residence, not established birthplace; transporting newborn local fashions to older residents is a model prior.",
    "The v3 local factor uses population-proportional naming volumes, released municipal counts as a national-share proxy, tau=4, pooled missing=1, clipping0.1–8, and an age fade1965–2005. Missing annual cells are0–2; across three years they can total0–6.",
    "Local spelling groups are matched to their displayed spelling only. Alternative-spelling membership is unavailable; no sound-alike grouping is invented.",
    "The 25 regional surname ratios use rounded2021 rates, 2025 population weights and 2020 national counts. Exact canonical spelling receives the group factor as a model transport, not a measured spelling-specific probability.",
    "Registered-sex naming tables do not determine gender identity, pronouns, a preferred name, religion, ethnicity or ancestry. Birth country and name heritage do not enter this adapter.",
]


def _rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class _NameTable:
    def __init__(self, weights):
        self.weights = {name: float(weight) for name, weight in sorted(weights.items())
                        if math.isfinite(float(weight)) and float(weight) > 0}
        if not self.weights:
            raise ValueError("No positive name weights available")
        self.names, self.cumulative = [], []
        running = 0.0
        for name, weight in self.weights.items():
            running += weight
            self.names.append(name)
            self.cumulative.append(running)
        self.total = running

    def sample(self, rng):
        draw = rng.random()
        name = self.names[min(bisect.bisect_right(self.cumulative, draw * self.total), len(self.names) - 1)]
        return name, {"uniform_draw": draw, "selection_probability": self.weights[name] / self.total,
                      "probability_type": "normalized_model_sampling_weight", "candidate_count": len(self.names)}


class RichNameSampler:
    def __init__(self, root=ROOT, surname_mode="measured_only", local_names=True, age_sd=13.0):
        self.root = Path(root).resolve()
        if self.root != ROOT.resolve():
            raise ValueError("v3 naming modules read this repository's data; root must be the module repository")
        if surname_mode not in {"measured_only", "v3_lookalike", "national"}:
            raise ValueError("surname_mode must be measured_only, v3_lookalike or national")
        if not math.isfinite(age_sd) or age_sd <= 0:
            raise ValueError("age_sd must be positive and finite")
        self.surname_mode, self.local_names, self.age_sd = surname_mode, bool(local_names), age_sd
        self.missing = []
        self.stock, self.mean_age, self.cohort, self.newborn = defaultdict(dict), {}, defaultdict(dict), defaultdict(dict)
        for r in _rows(self.root / "data/scb/given_names_2020.csv"):
            code = r["Tilltalsnamn"]
            if code[-1:] in {"M", "K"}:
                self.stock["1" if code[-1] == "M" else "2"][r["Tilltalsnamn_text"].strip()] = float(r["count"])
        self.surname_counts = {r["Efternamn_text"].strip(): float(r["count"])
                               for r in _rows(self.root / "data/scb/surnames_2020.csv")}
        optional = (("given_names_mean_age_2020", self._load_mean),
                    ("given_names_top100_by_birth_year", self._load_cohort),
                    ("newborn_names_1998_2022", self._load_newborn))
        for filename, loader in optional:
            path = self.root / f"data/scb/{filename}.csv"
            if path.exists():
                loader(_rows(path))
            else:
                self.missing.append(str(path.relative_to(self.root)))
        self.local = self.regional = None
        if self.local_names:
            try:
                self.local = KommunNames()
            except FileNotFoundError as error:
                self.missing.append(str(error.filename))
        if surname_mode != "national":
            try:
                self.regional = SurnameTilt()
            except FileNotFoundError as error:
                self.missing.append(str(error.filename))
        self._surname_tables = {None: _NameTable(self.surname_counts)}
        self._surname_factors = {}
        self._surname_residual = {}
        if self.regional:
            for name in self.surname_counts:
                factors = (self.regional.factors(name) if surname_mode == "v3_lookalike" else
                           self.regional.measured.get(name.casefold(), {k: 1.0 for k in self.regional.share}))
                if any(abs(value - 1) > 1e-12 for value in factors.values()):
                    self._surname_factors[name] = factors
            total = sum(self.surname_counts.values())
            selected_total = sum(self.surname_counts[name] for name in self._surname_factors)
            for region in self.regional.share:
                selected_region = sum(self.surname_counts[name] * factors[region]
                                      for name, factors in self._surname_factors.items())
                residual = (total - selected_region) / (total - selected_total)
                if not math.isfinite(residual) or residual <= 0:
                    raise ValueError("Regional surname weights leave no positive residual for other names")
                self._surname_residual[region] = residual
                self._surname_tables[region] = _NameTable({name: count * self._surname_factors.get(name, {}).get(region, residual)
                                                          for name, count in self.surname_counts.items()})
        self.sources = self._sources()
        paths = ["src/name_kommun.py", "src/surname_tilt.py", "src/structure.py",
                 "data/scb_municipality_2025.csv", "data/scb_county_age_sex_marital_2025.csv",
                 "data/scb/newborn_names_kommun_2020_2022.csv", "data/scb/surname_landsdel_2021.csv",
                 "data/scb/given_names_2020.csv", "data/scb/surnames_2020.csv",
                 "data/scb/given_names_mean_age_2020.csv", "data/scb/given_names_top100_by_birth_year.csv",
                 "data/scb/newborn_names_1998_2022.csv"]
        paths += [f"data/scb_names_kommun/be0001namntab50-{year}.xlsx" for year in (2020, 2021, 2022)]
        self.input_hashes = {path: hashlib.sha256((self.root / path).read_bytes()).hexdigest()
                             for path in paths if (self.root / path).exists()}

    def _load_mean(self, rows):
        for r in rows:
            code = r["Tilltalsnamn"]
            if code[-1:] in {"M", "K"}:
                self.mean_age[("1" if code[-1] == "M" else "2", r["Tilltalsnamn_text"].strip())] = float(r["count"])

    def _load_cohort(self, rows):
        for r in rows:
            self.cohort[(r["Tilltalsnamn"][0], int(r["Tid"]))][r["Tilltalsnamn_text"].strip()] = float(r["count"])

    def _load_newborn(self, rows):
        for r in rows:
            self.newborn[(r["Kon"], int(r["Tid"]))][r["Tilltalsnamn_text"].strip()] = float(r["count"])

    def _sources(self):
        manifest = json.loads((self.root / "data/grounded_sources/manifest.json").read_text())
        records = manifest.get("sources", manifest)
        sources = {key: copy.deepcopy(records[key]) for key in
                   ("scb_given_names_2020", "scb_given_names_birth_year", "scb_surnames_2020",
                    "scb_municipalities_2025", "scb_population_2025") if key in records}
        definitions = {
            "scb_names_mean_age_2020": (API + "BE0001G/BE0001T08AR", 2020,
                "Mean age by registered-sex calling name; used in an explicitly modeled Gaussian age prior"),
            "scb_names_newborn_1998_2022": (API + "BE0001D/BE0001Nyfodda", "1998–2022",
                "Published named-newborn calling-name counts by naming year and registered sex; naming year is not exactly birth year"),
            "scb_names_municipal_2020_2022": (LOCAL_PAGE, "2020–2022",
                "Annual named-newborn counts by registered sex, county and municipality; only cells of at least3, alternative spellings grouped"),
            "scb_surnames_regional_2021": (SURNAME_PAGE, 2021,
                "25 selected surname spelling groups: rounded bearers per1000 residents in three landsdelar; not all surnames or municipalities"),
        }
        for key, (url, year, measure) in definitions.items():
            sources[key] = {"publisher": "Statistics Sweden (SCB)", "title": key, "url": url,
                            "reference_year": year, "measure": measure, "verified": "2026-11-28"}
        return sources

    @staticmethod
    def _context(base):
        sex = str(base.get("registered_sex_code", ""))
        if sex not in {"1", "2"}:
            sex = {"Man": "1", "Kvinna": "2"}.get(base.get("sex"))
        if sex not in {"1", "2"}:
            raise ValueError("Naming table requires registered sex1/2; do not infer it from gender identity or a name")
        year = base.get("birth_year")
        if type(year) is not int:
            reference = base.get("grounded_dossier", {}).get("population_reference_year", base.get("reference_year"))
            age = base.get("age")
            if type(reference) is not int or type(age) is not int or age < 0:
                raise ValueError("Naming requires birth_year or explicit reference_year and age")
            year = reference - age
        kommun = str(base.get("kommun_code", "")).zfill(4)
        county = str(base.get("county_code", "")).zfill(2)
        return sex, year, kommun, county

    @lru_cache(maxsize=256)
    def _given_table(self, sex, year, kommun):
        source_ids, notes = [], []
        if year >= 1998 and self.newborn.get((sex, min(year, 2022))):
            weights = dict(self.newborn[(sex, min(year, 2022))])
            basis = "published_naming_year_weights"
            source_ids = ["scb_names_newborn_1998_2022"]
            notes.append("Naming year approximates birth year; population includes registered named newborns, not all present-day members of the cohort.")
            if year > 2022:
                notes.append("No later naming table in cache; 2022 fashions carried forward as a model prior.")
        else:
            exact = self.cohort.get((sex, max(1922, min(year, 2021))), {})
            common_names = {name for (s, _), names in self.cohort.items() if s == sex for name in names}
            weights = {}
            for name, count in self.stock[sex].items():
                if name in common_names and exact:
                    weights[name] = exact.get(name, 0.0)
                else:
                    z = (2020 - year - self.mean_age.get((sex, name), 40.0)) / self.age_sd
                    weights[name] = count * math.exp(-.5 * z * z) / (self.age_sd * math.sqrt(2 * math.pi))
            source_ids = ["scb_given_names_2020", "scb_names_mean_age_2020", "scb_given_names_birth_year"]
            basis = "v3_style_cohort_plus_mean_age_model"
            notes.append("National top100 names use observed surviving-resident cohort counts; other names use stock × Gaussian(mean_age, sd). Missing mean age uses40; units and historical populations are combined by model assumption.")
            if year < 1922:
                notes.append("Top100 cohort clamped to1922; age-model tail remains an extrapolation.")
        exponent = weight_exponent(year) if self.local_names and self.local else 0.0
        factors = self.local.factors.get((sex, kommun), {}) if self.local else {}
        local_applied = bool(exponent and factors)
        if local_applied:
            weights = {name: weight * factors.get(name.casefold(), 1.0) ** exponent for name, weight in weights.items()}
            source_ids.extend(["scb_names_municipal_2020_2022", "scb_municipalities_2025"])
            notes.append("v3 shrunken municipal factor raised to the v3 birth-cohort exponent, followed by exact normalization; neither national nor local full-population calibration is implied.")
        return _NameTable(weights), {"basis": basis, "source_ids": source_ids, "notes": notes,
                                    "municipal_factor_applied": local_applied, "municipal_age_exponent": exponent,
                                    "municipality": kommun, "registered_sex": sex, "birth_year": year}

    def given_distribution(self, base):
        sex, year, kommun, _ = self._context(base)
        table, metadata = self._given_table(sex, year, kommun)
        return {name: weight / table.total for name, weight in table.weights.items()}, copy.deepcopy(metadata)

    def surname_distribution(self, county_code):
        region = COUNTY_LANDSDEL.get(str(county_code).zfill(2)) if self.regional else None
        table = self._surname_tables[region]
        return {name: weight / table.total for name, weight in table.weights.items()}

    def sample(self, base, rng):
        sex, year, kommun, county = self._context(base)
        table, metadata = self._given_table(sex, year, kommun)
        first, given_receipt = table.sample(rng)
        region = COUNTY_LANDSDEL.get(county) if self.regional else None
        last, surname_receipt = self._surname_tables[region].sample(rng)
        surname_sources = ["scb_surnames_2020"]
        if region:
            surname_sources.extend(["scb_surnames_regional_2021", "scb_population_2025"])
        surname_basis = ("national_stock_fallback" if region is None else
                         "regional_group_ratio_model" if last in self._surname_factors else "regional_residual_mass_model")
        if region and self.surname_mode == "v3_lookalike" and last.casefold() not in self.regional.measured and last in self._surname_factors:
            surname_basis = "v3_unmeasured_lookalike_model"
        assignments = [
            {"attribute": "fictional_given_name", "value": first, "origin": "model_prior_assignment",
             "source_ids": metadata["source_ids"], "sampling": {**given_receipt, **copy.deepcopy(metadata)},
             "interpretation": "Fictional identifier; historical table weights plus explicitly modeled age/local transport, not identity evidence"},
            {"attribute": "fictional_surname", "value": last, "origin": "model_prior_assignment",
             "source_ids": surname_sources, "sampling": {**surname_receipt, "basis": surname_basis,
                "landsdel": region, "surname_mode": self.surname_mode,
                "regional_factor": self._surname_factors.get(last, {}).get(region, self._surname_residual.get(region, 1.0))},
             "interpretation": "Fictional surname; no inference of ancestry, ethnicity, family relationships or faith"},
        ]
        return {"first_name": first, "last_name": last, "name": first + " " + last,
                "assignments": assignments, "receipt": {"version": VERSION, "origin": "model_prior_assignment",
                    "registered_sex": sex, "birth_year": year, "municipality": kommun, "county": county,
                    "age_is_lower_bound": bool(base.get("age_is_lower_bound")), "surname_mode": self.surname_mode,
                    "missing_inputs": list(self.missing), "limitations": list(LIMITATIONS)},
                "sources": {key: copy.deepcopy(self.sources[key]) for a in assignments for key in a["source_ids"]}}

    def registry_metadata(self):
        return {"version": VERSION, "unit": "fictional_person_identifier", "population_calibrated": False,
                "surname_mode": self.surname_mode, "local_names": self.local_names, "age_sd": self.age_sd,
                "source_ids": sorted(self.sources), "missing_inputs": list(self.missing),
                "given_stock_names_by_registered_sex": {key: len(value) for key, value in self.stock.items()},
                "surname_stock_names": len(self.surname_counts), "measured_regional_surname_groups": len(self.regional.measured) if self.regional else 0,
                "limitations": list(LIMITATIONS)}


def apply_name(base, naming):
    """Copy a pre-prose PopulationSampler record; preserve old naming receipts.

    Only existing identifier fields and the leading old identifier in base facts
    change. Demographic values, fact provenance and the person's UUID stay fixed.
    Preferred names later invented by a model require their own distinct receipt.
    """
    if "texts" in base or "life_record" in base:
        raise ValueError("Apply names to a base record before life/prose generation; do not silently rename a completed portrait")
    if naming.get("name") != f"{naming.get('first_name', '')} {naming.get('last_name', '')}":
        raise ValueError("Name fields disagree; retain the adapter's complete naming result")
    assigned = {a.get("attribute"): a.get("value") for a in naming.get("assignments", [])}
    if assigned.get("fictional_given_name") != naming.get("first_name") or assigned.get("fictional_surname") != naming.get("last_name"):
        raise ValueError("Name fields and naming provenance disagree")
    result = copy.deepcopy(base)
    old_name = result.get("name", "")
    old_genitive = old_name if old_name.lower().endswith(("s", "x", "z")) else old_name + "s"
    new_name = naming["name"]
    new_genitive = new_name if new_name.lower().endswith(("s", "x", "z")) else new_name + "s"
    for key in ("name", "first_name", "last_name"):
        result[key] = naming[key]
    dossier = result.get("grounded_dossier")
    old_assignments = []
    if dossier is not None:
        dossier.setdefault("identity", {})["name"] = new_name
        for fact in dossier.get("facts", []):
            text = fact.get("text", "")
            # Names ending s/x/z have identical subject/genitive forms. The
            # PopulationSampler education fact is the one possessive template.
            possessive = old_genitive != old_name or fact.get("provenance", {}).get("attribute") == "education"
            if old_name and possessive and text.startswith(old_genitive + " "):
                fact["text"] = new_genitive + text[len(old_genitive):]
            elif old_name and text.startswith(old_name + " "):
                fact["text"] = new_name + text[len(old_name):]
        old_assignments = [a for a in dossier.get("assignments", []) if a.get("attribute") in {"fictional_given_name", "fictional_surname"}]
        dossier["assignments"] = [a for a in dossier.get("assignments", []) if a.get("attribute") not in {"fictional_given_name", "fictional_surname"}] + copy.deepcopy(naming["assignments"])
        dossier.setdefault("sources", {}).update(copy.deepcopy(naming["sources"]))
        dossier.setdefault("limitations", []).extend(note for note in naming["receipt"].get("limitations", LIMITATIONS)
                                                     if note not in dossier.get("limitations", []))
    result["naming_receipt"] = {**copy.deepcopy(naming["receipt"]), "previous_identifier": {
        "name": base.get("name"), "first_name": base.get("first_name"), "last_name": base.get("last_name")},
        "previous_assignments": old_assignments}
    return result
