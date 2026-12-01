"""Bounded HBSC self-rated health for exact ages 11, 13 and 15.

The six empirical school-survey rates are transported to 2025 register-sampled
children under explicit assumptions. This is not the adult health adapter and
does not infer symptoms, diagnoses, subgroup identity or unobserved ages.
"""
import copy
import hashlib
import html
import json
import math
import random
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-child-health-0.1"
MEASUREMENT_SEMANTICS_VERSION = "hbsc-child-selfrated-health-2021-22-0.1"
COMPONENT_ID = "child_selfrated_general_health"
SOURCE_ID = "fhm_hbsc_selfrated_health_2021_22"
EVIDENCE = "research/rich_personas/health_crime/child_health_evidence.json"
PERIOD = "current self-report"
SOURCE_YEAR = 2022
SOURCE_WAVE = "2021/22"
TARGET_YEAR = 2025
AGES = (11, 13, 15)
STATES = ("good_or_very_good", "fairly_poor_or_poor")
VALUE_LABELS = {
    "good_or_very_good": "skattar sin allmänna hälsa som bra eller mycket bra",
    "fairly_poor_or_poor": "skattar sin allmänna hälsa som ganska dålig eller dålig",
}
SURVEY_GROUPS = {"1": "pojkar", "2": "flickor"}
MATCHING_SELF_DESCRIPTION = {"1": "man", "2": "woman"}
ASSUMPTIONS = (
    "Model assumption: the Swedish HBSC 2021/22 school-survey rates are transported to the 2025 synthetic population; no 2025 child-health observation is claimed.",
    "Model assumption: respondents in ordinary compulsory schools are used for register-sampled children at exact ages 11, 13 and 15; school exclusions and nonresponse remain unmeasured.",
    "Model assumption: registered-sex codes 1/2 are crosswalked to self-answered survey categories pojkar/flickor only when no contradictory, other or uninterpretable self-description is assigned. These categories are not verified equivalent; no identity is inferred or changed.",
    "Published rounded whole percentages define two grouped self-assessment states; the lower-health group is the complement of the rounded positive percentage, not a separately measured exact cell.",
    "No age interpolation or extrapolation, within-group response category, diagnosis, symptom, cause or absence of illness is assigned. Both outcomes are substantive self-assessments.",
    "This health draw is independent of other characteristics conditional on the supported age and crosswalked survey category; their joint distributions are not identified here.",
)
NARRATIVE_POLICY = (
    "Barnets egen skattning gäller den allmänna hälsan nu. Bra eller mycket bra betyder inte "
    "att barnet saknar sjukdom, symtom, funktionsnedsättning eller vårdbehov. Ganska dålig eller "
    "dålig anger ingen bestämd orsak eller diagnos. Vilket av de två svaren inom den valda gruppen "
    "barnet gav är inte fastställt. Båda grupperna är uppgifter om självskattad hälsa, inte "
    "frånvaro av en egenskap. Måttet måste inte nämnas i biografin."
)


def child_health_rng(seed, person_id):
    """Create a separate reproducible stream; never consume a population RNG."""
    if type(seed) is not int or not isinstance(person_id, str) or not person_id:
        raise ValueError("Child-health seed must be an integer and person_id a nonempty string")
    return random.Random(f"rich-child-health:{seed}:{person_id}")


def _sha(content):
    return hashlib.sha256(content).hexdigest()


def _percent(value):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not 0 <= value <= 100):
        raise ValueError("Missing or invalid child-health percentage; not zero-imputed")
    return value


class ChildHealthSampler:
    """Use one caller-owned dedicated RNG draw for an eligible source cell.

    Pass ``child_health_rng(seed, person_id)`` to isolate this adapter from all
    existing draws. Unsupported input or an existing same-ID assignment consumes
    no draw. ``evidence`` is an optional copied document for offline validation;
    its exact serialized hash and all underlying source hashes remain visible.
    """

    def __init__(self, root=ROOT, evidence=None):
        self.root = Path(root)
        content = ((self.root / EVIDENCE).read_bytes() if evidence is None else
                   json.dumps(evidence, ensure_ascii=False, sort_keys=True).encode())
        self.evidence = json.loads(content)
        if (self.evidence.get("schema_version") != "child-health-operational-evidence-0.1"
                or self.evidence.get("component_id") != COMPONENT_ID
                or self.evidence.get("source", {}).get("id") != SOURCE_ID):
            raise ValueError("Unexpected child-health evidence contract")
        self.input_hashes = {
            EVIDENCE: _sha(content), "src/rich_child_health.py": _sha(Path(__file__).read_bytes())}
        caches = {}
        for record in self.evidence["input_sources"]:
            path = record["path"]
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("Child-health evidence paths must stay within the repository")
            raw = (self.root / path).read_bytes()
            actual = _sha(raw)
            if actual != record["sha256"]:
                raise ValueError("Child-health source hash mismatch: " + path)
            self.input_hashes[path] = actual
            caches[path] = raw
        source = self.evidence["source"]
        raw = caches[source["cached_file"]]
        if _sha(raw) != source["cached_file_sha256"]:
            raise ValueError("Child-health publication cache hash mismatch")
        normalized = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", raw.decode("utf-8")))).strip()
        for item in self.evidence["evidence_index"]:
            low, high = item["normalized_text_character_span"]
            if normalized[low:high] != item["quote"]:
                raise ValueError("Child-health evidence quote mismatch: " + item["id"])
        measurement = self.evidence["measurement"]
        if (measurement.get("original_response_categories_sv") !=
                ["Mycket bra", "Bra", "Ganska dålig", "Dålig"]
                or measurement.get("grouped_states") != {
                    STATES[0]: ["Mycket bra", "Bra"], STATES[1]: ["Ganska dålig", "Dålig"]}):
            raise ValueError("Changed child-health response categories")
        if (source.get("observation_period") != SOURCE_WAVE
                or source.get("reference_year") != SOURCE_YEAR
                or self.evidence.get("target_population_year") != TARGET_YEAR):
            raise ValueError("Changed child-health source or target period")
        self.sources = {SOURCE_ID: copy.deepcopy(source)}
        self.sources[SOURCE_ID]["limitations"] = list(ASSUMPTIONS)
        self._cells = {}
        for cell in self.evidence["cells"]:
            key = (cell.get("age"), cell.get("source_sex_category"))
            if type(key[0]) is not int or key[0] not in AGES or key[1] not in SURVEY_GROUPS.values():
                raise ValueError("Unsupported child-health evidence cell")
            if key in self._cells:
                raise ValueError("Duplicate child-health evidence cell")
            self._cells[key] = copy.deepcopy(cell)
        self.components = [{
            "id": COMPONENT_ID, "label_sv": "Barnets självskattade allmänna hälsa",
            "domain": "health_behaviour", "unit": "person", "enabled": True,
            "adapter": VERSION, "source_ids": [SOURCE_ID],
            "eligible_population": {"exact_ages": list(AGES)},
            "reference_year": SOURCE_YEAR, "reference_period": PERIOD,
            "source_wave": SOURCE_WAVE, "target_population_year": TARGET_YEAR,
            "measurement_semantics_version": MEASUREMENT_SEMANTICS_VERSION,
            "states": list(STATES), "value_labels": dict(VALUE_LABELS),
            "narrative_policy": NARRATIVE_POLICY,
        }]

    def registry_metadata(self):
        """External adapter metadata; not input to the generic component sampler."""
        return {"version": VERSION, "source_ids": [SOURCE_ID],
                "components": copy.deepcopy(self.components),
                "input_hashes": dict(self.input_hashes), "assumptions": list(ASSUMPTIONS),
                "rng_contract": "one dedicated caller-owned draw if eligible; otherwise zero",
                "source_cells": len(self._cells), "expected_source_cells": 6,
                "source_wave": SOURCE_WAVE, "target_population_year": TARGET_YEAR}

    def distribution(self, age, source_sex_category):
        """Return the measured grouped rate and rounded complement, never zero-fill."""
        if type(age) is not int or age not in AGES or source_sex_category not in SURVEY_GROUPS.values():
            raise ValueError("No child-health cell for this exact age and survey category")
        cell = self._cells.get((age, source_sex_category))
        if cell is None:
            raise ValueError("Missing child-health source cell; not zero-imputed")
        positive = _percent(cell.get("good_or_very_good_percent"))
        lower = _percent(cell.get("fairly_poor_or_poor_percent_derived"))
        if lower != 100 - positive:
            raise ValueError("Child-health complement disagrees with rounded published rate")
        return {"states": list(STATES),
                "probabilities": {STATES[0]: positive / 100, STATES[1]: lower / 100},
                "raw_percent": {STATES[0]: positive, STATES[1]: lower},
                "source_cells": [copy.deepcopy(cell)],
                "probability_basis": "published rounded Swedish HBSC grouped rate and its derived complement, with explicit population/time/category transport",
                "item_denominator": None, "confidence_intervals": None,
                "precision": "published rounded whole percentages, not exact population probabilities"}

    def sample(self, base, rng, existing_assignments=()):
        known = list(existing_assignments)
        result = {"assignments": [], "unavailable": [], "assumptions": list(ASSUMPTIONS),
                  "receipt": {"adapter_version": VERSION, "source_ids": [SOURCE_ID],
                              "input_hashes": dict(self.input_hashes), "rng_draws": 0}}
        existing = [a for a in known if a.get("id") == COMPONENT_ID]
        if existing:
            result["receipt"].update(status="preserved_existing_assignment",
                                     preserved_assignment_ids=[COMPONENT_ID])
            return result
        age, registered = base.get("age"), base.get("registered_sex_code")
        reason = None
        if type(age) is not int or age not in AGES:
            reason = "No measured exact-age cell; only ages 11, 13 and 15 are supported without interpolation or extrapolation"
        elif not isinstance(registered, str) or registered not in SURVEY_GROUPS:
            reason = "No supported registered-sex code for the explicit survey-category crosswalk; no inference from name, origin or identity"
        else:
            descriptions = [a.get("value") for a in known if a.get("id") == "gender_identity_self_description"]
            if base.get("gender_identity") is not None:
                descriptions.append(base["gender_identity"])
            if any(value != MATCHING_SELF_DESCRIPTION[registered] for value in descriptions):
                reason = "Assigned gender self-description contradicts, is outside, or does not resolve the registered-sex crosswalk; unavailable rather than remapped or treated as a negative health response"
        if reason is None:
            try:
                distribution = self.distribution(age, SURVEY_GROUPS[registered])
            except ValueError as exc:
                reason = str(exc)
        if reason:
            result["unavailable"].append({"id": COMPONENT_ID, "source_ids": [SOURCE_ID], "reason": reason})
            result["receipt"].update(status="unavailable", reason=reason)
            return result
        conditioning = {"age": age, "registered_sex_code": registered,
                        "source_sex_category": SURVEY_GROUPS[registered],
                        "category_mapping": "model_assumption_registered_sex_to_self_answered_survey_category",
                        "self_description_check": "compatible_assigned_description" if descriptions else "no_description_assigned"}
        uniform = rng.random()
        if (isinstance(uniform, bool) or not isinstance(uniform, (int, float))
                or not math.isfinite(uniform) or not 0 <= uniform < 1):
            raise ValueError("Child-health RNG must return a finite number in [0,1)")
        value = STATES[0] if uniform < distribution["probabilities"][STATES[0]] else STATES[1]
        distribution["conditioning"] = copy.deepcopy(conditioning)
        assignment = copy.deepcopy(self.components[0])
        assignment.update(value=value, value_sv=VALUE_LABELS[value], origin="model_prior_assignment",
                          probability_basis=distribution["probability_basis"], distribution=distribution,
                          draw=uniform, conditioning=conditioning, notes=[*ASSUMPTIONS, NARRATIVE_POLICY])
        result["assignments"].append(assignment)
        result["receipt"].update(status="assigned", rng_draws=1, conditioning=copy.deepcopy(conditioning),
                                 draw=uniform, value=value)
        return result

    def enrich(self, components, base, rng, *, copy_components=True):
        """Copy and extend components once, retaining an existing assignment verbatim."""
        result = copy.deepcopy(components) if copy_components else components
        if (any(a.get("id") == COMPONENT_ID for a in result.get("assignments", []))
                and "child_health_receipt" in result):
            return result
        extra = self.sample(base, rng, result.get("assignments", []))
        for key in ("assignments", "unavailable", "assumptions"):
            target = result.setdefault(key, [])
            target.extend(item for item in extra[key] if item not in target)
        result["child_health_receipt"] = extra["receipt"]
        return result
