"""Reproducible statistical seeds, independent of the language model.

This is a bounded model of Sweden's registered population in 2025, not a
microdata reconstruction. Exact cached cells, draws and approximations travel
with each seed. Unmeasured attributes stay unknown. No sampling step is allowed
to turn registered sex into pronouns, marriage into partner gender, an employee
complement into unemployment, or an annual specialist contact into prevalence.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/grounded_sources/manifest.json"
FIELDS = (
    "persona", "cultural_background", "professional_persona", "skills_and_expertise",
    "hobbies_and_interests", "career_goals_and_ambitions", "sports_persona",
    "arts_persona", "travel_persona", "culinary_persona", "healthcare_persona",
)
# Allocation changes affect narrative coverage only, never the statistical draws.
# v2 retains highest completed education in its professional field and ledger,
# without requiring the main biography to recite the education register.
NARRATIVE_ALLOCATION_POLICY = "grounded-field-allocation-v2"
MARITAL = {"OG": "ogift", "G": "gift", "SK": "skild", "ÄNKL": "änka eller änkling"}
BACKGROUND = {
    "08": "utrikes född", "4": "inrikes född med två utrikes födda föräldrar",
    "5": "inrikes född med en inrikes och en utrikes född förälder",
    "6": "inrikes född med två inrikes födda föräldrar",
}
HEALTH_TEXT = {
    "Allergi": "uppger allergi", "Astma": "uppger astma", "Diabetes": "uppger diabetes",
    "Eksem": "uppger eksem", "Huvudvärk": "uppger huvudvärk", "Högt blodtryck": "uppger högt blodtryck",
    "Inkontinens": "uppger inkontinens", "Magtarmbesvär": "uppger mag- och tarmbesvär",
    "Tinnitus": "uppger tinnitus", "Yrsel": "uppger yrsel",
    "Svår värk i rygg mm": "uppger svår värk i ryggen eller liknande besvär",
    "Svår värk i rörelseorganen": "uppger svår värk i rörelseorganen",
    "Obesitas (BMI 30,0 eller högre)": "tillhör kategorin BMI 30 eller högre enligt självrapporterade uppgifter",
    "Svår ängslan, oro eller ångest": "uppger svår ängslan, oro eller ångest",
    "Diagnosen depression av läkare": "uppger att en läkare har ställt diagnosen depression",
    "Svåra sömnbesvär": "uppger svåra sömnbesvär",
}
LIMITATIONS = [
    "The base population is Sweden's registered population in 2025; cells are aggregate counts, not individual records.",
    "Municipality is sampled by its population share within county, independently of age, registered sex and marital status. Municipality-specific conditional distributions are not established.",
    "Background and education are drawn independently conditional on county, age and registered sex; their unobserved joint distribution is not reconstructed.",
    "National 2024 employee rates conditional on age band, registered sex and education are transported to the 2025 base. Geographic, background and within-band age employment differences are not reconstructed.",
    "Industry is conditional on occupation, age band and registered sex; its remaining relationship with education and geography is not established.",
    "2024 national health-survey rates are transported to 2025. One available health indicator is randomly selected per adult independently of its outcome. This observation policy is not a population prevalence or disclosure estimate. No health comorbidity distribution is asserted.",
    "Fictional names use truncated historical name tables as a naming aid. Their joint distribution with age, origin, municipality and marital status is not calibrated; no identity or heritage is inferred from a name.",
    "Pronouns, gender identity, sexual orientation, partner gender, household composition, income, religion, politics, disability and criminal history remain unknown unless separately sourced. Unknown never means absent.",
    "An unselected health condition is unknown; a negative selected indicator is not evidence of general good health. No care access, treatments, disability or daily impact is inferred.",
    "Survey confidence intervals and register disclosure-control limits are retained. This sampler does not claim a validated full joint population model or production release approval.",
]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def work_band(age):
    if not 16 <= age <= 69:
        return None
    return "16-24" if age < 25 else "065-69" if age >= 65 else f"{age // 5 * 5}-{age // 5 * 5 + 4}"


def health_band(age):
    return None if age < 16 else "16-29" if age < 30 else "30-44" if age < 45 else "45-64" if age < 65 else "65-84" if age < 85 else "85-"


class Distribution:
    def __init__(self, rows, weight="count"):
        self.weight = weight
        self.rows, self.cumulative = [], []
        total = 0.0
        for row in rows:
            n = float(row[weight])
            if not math.isfinite(n) or n < 0:
                raise ValueError("Invalid statistical cell weight")
            if n:
                total += n
                self.rows.append(row)
                self.cumulative.append(total)
        if not self.rows:
            raise ValueError("Empty conditional distribution; refusing a guessed fallback")
        self.total = total

    def sample(self, rng):
        draw = rng.random()
        row = self.rows[bisect.bisect_right(self.cumulative, draw * self.total)]
        return row, {"cell": dict(row), "numerator": float(row[self.weight]),
                     "denominator": self.total, "probability": float(row[self.weight]) / self.total,
                     "uniform_draw": draw}


def grouped(rows, keys, weight="count"):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return {key: Distribution(values, weight) for key, values in groups.items()}


class PopulationSampler:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.manifest = json.loads((self.root / "data/grounded_sources/manifest.json").read_text())
        self.code_sha256 = sha256(__file__)
        self.manifest_sha256 = sha256(self.root / "data/grounded_sources/manifest.json")
        self.sources = self.manifest["sources"]
        # Hash-check *all* supporting extracts, queries and metadata, before using a cell.
        for relative, expected in self.manifest["files"].items():
            path = (self.root / relative).resolve()
            if not path.is_relative_to(self.root.resolve()) or sha256(path) != expected:
                raise ValueError(f"Source integrity check failed: {relative}")
        self.base = Distribution(self.read("scb_population_2025"), "population")
        self.municipality = grouped(self.read("scb_municipalities_2025"), ["county_code"], "population")
        self.background = grouped(self.read("scb_background_2025"), ["Region", "Alder", "Kon"])
        self.education = grouped(self.read("scb_education_2025"), ["Region", "Alder", "Kon"])
        self.occupation = grouped(self.read("scb_occupation_2024"), ["Alder", "Kon", "UtbNivaSun2020"])
        self.industry = grouped(self.read("scb_industry_2024"), ["Yrke2012", "Alder", "Kon"])
        raw = json.loads((self.root / self.sources["scb_education_denominator_2024"]["cache_path"]).read_text())
        self.employee_denominators, self.employee_denominator_cells = Counter(), defaultdict(list)
        for item in raw["data"]:
            region, education, age, sex, year = item["key"]
            band = work_band(int(age.rstrip("+")))
            if band:
                key = (band, sex, education)
                n = float(item["values"][0])
                if n < 0 or not math.isfinite(n):
                    raise ValueError("Invalid population denominator")
                self.employee_denominators[key] += n
                self.employee_denominator_cells[key].append({"key": item["key"], "count": n})
        for key, distribution in self.occupation.items():
            denominator = self.employee_denominators[key]
            if denominator <= 0 or distribution.total > denominator:
                raise ValueError(f"Employee numerator/denominator incompatible for {key}")
        self.given = grouped(self.read("scb_given_names_2020"), ["registered_sex"])
        self.given_birth_year = grouped(self.read("scb_given_names_birth_year"), ["registered_sex", "Tid"])
        self.surnames = Distribution(self.read("scb_surnames_2020"))
        self.health = defaultdict(list)
        for source_id in [f"fhm_health_{i}_2024" for i in range(4)]:
            source = self.sources[source_id]
            meta = json.loads((self.root / source["metadata_path"]).read_text())
            raw = json.loads((self.root / source["cache_path"]).read_text())
            labels = {v["code"]: dict(zip(v["values"], v["valueTexts"])) for v in meta["variables"]}
            variables = [c["code"] for c in raw["columns"] if c["type"] != "c"]
            cells = defaultdict(dict)
            for item in raw["data"]:
                condition, measure, age, sex, year = item["key"]
                raw_value = item["values"][0]
                if raw_value in ("..", ".", "", None):
                    continue  # unavailable, never interpreted as zero
                cells[(condition, age, sex, year)][measure] = float(raw_value)
            for (condition, age, sex, year), measures in cells.items():
                if "01" not in measures:
                    continue
                percent = measures["01"]
                if not 0 <= percent <= 100:
                    raise ValueError("Invalid survey percentage")
                label = labels[variables[0]][condition]
                if label not in HEALTH_TEXT:
                    raise ValueError(f"Unreviewed health wording: {label}")
                age_label = labels["Ålder"][age].replace(" år", "")
                self.health[(age_label, "2" if sex == "01" else "1")].append({
                    "source_id": source_id, "condition": label,
                    "dimensions": dict(zip(variables, [condition, "01", age, sex, year])),
                    "percent": percent, "confidence_interval_percent": [measures.get("02"), measures.get("03")],
                    "respondent_count": measures.get("04"),
                })

    def read(self, source_id):
        with (self.root / self.sources[source_id]["cache_path"]).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if source_id == "scb_given_names_2020":
            for row in rows:
                row["registered_sex"] = "1" if row["Tilltalsnamn"].endswith("M") else "2" if row["Tilltalsnamn"].endswith("K") else None
            rows = [r for r in rows if r["registered_sex"]]
        if source_id == "scb_given_names_birth_year":
            for row in rows:
                row["registered_sex"] = row["Tilltalsnamn"][0]
            rows = [r for r in rows if r["registered_sex"] in ("1", "2")]
        return rows

    def sample_one(self, seed, index, *, identity_sampler=None):
        # Per-person, per-module streams mean adding prose, names or observations
        # cannot change other people's demographics or existing assignments.
        def stream(module):
            return random.Random(f"grounded-population-v1:{seed}:{index}:{module}")

        assignments, facts = [], []
        used_sources = set()
        source_registry = dict(self.sources)
        if identity_sampler is not None:
            source_registry.update(identity_sampler.sources)

        def assign(attribute, value, source_ids, details, **extra):
            used_sources.update(source_ids)
            record = {"attribute": attribute, "value": value, "source_ids": source_ids, **details, **extra}
            assignments.append(record)
            return record

        def fact(text, fields, assignment):
            facts.append({"id": f"f{len(facts) + 1:03d}", "text": text, "fields": fields,
                          "source_ids": assignment["source_ids"], "provenance": assignment})

        cell, receipt = self.base.sample(stream("base"))
        county, sex, age_code = cell["county_code"], cell["sex_code"], cell["age"]
        age = 100 if age_code.startswith("100") else int(age_code)
        base = assign("demographic_joint", {"county_code": county, "age": age_code,
                      "registered_sex": sex, "marital_code": cell["marital_code"]}, ["scb_population_2025"], receipt)
        municipality, receipt = self.municipality[(county,)].sample(stream("municipality"))
        place = assign("municipality", municipality["municipality_code"], ["scb_municipalities_2025"], receipt,
                       conditional_on={"county_code": county}, approximation="Independent of age, registered sex and marital status within county")
        identity_receipt = None
        if identity_sampler is None:
            name_key = (sex, str(2025 - age))
            name_source = "scb_given_names_birth_year" if name_key in self.given_birth_year else "scb_given_names_2020"
            names = self.given_birth_year[name_key] if name_key in self.given_birth_year else self.given[(sex,)]
            given, receipt = names.sample(stream("given_name"))
            assign("fictional_given_name", given["Tilltalsnamn_text"].strip(), [name_source], receipt,
                   interpretation="Fictional identifier from a historical truncated name list; not a calibrated identity, heritage or pronoun assignment")
            surname, receipt = self.surnames.sample(stream("surname"))
            assign("fictional_surname", surname["Efternamn_text"].strip(), ["scb_surnames_2020"], receipt,
                   interpretation="Fictional identifier independent of birthplace and given name; no heritage inference")
            first, last = given["Tilltalsnamn_text"].strip(), surname["Efternamn_text"].strip()
        else:
            first, last, identity_receipt = identity_sampler.sample_identity(age, sex, county, seed, index)
            for attribute, value in (("fictional_given_name", first), ("fictional_surname", last)):
                assign(attribute, value, ["name_family_birthplaces_model"],
                       {"origin": "model_prior_assignment", "model_sha256": identity_receipt["model_sha256"]},
                       interpretation="Joint names-only draw before any birthplace assignment; original name marginals preserved")
        name = f"{first} {last}"
        genitive_name = name if name.lower().endswith(("s", "x", "z")) else name + "s"
        age_label = "100 år eller äldre" if age_code.startswith("100") else f"{age} år"
        fact(f"{name} är {age_label}.", ["persona"], base)
        fact(f"{name} bor i {municipality['municipality']} kommun.", ["persona"], place)
        # Marital status is a legal/register category; do not infer cohabitation,
        # current partner, bereavement timing, feelings or partner gender.
        civil_text = {"OG": "är ogift", "G": "är gift", "SK": "är skild", "ÄNKL": "har civilståndet änka eller änkling"}[cell["marital_code"]]
        if age >= 18 or cell["marital_code"] != "OG":
            fact(f"{name} {civil_text}.", ["persona"], base)
        row = {"uuid": hashlib.sha256(f"grounded-population-v1:{seed}:{index}".encode()).hexdigest()[:32],
               "name": name, "first_name": first, "last_name": last,
               "age": age, "age_is_lower_bound": age_code.startswith("100"),
               "sex": "Man" if sex == "1" else "Kvinna", "registered_sex_code": sex,
               "marital_status": MARITAL[cell["marital_code"]],
               "education_level": None, "occupation": None, "occupation_code": None,
               "industry": None, "employment_status": None, "country_of_birth": None,
               "background": None, "kommun": municipality["municipality"], "lan": cell["county"],
               "country": "Sverige", "kommun_code": municipality["municipality_code"], "county_code": county}
        if identity_receipt is not None:
            selected = identity_receipt["selected"]
            code = selected["background_code"]
            row["background"] = BACKGROUND[code]
            row["country_of_birth"] = selected["person"]["label"]
            row["country_of_birth_code"] = selected["person"]["code"]
            row["parent_birth_countries"] = {role: dict(selected[role]) for role in ("mother", "father")}
            row["family_birthplace_receipt"] = identity_receipt
            assignment = assign("background", code,
                ["scb_background_2025", "scb_parent_origin_2025", "name_family_birthplaces_model"],
                {"origin": "model_prior_assignment", "joint_family_countries": selected,
                 "probability": identity_receipt["selected_probability"], "draw": identity_receipt["draw"],
                 "model_sha256": identity_receipt["model_sha256"]},
                conditional_on={"county": county, "age": age_code, "registered_sex": sex, "name": name})
            country = selected["person"]
            if country["status"] == "synthetic_model_assignment":
                fact(f"{name} är född i {country['label']}.", ["cultural_background"], assignment)
            for role, term in (("mother", "mor"), ("father", "far")):
                country = selected[role]
                if country["status"] == "synthetic_model_assignment":
                    fact(f"{genitive_name} {term} är född i {country['label']}.", ["cultural_background"], assignment)
        else:
            bg_distribution = self.background.get((county, age_code, sex))
            if bg_distribution:
                bg, receipt = bg_distribution.sample(stream("background"))
                assignment = assign("background", bg["UtlBakgrund"], ["scb_background_2025"], receipt,
                                    conditional_on={"county": county, "age": age_code, "registered_sex": sex})
                row["background"] = BACKGROUND[bg["UtlBakgrund"]]
                if bg["UtlBakgrund"] != "08":
                    row["country_of_birth"] = "Sverige"
                text = {"08": "är född utanför Sverige", "4": "är född i Sverige och har två utrikes födda föräldrar",
                        "5": "är född i Sverige och har en förälder född i Sverige och en förälder född utomlands",
                        "6": "är född i Sverige och har två föräldrar som är födda i Sverige"}[bg["UtlBakgrund"]]
                fact(f"{name} {text}.", ["cultural_background"], assignment)
        education_code = None
        if age >= 16:
            edu_key = (county, "95+" if age >= 95 else str(age), sex)
            if edu_key in self.education:
                education, receipt = self.education[edu_key].sample(stream("education"))
                education_code = education["UtbildningsNiva"]
                assignment = assign("education", education_code, ["scb_education_2025"], receipt,
                                    conditional_on={"county": county, "age": edu_key[1], "registered_sex": sex})
                if education_code != "US":
                    row["education_level"] = education["UtbildningsNiva_text"]
                    fact(f"{genitive_name} högsta avslutade utbildningsnivå är {education['UtbildningsNiva_text']}.",
                         ["professional_persona"], assignment)
        key = (work_band(age), sex, education_code)
        if key in self.occupation:
            occupied = self.occupation[key]
            denominator = self.employee_denominators[key]
            probability = occupied.total / denominator
            draw = stream("employee").random()
            employee = draw < probability
            assignment = assign("employee_register_member", employee,
                                ["scb_occupation_2024", "scb_education_denominator_2024"],
                                {"conditional_on": {"age_band": key[0], "registered_sex": sex, "education": education_code},
                                 "numerator": occupied.total, "denominator": denominator,
                                 "denominator_cells": self.employee_denominator_cells[key],
                                 "probability": probability, "uniform_draw": draw},
                                interpretation="2024 employee-register inclusion transported to 2025; false does not establish unemployment, retirement, study or non-employment")
            if employee:
                row["employment_status"] = "anställd"
                occupation, receipt = occupied.sample(stream("occupation"))
                assignment = assign("occupation", occupation["Yrke2012"], ["scb_occupation_2024"], receipt,
                                    conditional_on={"age_band": key[0], "registered_sex": sex, "education": education_code, "employee": True})
                if occupation["Yrke2012"] == "0002":
                    fact(f"{name} är anställd. Yrkesuppgift saknas.", ["persona", "professional_persona"], assignment)
                else:
                    row["occupation_code"], row["occupation"] = occupation["Yrke2012"], occupation["Yrke2012_text"].strip()
                    fact(f"{name} är anställd inom yrkesgruppen {row['occupation'].rstrip('.')}.", ["persona", "professional_persona"], assignment)
                    industry_key = (row["occupation_code"], key[0], sex)
                    if industry_key in self.industry:
                        industry, receipt = self.industry[industry_key].sample(stream("industry"))
                        assignment = assign("industry", industry["SNI2007"], ["scb_industry_2024"], receipt,
                                            conditional_on={"occupation": row["occupation_code"], "age_band": key[0], "registered_sex": sex})
                        if industry["SNI2007"] != "00":
                            row["industry"] = industry["SNI2007_text"].strip()
                            fact(f"{genitive_name} arbetsplats tillhör näringsgrenen {row['industry']}.", ["professional_persona"], assignment)
        available = self.health.get((health_band(age), sex), [])
        if available:
            selected = stream("health_indicator").choice(available)
            draw = stream("health_outcome").random()
            positive = draw < selected["percent"] / 100
            assignment = assign("health_self_report", positive, [selected["source_id"]],
                                {"cell": selected["dimensions"], "indicator": selected["condition"],
                                 "probability": selected["percent"] / 100, "percent": selected["percent"],
                                 "confidence_interval_percent": selected["confidence_interval_percent"],
                                 "respondent_count": selected["respondent_count"], "uniform_draw": draw,
                                 "observation_selection_probability": 1 / len(available)},
                                interpretation="One observed self-report indicator; unobserved conditions unknown; no inferred diagnosis severity, treatment, disability or general health")
            if positive:
                fact(f"{name} {HEALTH_TEXT[selected['condition']]}.", ["healthcare_persona"], assignment)
        states = {field: "known" if any(field in f["fields"] for f in facts) else "undisclosed" for field in FIELDS}
        row["grounded_dossier"] = {
            "schema_version": "1.0", "identity": {"name": name, "age": age, "age_label": age_label,
            "age_is_lower_bound": row["age_is_lower_bound"], "kommun": row["kommun"], "pronouns": None},
            "facts": facts, "field_states": states, "assignments": assignments,
            "sources": {source_id: source_registry[source_id] for source_id in sorted(used_sources)},
            "limitations": list(LIMITATIONS), "population_reference_year": 2025,
            "narrative_allocation_policy": NARRATIVE_ALLOCATION_POLICY,
            "sampling": {"algorithm": "grounded-population-v1", "seed": seed, "index": index,
                         "code_sha256": self.code_sha256, "source_manifest_sha256": self.manifest_sha256},
        }
        if identity_receipt is not None:
            row["grounded_dossier"]["limitations"] += identity_sampler.metadata()["assumptions"]
            row["grounded_dossier"]["sampling"]["identity_model_sha256"] = identity_sampler.model_sha256
        return row

    def sample(self, size, seed):
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("size must be a non-negative integer")
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("seed must be an integer")
        return [self.sample_one(seed, index) for index in range(size)]


def sample_population(size, seed):
    return PopulationSampler().sample(size, seed)


def audit_population(rows, sampler=None):
    """Observed vs expected employee/health selections, not release approval.

    Expected counts sum the actual applicable per-person Bernoulli rates, so
    the check does not compare a mixed-age cohort with a crude national rate.
    Small cells remain descriptive; six-standard-deviation gates are regression
    smoke tests, not demographic calibration or source validation certificates.
    """
    groups = defaultdict(lambda: {"n": 0, "observed": 0, "expected": 0.0, "variance": 0.0})
    for row in rows:
        for assignment in row["grounded_dossier"]["assignments"]:
            if assignment["attribute"] not in ("employee_register_member", "health_self_report"):
                continue
            key = assignment["attribute"]
            if key == "health_self_report":
                key += ":" + assignment["indicator"]
            group = groups[key]
            p = assignment["probability"]
            group["n"] += 1
            group["observed"] += int(assignment["value"])
            group["expected"] += p
            group["variance"] += p * (1 - p)
    for group in groups.values():
        group["standardized_deviation"] = (group["observed"] - group["expected"]) / math.sqrt(group["variance"]) if group["variance"] else None
        group["large_sample_smoke_pass"] = abs(group["standardized_deviation"]) <= 6 if group["n"] >= 100 and group["variance"] >= 5 else None
    sampler = sampler or PopulationSampler()
    definitions = {
        "county": lambda cell: cell["county_code"],
        "registered_sex": lambda cell: cell["sex_code"],
        "marital_status": lambda cell: cell["marital_code"],
        "age_decade": lambda cell: str((100 if cell["age"].startswith("100") else int(cell["age"])) // 10 * 10),
    }
    marginals = {}
    for dimension, get_value in definitions.items():
        target, observed = Counter(), Counter()
        for cell in sampler.base.rows:
            target[get_value(cell)] += float(cell["population"])
        for row in rows:
            cell = next(a["cell"] for a in row["grounded_dossier"]["assignments"] if a["attribute"] == "demographic_joint")
            observed[get_value(cell)] += 1
        marginals[dimension] = {}
        for value, count in sorted(target.items()):
            probability = count / sampler.base.total
            expected = len(rows) * probability
            variance = expected * (1 - probability)
            z = (observed[value] - expected) / math.sqrt(variance) if variance else None
            marginals[dimension][value] = {"source_count": count, "source_denominator": sampler.base.total,
                "target_probability": probability, "expected": expected, "observed": observed[value],
                "standardized_deviation": z, "large_sample_smoke_pass": abs(z) <= 6 if variance >= 5 else None}
    conditionals = defaultdict(lambda: defaultdict(lambda: {"expected": 0.0, "observed": 0, "variance": 0.0}))
    for row in rows:
        for a in row["grounded_dossier"]["assignments"]:
            attribute = a["attribute"]
            cell = a.get("cell", {})
            if attribute == "municipality":
                distribution, column = sampler.municipality[(cell["county_code"],)], "municipality_code"
            elif attribute == "education":
                distribution, column = sampler.education[(cell["Region"], cell["Alder"], cell["Kon"])], "UtbildningsNiva"
            elif attribute == "background":
                distribution, column = sampler.background[(cell["Region"], cell["Alder"], cell["Kon"])], "UtlBakgrund"
            elif attribute == "occupation":
                distribution, column = sampler.occupation[(cell["Alder"], cell["Kon"], cell["UtbNivaSun2020"])], "Yrke2012"
            elif attribute == "industry":
                distribution, column = sampler.industry[(cell["Yrke2012"], cell["Alder"], cell["Kon"])], "SNI2007"
            else:
                continue
            conditionals[attribute][a["value"]]["observed"] += 1
            # The source cells within these conditional tables have distinct
            # categories. This computes expected counts for the sampled strata,
            # rather than comparing with an inapplicable crude national rate.
            for candidate in distribution.rows:
                p = float(candidate[distribution.weight]) / distribution.total
                result = conditionals[attribute][candidate[column]]
                result["expected"] += p
                result["variance"] += p * (1 - p)
    for categories in conditionals.values():
        for result in categories.values():
            variance = result["variance"]
            z = (result["observed"] - result["expected"]) / math.sqrt(variance) if variance else None
            result["standardized_deviation"] = z
            result["large_sample_smoke_pass"] = abs(z) <= 6 if variance >= 5 else None
    return {"size": len(rows), "reference_year": 2025,
            "sampling_seeds": sorted({r["grounded_dossier"]["sampling"]["seed"] for r in rows}),
            "sampling_code_sha256": sampler.code_sha256, "source_manifest_sha256": sampler.manifest_sha256,
            "cohort_assignments_sha256": hashlib.sha256(json.dumps(
                [{"uuid": r["uuid"], "assignments": r["grounded_dossier"]["assignments"]} for r in rows],
                ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
            "groups": dict(groups), "base_marginals": marginals,
            "conditional_marginals": {k: dict(v) for k, v in conditionals.items()},
            "known_field_counts": dict(Counter(field for r in rows for field, state in r["grounded_dossier"]["field_states"].items() if state == "known")),
            "limitations": list(LIMITATIONS), "release_approved": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=12)
    parser.add_argument("--seed", type=int, default=20261128)
    parser.add_argument("--out", type=Path, default=ROOT / "data/grounded/seeds.jsonl")
    args = parser.parse_args()
    rows = sample_population(args.n, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    audit_path = args.out.with_suffix(".audit.json")
    audit_path.write_text(json.dumps(audit_population(rows), ensure_ascii=False, indent=2) + "\n")
    print(f"{len(rows)} sourced seeds -> {args.out}; audit -> {audit_path}")


if __name__ == "__main__":
    main()
