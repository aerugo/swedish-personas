"""Auditable dependent fictional names; no inference of a person's ethnicity.

Fit a positive naming-family coupling to two explicit contextual marginals.
IPF changes their association, never either marginal. Unknown/shared names keep
their support. Country and association weights are declared model assumptions.
"""
import copy
import csv
import hashlib
import json
import math
import random
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from rich_names import _NameTable, apply_name

ROOT = Path(__file__).resolve().parents[1]
VERSION = "dependent-names-1.0"
MODEL_PATH = "research/rich_personas/naming/model.json"
INPUTS = (MODEL_PATH, "data/heritage/name_heritage.csv", "data/scb/given_names_2020.csv",
          "data/scb/surnames_2020.csv", "data/scb/given_names_mean_age_2020.csv",
          "data/scb/given_names_top100_by_birth_year.csv")
KEY = "dependent_names"


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def normalized_name(value):
    """NFC/case only: do not erase meaningful spelling or diacritics."""
    return unicodedata.normalize("NFC", value).casefold().strip()


def rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def couple(row_mass, column_mass, affinity, tolerance=1e-11, max_iterations=2000):
    """Positive IPF, with an explicit failure instead of an unfitted fallback."""
    r, c = list(row_mass), list(column_mass)
    kernel = [list(row) for row in affinity]
    if (not r or not c or len(kernel) != len(r) or any(len(row) != len(c) for row in kernel) or
            any(not math.isfinite(x) or x <= 0 for x in r + c + [v for row in kernel for v in row])):
        raise ValueError("Name coupling requires finite positive marginals and affinities")
    r, c = [v / sum(r) for v in r], [v / sum(c) for v in c]
    joint = [[v * r[i] * c[j] for j, v in enumerate(row)] for i, row in enumerate(kernel)]
    for iteration in range(1, max_iterations + 1):
        joint = [[v * r[i] / sum(row) for v in row] for i, row in enumerate(joint)]
        factors = [c[j] / sum(row[j] for row in joint) for j in range(len(c))]
        joint = [[v * factors[j] for j, v in enumerate(row)] for row in joint]
        error = max([abs(sum(row) - r[i]) for i, row in enumerate(joint)] +
                    [abs(sum(row[j] for row in joint) - c[j]) for j in range(len(c))])
        if error <= tolerance:
            return joint, {"iterations": iteration, "maximum_marginal_error": error}
    raise ValueError("Naming-family coupling did not converge")


class DependentNameSampler:
    def __init__(self, root=ROOT, association_scale=1.0, country_scale=1.0):
        self.root = Path(root)
        if any(not math.isfinite(x) or x < 0 for x in (association_scale, country_scale)):
            raise ValueError("Naming sensitivity scales must be finite and nonnegative")
        self.association_scale, self.country_scale = association_scale, country_scale
        self.config = json.loads((self.root / MODEL_PATH).read_text())
        if self.config["version"] != VERSION:
            raise ValueError("Unsupported dependent name model")
        for key in ("same_family_weight", "related_family_weight", "other_family_weight",
                    "unclassified_weight", "host_family_bridge_weight", "fit_tolerance"):
            if not math.isfinite(self.config[key]) or self.config[key] <= 0:
                raise ValueError("Invalid positive naming parameter: " + key)
        if not 0 <= self.config["birth_country_target_mass"] < 1:
            raise ValueError("Country naming prior must retain nonzero baseline support")
        if self.config.get("pair_counts") or self.config.get("pair_source"):
            raise ValueError("Pair-count data requires a separately validated empirical adapter")
        self.input_hashes = {p: hashlib.sha256((self.root / p).read_bytes()).hexdigest() for p in INPUTS}
        self.model_sha256 = digest(self.input_hashes)
        self.labels = {}
        for row in rows(self.root / INPUTS[1]):
            key = row["kind"], normalized_name(row["name"])
            if key in self.labels and self.labels[key] != row["heritage"]:
                raise ValueError("Conflicting name-family labels: " + repr(key))
            self.labels[key] = row["heritage"]
        self.stock, self.mean, self.cohort = defaultdict(dict), {}, defaultdict(dict)
        for row in rows(self.root / INPUTS[2]):
            code = row["Tilltalsnamn"]
            if code[-1:] in ("M", "K"):
                self.stock["1" if code[-1] == "M" else "2"][row["Tilltalsnamn_text"].strip()] = float(row["count"])
        for row in rows(self.root / INPUTS[4]):
            code = row["Tilltalsnamn"]
            if code[-1:] in ("M", "K"):
                self.mean[("1" if code[-1] == "M" else "2", row["Tilltalsnamn_text"].strip())] = float(row["count"])
        for row in rows(self.root / INPUTS[5]):
            self.cohort[(row["Tilltalsnamn"][0], int(row["Tid"]))][row["Tilltalsnamn_text"].strip()] = float(row["count"])
        self.common = {s: {n for (sex, _), names in self.cohort.items() if sex == s for n in names} for s in self.stock}
        self.surnames = {r["Efternamn_text"].strip(): float(r["count"]) for r in rows(self.root / INPUTS[3])}
        self.surname_tables = self._group_tables("S", self.surnames)
        self.groups = sorted(set(self.surname_tables) | {self.family("G", n) for names in self.stock.values() for n in names})
        self.sources = {
            "dependent_name_model": {"title": "Explicit naming-family dependency assumptions",
                "cache_path": MODEL_PATH, "cache_sha256": self.input_hashes[MODEL_PATH],
                "evidence_status": self.config["evidence_status"],
                "method_references": ["https://huggingface.co/datasets/nvidia/Nemotron-Personas-Belgium",
                                      "https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK#names"]},
            "legacy_name_family_labels": {"title": "Inherited v3 name-family modeling labels",
                "cache_path": INPUTS[1], "cache_sha256": self.input_hashes[INPUTS[1]],
                "evidence_status": "model_classification_not_measured_identity"},
        }
        for path in INPUTS[2:]:
            self.sources[Path(path).stem] = {"publisher": "Statistics Sweden",
                "url": "https://www.scb.se/BE0001", "cache_path": path,
                "cache_sha256": self.input_hashes[path], "reference_period": "2020–2021",
                "interpretation": "Historical truncated name marginals; no observed joint names or heritage"}

    def label(self, kind, name):
        name_key = normalized_name(name)
        overrides = {normalized_name(n): g for n, g in self.config["label_overrides"].get(kind, {}).items()}
        if name_key in overrides:
            return overrides[name_key], "declared_override"
        if (kind, name_key) in self.labels:
            return self.labels[kind, name_key], "legacy_model_label"
        if kind == "S" and " " not in name_key and name_key.endswith(tuple(self.config["conservative_swedish_suffixes"])):
            return "SV", "declared_suffix_heuristic"
        return "UNKNOWN", "unclassified_no_identity_inference"

    def family(self, kind, name):
        return self.label(kind, name)[0]

    def _group_tables(self, kind, weights):
        groups = defaultdict(dict)
        for name, weight in weights.items():
            groups[self.family(kind, name)][name] = weight
        return {g: _NameTable(w) for g, w in sorted(groups.items())}

    @lru_cache(maxsize=256)
    def given_tables(self, sex, year):
        exact = self.cohort.get((sex, max(1922, min(year, 2021))), {})
        weights = {}
        for name, stock in self.stock[sex].items():
            z = (2020 - year - self.mean.get((sex, name), 40.0)) / 13.0
            age_weight = stock * math.exp(-.5 * z * z) / (13 * math.sqrt(2 * math.pi))
            weight = exact.get(name, 0) if exact and name in self.common[sex] else age_weight
            # Numerical support floor, not a population rate or invented observation.
            weights[name] = max(weight, stock * 1e-12)
        return self._group_tables("G", weights)

    @staticmethod
    def context(base, assignments=()):
        sex = str(base.get("registered_sex_code", ""))
        if sex not in ("1", "2"):
            raise ValueError("Names require the supplied registered-sex code; never infer identity")
        year = base.get("birth_year")
        if type(year) is not int:
            ref = base.get("grounded_dossier", {}).get("population_reference_year")
            if type(ref) is not int or type(base.get("age")) is not int:
                raise ValueError("Names require a birth year or explicit reference year and age")
            year = ref - base["age"]
        country = base.get("country_of_birth")
        country_items = [a for a in assignments if a["id"] == "foreign_birth_country"]
        if len(country_items) > 1:
            raise ValueError("Duplicate birth-country conditioning")
        if country_items:
            country = country_items[0]["value_sv"]
        # Domestic birth says nothing about parental naming heritage.
        if base.get("background") != "utrikes född":
            country = None
        return sex, year, country

    def affinity(self, first_group, last_group):
        c = self.config
        if first_group in {"INT", "UNKNOWN"} or last_group in {"INT", "UNKNOWN"}:
            weight = c["unclassified_weight"]
        elif first_group == last_group:
            weight = c["same_family_weight"]
        elif any(first_group in pair and last_group in pair for pair in c["related_families"]):
            weight = c["related_family_weight"]
        elif "SV" in (first_group, last_group):
            weight = c["host_family_bridge_weight"]
        else:
            weight = c["other_family_weight"]
        return weight ** self.association_scale

    @lru_cache(maxsize=512)
    def fitted(self, sex, year, country):
        given = self.given_tables(sex, year)
        g, s = list(given), list(self.surname_tables)
        targets = self.config["country_families"].get(country, [])
        strength = 1 - (1 - self.config["birth_country_target_mass"]) ** self.country_scale
        def mass(tables, groups):
            values = [tables[k].total for k in groups]
            baseline = [v / sum(values) for v in values]
            target_total = sum(v for k, v in zip(groups, values) if k in targets)
            if not target_total:
                return baseline
            return [(1-strength)*p + (strength*v/target_total if k in targets else 0)
                    for k, v, p in zip(groups, values, baseline)]
        gm, sm = mass(given, g), mass(self.surname_tables, s)
        joint, receipt = couple(gm, sm, [[self.affinity(a, b) for b in s] for a in g],
                                self.config["fit_tolerance"], self.config["fit_max_iterations"])
        return {"given_groups": g, "surname_groups": s, "given_marginal": gm,
                "surname_marginal": sm, "joint": joint,
                "country_targets": targets, "country_target_mass": strength if targets else 0.0,
                "country_status": "declared_soft_country_prior" if targets else "no_country_prior_available",
                "fit": receipt}

    def probability(self, first, last, base, assignments=(), independent=False):
        sex, year, country = self.context(base, assignments)
        fit = self.fitted(sex, year, country)
        gt, st = self.given_tables(sex, year), self.surname_tables
        g, s = self.family("G", first), self.family("S", last)
        if g not in gt or s not in st or first not in gt[g].weights or last not in st[s].weights:
            return 0.0
        i, j = fit["given_groups"].index(g), fit["surname_groups"].index(s)
        mass = fit["given_marginal"][i] * fit["surname_marginal"][j] if independent else fit["joint"][i][j]
        return mass * gt[g].weights[first] / gt[g].total * st[s].weights[last] / st[s].total

    def sample(self, base, seed, assignments=()):
        sex, year, country = self.context(base, assignments)
        fit = self.fitted(sex, year, country)
        scope = f"{VERSION}:{seed}:{base['uuid']}"
        rng = random.Random(scope)
        g, group_draw = _NameTable(dict(zip(fit["given_groups"], fit["given_marginal"]))).sample(rng)
        first, first_draw = self.given_tables(sex, year)[g].sample(rng)
        i = fit["given_groups"].index(g)
        conditional = [v / fit["given_marginal"][i] for v in fit["joint"][i]]
        s, surname_group_draw = _NameTable(dict(zip(fit["surname_groups"], conditional))).sample(rng)
        last, last_draw = self.surname_tables[s].sample(rng)
        receipt = {"version": VERSION, "model_sha256": self.model_sha256, "rng_scope": scope,
            "origin": "model_prior_assignment", "registered_sex": sex, "birth_year": year,
            "birth_country_context": country, "country_status": fit["country_status"],
            "country_targets": fit["country_targets"], "country_target_mass": fit["country_target_mass"],
            "family_naming_background": {"given_name_family": g, "surname_family": s,
                "meaning": "latent naming categories; not a person's ethnic identity or established family history",
                "cross_family": g != s, "specific_history": "unestablished"},
            "labels": {"given": self.label("G", first)[1], "surname": self.label("S", last)[1]},
            "draws": {"given_family": group_draw, "given_name": first_draw,
                      "surname_family": surname_group_draw, "surname": last_draw},
            "surname_family_probabilities": dict(zip(fit["surname_groups"], conditional)),
            "coupling_fit": fit["fit"], "coupling_sha256": digest(fit),
            "pair_probability": self.probability(first, last, base, assignments),
            "independent_pair_probability": self.probability(first, last, base, assignments, independent=True),
            "pair_evidence": "no_measured_pair_counts; conditional_family_fallback",
            "limitations": copy.deepcopy(self.config["limitations"])}
        source_ids = sorted(self.sources)
        naming = {"name": first + " " + last, "first_name": first, "last_name": last,
            "assignments": [{"attribute": key, "value": value, "origin": "model_prior_assignment",
                "source_ids": source_ids, "sampling": {"version": VERSION, "model_sha256": self.model_sha256,
                    "receipt_location": "base.naming_receipt", "rng_scope": scope},
                "interpretation": "Fictional identifier with declared naming dependencies; not identity evidence"}
                for key, value in (("fictional_given_name", first), ("fictional_surname", last))],
            "receipt": receipt, "sources": self.sources}
        return naming

    def apply(self, base, seed, assignments=()):
        return apply_name(base, self.sample(base, seed, assignments))

    def metadata(self):
        return {"version": VERSION, "model_sha256": self.model_sha256,
                "population_calibrated": False, "association_scale": self.association_scale,
                "country_scale": self.country_scale, "config": copy.deepcopy(self.config),
                "given_support": {s: len(names) for s, names in self.stock.items()},
                "surname_support": len(self.surnames),
                "marginal_policy": "IPF preserves each explicitly modeled context marginal, not national population calibration",
                "editor_policy": "birth_country_fixed_until_naming_reconditioning_is_implemented"}


def lock_country(assignments):
    for item in assignments:
        if item["id"] == "foreign_birth_country" and item.get("editable") is not False:
            item["editable"] = False
            item["edit_policy"] = VERSION + ": naming depends on birthplace; changing it requires name reconditioning"


def reconstruct(run, manifest, registry):
    declared = manifest.get("generation_contract", {}).get(KEY)
    if declared is None:
        if KEY in registry or manifest.get("name_model") == "dependent":
            raise ValueError("Dependent naming has no declared generation contract")
        return None
    if declared != VERSION or manifest.get("name_model") != "dependent":
        raise ValueError("Missing or unsupported dependent naming contract")
    model = DependentNameSampler(Path(run) / "source_inputs")
    if registry.get(KEY) != model.metadata():
        raise ValueError("Dependent naming registry differs from frozen model inputs")
    if any(registry.get("sources", {}).get(k) != v for k, v in model.sources.items()):
        raise ValueError("Dependent naming source metadata changed")
    for path, expected in model.input_hashes.items():
        if registry.get("input_hashes", {}).get(path) != expected or manifest.get("source_input_hashes", {}).get(path) != expected:
            raise ValueError("Dependent naming source changed: " + path)
    for name in ("src/rich_name_dependencies.py", "src/rich_names.py"):
        if manifest.get("source_code_hashes", {}).get(name) != hashlib.sha256((ROOT / name).read_bytes()).hexdigest():
            raise ValueError("Dependent naming code changed; use the frozen code: " + name)
    return model


def validate_row(row, profile, model):
    receipt = row["base"].get("naming_receipt", {})
    if model is None:
        if receipt.get("version") == VERSION:
            raise ValueError("Undeclared dependent name receipt")
        return
    if profile.get("base") != row["base"]:
        raise ValueError("Profile name or base changed")
    from grounded_population import PopulationSampler
    if not hasattr(model, "base_sampler"):
        model.base_sampler = PopulationSampler(model.root)
    original = model.base_sampler.sample_one(row["seed"], row["index"])
    if row["base"] != model.apply(original, row["seed"], row["components"]["assignments"]):
        raise ValueError("Dependent named base differs from exact source reconstruction")
    base = row["base"]
    naming = model.sample(base, row["seed"], row["components"]["assignments"])
    expected = naming["receipt"]
    actual = {k: v for k, v in receipt.items() if k not in {"previous_identifier", "previous_assignments"}}
    if actual != expected or any(base.get(k) != naming[k] for k in ("name", "first_name", "last_name")):
        raise ValueError("Dependent naming draw or receipt changed")
    found = [a for a in base["grounded_dossier"]["assignments"] if a["attribute"] in {"fictional_given_name", "fictional_surname"}]
    if found != naming["assignments"] or base["grounded_dossier"]["identity"]["name"] != naming["name"]:
        raise ValueError("Dependent name provenance or identity changed")
    for items in (row["components"]["assignments"], profile.get("selected_components", [])):
        if model.context(base, items) != model.context(base, row["components"]["assignments"]):
            raise ValueError("Birth country changed after dependent naming")
        if any(a.get("editable") is not False for a in items if a["id"] == "foreign_birth_country"):
            raise ValueError("Naming conditioning country must remain fixed")
