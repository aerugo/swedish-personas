"""Swedish person-level household and migration observations for rich lives.

These are person records, not households sampled as though each contained one
person. Joining separately published tables leaves declared conditional-independence
assumptions. Cell perturbation is retained; aggregate totals may not sum exactly.
"""
import hashlib
import csv
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = "research/rich_personas/identity/raw"
SPECS = {
    "scb_household_position": ("HushallT07CKM", "START__BE__BE0101__BE0101S",
                                "Personer efter hushållstyp, hushållsställning, kön och ålder"),
    "scb_household_children": ("HushallT04konCKM", "START__BE__BE0101__BE0101S",
                                "Personer efter hushållstyp, antal barn, kön och ålder"),
    "scb_integration": ("LE0105Demogr05", "START__LE__LE0105__LE0105C",
                         "Befolkning efter kön, ålder, tid i Sverige och grund för bosättning"),
}


class JsonStatTable:
    def __init__(self, data):
        self.data = data
        self.ids = data["id"]
        self.sizes = data["size"]
        self.indices = {}
        self.labels = {}
        for key in self.ids:
            category = data["dimension"][key]["category"]
            index = category["index"]
            self.indices[key] = index if isinstance(index, dict) else {v: i for i, v in enumerate(index)}
            self.labels[key] = category.get("label", {})

    def get(self, **coordinates):
        if set(coordinates) != set(self.ids):
            raise ValueError("Every JSON-stat coordinate must be explicit")
        offset = 0
        for key, size in zip(self.ids, self.sizes):
            offset = offset * size + self.indices[key][coordinates[key]]
        values = self.data["value"]
        value = values.get(str(offset)) if isinstance(values, dict) else values[offset]
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                  or not math.isfinite(value) or value < 0):
            raise ValueError("Invalid published population count")
        return value


def draw_counts(cells, rng):
    eligible = [(value, count) for value, count in cells if count is not None and count > 0]
    total = sum(count for _, count in eligible)
    if not total:
        return None
    uniform = rng.random()
    cumulative = 0.0
    for value, count in eligible:
        cumulative += count / total
        if uniform < cumulative:
            return value, {"states": [v for v, _ in eligible],
                           "state_counts": [{"value": v, "count": n} for v, n in eligible],
                           "denominator": total, "selected_count": count,
                           "selected_probability": count / total}, uniform
    raise ValueError("Population draw failed")


class HouseholdSampler:
    def __init__(self, root=ROOT, *, migration_scenario=None):
        self.root = Path(root)
        self.tables, self.sources, self.input_hashes = {}, {}, {}
        for name, (table_id, branch, title) in SPECS.items():
            for suffix in ("data", "metadata", "query"):
                relative = f"{RAW}/{name}_{suffix}.json"
                raw = (self.root / relative).read_bytes()
                self.input_hashes[relative] = hashlib.sha256(raw).hexdigest()
                if suffix == "data":
                    self.tables[name] = JsonStatTable(json.loads(raw))
            self.sources[name] = {"id": name, "title": title, "publisher": "SCB",
                                  "reference_year": 2025, "unit": "person",
                                  "url": f"https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/{branch}/{table_id}/",
                                  "cache": f"{RAW}/{name}_data.json",
                                  "sha256": self.input_hashes[f"{RAW}/{name}_data.json"],
                                  "note": self.tables[name].data.get("note", [])}
        self.birthplaces, self.birthplace_labels = {}, {}
        relative = "data/scb/birth_country_by_age_2025.csv"
        raw = (self.root / relative).read_bytes()
        self.input_hashes[relative] = hashlib.sha256(raw).hexdigest()
        meta_relative = "data/scb/source.json"
        metadata_raw = (self.root / meta_relative).read_bytes()
        self.input_hashes[meta_relative] = hashlib.sha256(metadata_raw).hexdigest()
        metadata = json.loads(metadata_raw)
        source = metadata["tables"]["birth_country_by_age_2025"]
        self.sources["scb_birth_country_age_2025"] = {
            "id": "scb_birth_country_age_2025", "title": source["title"], "publisher": "SCB",
            "reference_year": 2025, "url": metadata["api"] + source["path"],
            "cache": relative, "sha256": self.input_hashes[relative], "accessed": metadata["accessed"]}
        for row in csv.DictReader(raw.decode("utf-8").splitlines()):
            code = row["Fodelseland"]
            # Both geography aggregates and individual countries are present;
            # using all rows would double-count people several times.
            if (len(code) != 2 and code != "ÖOF") or code == "SE":
                continue
            key = (row["Alder"], row["Kon"])
            self.birthplaces.setdefault(key, []).append((code, float(row["count"])))
            self.birthplace_labels[code] = row["Fodelseland_text"].strip()
        self.migration_joint = None
        if migration_scenario is not None:
            from rich_migration_joint import RegionalMigrationSampler
            self.migration_joint = RegionalMigrationSampler(self, migration_scenario)
            self.input_hashes.update(self.migration_joint.input_hashes)
            self.sources.update(self.migration_joint.sources)

    def sample(self, base, rng):
        age, sex = base["age"], base["registered_sex_code"]
        pos_table = self.tables["scb_household_position"]
        age_code = str(age) if age < 100 else "100+1"
        assumptions = [
            "National household person rates conditional on age/registered sex; municipality dependence is unmeasured.",
            "Registered-married-partner position excluded for nonmarried legal status; other household-position weights renormalized. This is a consistency assumption, not an observed civil-status conditional.",
            "Child-count category joined conditional on age, registered sex and household type; remaining relation with household position is unobserved.",
            "SCB household-child definition includes adult children living with a parent and no partner/child of their own in that household.",
            "Register cohabitation inference may omit same-sex unmarried couples without shared children. Other household does not imply unrelated roommates.",
            "Published cells are disclosure-controlled; sums of cells and published totals can differ.",
        ]
        cells = []
        for kind, position in itertools.product(pos_table.indices["Hushallstyp"], pos_table.indices["Hushallsstallning"]):
            if kind == "E90" or position == "SAMTLH":
                continue
            if position == "Bgift" and base["marital_status"] != "gift":
                continue
            value = {"household_type": kind, "position": position}
            count = pos_table.get(Hushallstyp=kind, Hushallsstallning=position, Kon=sex,
                                  Alder=age_code, ContentsCode="000008AQ", Tid="2025")
            cells.append((value, count))
        drawn = draw_counts(cells, rng)
        if drawn is None:
            return {"assignments": [], "unavailable": ["No eligible household cells"], "assumptions": assumptions}
        value, distribution, uniform = drawn
        kind = value["household_type"]
        position = value["position"]
        human = {"household_type": pos_table.labels["Hushallstyp"][kind],
                 "position": pos_table.labels["Hushallsstallning"][position]}
        assignments = [{"id": "household_person_position", "label_sv": "Registrerat hushåll och personens ställning i det",
                        "value": value, "value_sv": human,
                        "value_labels": {"household_type": pos_table.labels["Hushallstyp"], "position": pos_table.labels["Hushallsstallning"]},
                        "origin": "empirical_assignment",
                        "source_ids": ["scb_household_position"], "unit": "person",
                        "reference_period": "31 December 2025", "distribution": distribution,
                        "draw": uniform, "notes": assumptions,
                        "conditioning": {"age": age_code, "registered_sex": sex, "legal_civil_status_restriction": base["marital_status"]}}]
        table = self.tables["scb_household_children"]
        child_cells = []
        for number in table.indices["Barn"]:
            if number == "E90":
                continue
            count = table.get(Region="00", Hushallstyp=kind, Alder=str(age) if age < 100 else "100+",
                              Barn=number, Kon=sex, ContentsCode="0000087Y", Tid="2025")
            child_cells.append((number, count))
        drawn_children = draw_counts(child_cells, rng)
        if drawn_children:
            value, distribution, uniform = drawn_children
            assignments.append({"id": "household_resident_child_count_group", "label_sv": "Antal personer i barnställning i hushållet",
                                "value": value, "value_sv": table.labels["Barn"][value], "value_labels": table.labels["Barn"], "origin": "empirical_assignment",
                                "source_ids": ["scb_household_children"], "unit": "person_in_household",
                                "reference_period": "31 December 2025", "distribution": distribution, "draw": uniform,
                                "notes": ["Not own lifetime children. A focal child is included in the count. 3+ remains a group until an explicit fictional/model-prior count is chosen.", assumptions[2]],
                                "conditioning": {"household_type": kind, "age": age, "registered_sex": sex}})
        if base.get("background") == "utrikes född":
            table = self.tables["scb_integration"]
            band = "-4" if age < 5 else "100+5" if age >= 100 else f"{age // 5 * 5}-{age // 5 * 5 + 4}"
            family_receipt = base.get("family_birthplace_receipt")
            if family_receipt is not None:
                selected = family_receipt["selected"]
                value = selected["person"]["code"]
                if (selected["background_code"] != "08" or value != base.get("country_of_birth_code") or
                        selected["person"]["label"] != base.get("country_of_birth")):
                    raise ValueError("Inconsistent early family birthplace assignment")
                probabilities = family_receipt["country_probabilities"]["person"]
                total = sum(p for c,p in probabilities.items() if c != "SE")
                distribution = {"states": [c for c,p in probabilities.items() if c != "SE" and p > 0],
                    "probabilities": {c: p/total for c,p in probabilities.items() if c != "SE" and p > 0},
                    "selected_probability": probabilities[value]/total,
                    "model_sha256": family_receipt["model_sha256"],
                    "sampling": "reused_early_joint_draw_no_new_random_number"}
                birthplace = value, distribution, family_receipt["draw"]
            else:
                birthplace = draw_counts(self.birthplaces.get((band, sex), []), rng)
            if birthplace:
                value, distribution, uniform = birthplace
                assignments.append({"id": "foreign_birth_country", "label_sv": "Födelseland",
                                    "value": value, "value_sv": self.birthplace_labels[value],
                                    "value_labels": self.birthplace_labels, "origin": "empirical_assignment",
                                    "source_ids": ["scb_birth_country_age_2025"], "unit": "foreign_born_person",
                                    "reference_period": "31 December 2025", "distribution": distribution, "draw": uniform,
                                    "notes": ["Birthplace is not citizenship, ethnicity, religion or a complete account of upbringing.",
                                              "Country conditional on age band/registered sex. Remaining relation to residence ground, duration, county and education is unmodeled."],
                                    "conditioning": {"age_band": band, "registered_sex": sex, "foreign_born": True}})
                if family_receipt is not None:
                    assignments[-1].update(origin="model_prior_assignment", editable=False,
                        source_ids=["scb_birth_country_age_2025", "name_family_birthplaces_model"],
                        notes=["Reused from the early joint name/family-birthplace draw; no duplicate country draw.",
                               "Experimental name associations; individual birthplace probabilities are not calibrated."],
                        draw_type="upstream_joint_family_state_uniform")
            migration_cells = []
            for duration, ground in itertools.product(("630", "640", "650", "660"), ("130", "140", "150", "160", "170", "180", "190")):
                n = table.get(Kon="720" if sex == "1" else "710", Alder=band, VistelseSverige2=duration,
                              BakgrVar=ground, ContentsCode="000007TA", Tid="2025")
                migration_cells.append(({"years_in_sweden": duration, "latest_residence_ground": ground}, n))
            if self.migration_joint is not None:
                if birthplace is None:
                    raise ValueError("Regional migration sampling requires an established birthplace")
                drawn_migration = self.migration_joint.draw(band, sex, birthplace[0], rng)
            else:
                drawn_migration = draw_counts(migration_cells, rng)
            if drawn_migration:
                value, distribution, uniform = drawn_migration
                assignments.append({"id": "migration_residence_history", "label_sv": "Sammanlagd folkbokförd tid i Sverige och senaste grund för bosättning",
                                    "value": value, "value_sv": {"years_in_sweden": table.labels["VistelseSverige2"][value["years_in_sweden"]],
                                                                  "latest_residence_ground": table.labels["BakgrVar"][value["latest_residence_ground"]]},
                                    "value_labels": {"years_in_sweden": table.labels["VistelseSverige2"], "latest_residence_ground": table.labels["BakgrVar"]},
                                    "origin": "empirical_assignment", "source_ids": ["scb_integration"], "unit": "foreign_born_person",
                                    "reference_period": "2025", "distribution": distribution, "draw": uniform,
                                    "notes": ["Latest recorded residence ground, not complete migration history. Missing/not applicable is not absence of refugee experience.",
                                              "Years in Sweden is cumulative registered time across all stays, not necessarily age minus age at first arrival. A first-arrival date cannot be derived from this category alone.",
                                              "Conditional on five-year age band and registered sex; relation to birth country/geography remains unmodeled."],
                                    "conditioning": {"age_band": band, "registered_sex": sex, "foreign_born": True}})
                if self.migration_joint is not None:
                    from rich_migration_joint import ASSUMPTIONS
                    assignment = assignments[-1]
                    assignment["origin"] = "model_prior_assignment"
                    assignment["source_ids"] += ["scb_regional_migration_2024", "scb_birth_country_age_2025"]
                    assignment["source_reference_periods"] = {"scb_integration": 2025,
                        "scb_regional_migration_2024": 2024, "scb_birth_country_age_2025": 2025}
                    assignment["conditioning"].update(country=birthplace[0],
                        birth_region=distribution["model"]["region"])
                    assignment["notes"] = assignment["notes"][:2] + ASSUMPTIONS
                    # Country probabilities are unchanged; describe the added link accurately.
                    for a in assignments:
                        if a["id"] == "foreign_birth_country":
                            a["notes"][1] = "Country conditional on age/registered sex. Residence history now uses a calibrated regional association; within-region country differences and geography/education links remain unmodeled."
        return {"assignments": assignments, "unavailable": [], "assumptions": assumptions}
