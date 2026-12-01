"""Child family roles from SCB counts, with an explicit modeled household join.

Register family, actual residence and custody are different concepts. This
adapter preserves the existing household and bereavement draws. It declines
unsupported joins instead of inventing a separation, adoption or residence plan.
"""
import copy
import hashlib
import json
import math
import random
from pathlib import Path

from rich_households import JsonStatTable

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-child-family-0.1"
MEASUREMENT_SEMANTICS_VERSION = "scb-child-register-family-2025-0.1"
COMPONENT_ID = "child_registered_family_type"
SOURCE_ID = "scb_child_family_type_2025"
SOURCE_YEAR = 2025
PERIOD = "31 December 2025"
RAW = "research/rich_personas/family_followup/raw/LE0102T17"
STATES = ("Sambo4", "Sambo5", "Sambo6", "EnsamMor", "EnsamFar", "Annan")
VALUE_LABELS = {
    "Sambo4": "sammanboende ursprungliga föräldrar",
    "Sambo5": "sammanboende mor och styvförälder",
    "Sambo6": "sammanboende far och styvförälder",
    "EnsamMor": "ensamstående mor", "EnsamFar": "ensamstående far",
    "Annan": "bor med annan person än föräldrar",
}
BACKGROUND = {
    "utrikes född": "1",
    "inrikes född med två utrikes födda föräldrar": "1",
    "inrikes född med en inrikes och en utrikes född förälder": "2",
    "inrikes född med två inrikes födda föräldrar": "2",
}
COMPATIBLE = {
    "SBMB25": ("Sambo4", "Sambo5", "Sambo6", "Annan"),
    "ESMB25": ("EnsamMor", "EnsamFar", "Annan"),
}
ASSUMPTIONS = (
    "SCB LE0102T17 counts home-living children and young people at 31 December 2025. This adapter uses exact ages 0–17, registered sex and Swedish/foreign background; parents' education is marginalized with the published total.",
    "The family-type table is not jointly observed with the existing household-person-position table. Restricting to compatible family types and renormalizing is a model prior, not an empirical conditional household distribution.",
    "The published family counts are not conditioned on parental survival. Applying their weights after requiring current-age parental-loss none is an additional unmeasured transport, not a calibrated bereavement joint.",
    "Household child position can include guardians, foster parents or other adult relatives. The family-table category Annan remains eligible in both supported household types; it does not establish foster care, adoption or a cause.",
    "Original parents include biological or adoptive parents. The parental-death measure does not resolve that identity crosswalk. Positive, missing or unrecognized current-age parental-loss evidence leaves this family component unavailable; no earlier assignment is changed.",
    "Register family type does not establish custody, nights spent in each home, contact with another parent, parents' sexual orientation, relationship quality, separation date, bereavement or trauma. Ordinary compatible relationships and actions may be developed as fiction.",
    "Unsupported ages, other/unknown household classes, missing source cells and unknown categories remain unavailable, never negative. Dependence on geography, household child count and other traits remains unmeasured.",
)
NARRATIVE_POLICY = (
    "Uppgiften gäller registrerad familjetyp vid årsskiftet 2025. Ursprungliga föräldrar "
    "kan vara biologiska eller adoptivföräldrar. Annan person anger inte vem personen är "
    "eller varför barnet bor där. Folkbokföring fastställer inte vårdnad, växelvis boende, "
    "umgänge eller en viss fördelning av nätter. Ensamstående eller styvförälder kräver "
    "ingen berättelse om konflikt, sorg eller övergivenhet. Utveckla förenliga personer, "
    "handlingar och vardagsrelationer som fiktion; skapa inte samma familjescen i alla porträtt. "
    "Familjeförhållandet kan framgå naturligt där det hör hemma och måste inte listas i alla fält."
)


def child_family_rng(seed, person_id):
    if type(seed) is not int or not isinstance(person_id, str) or not person_id:
        raise ValueError("Child-family seed must be an integer and person_id nonempty")
    return random.Random(f"rich-child-family:{seed}:{person_id}")


class ChildFamilySampler:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.input_hashes = {"src/rich_child_family.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        documents = {}
        for suffix in ("data", "metadata", "query", "receipt"):
            relative = RAW + "_" + suffix + ".json"
            content = (self.root / relative).read_bytes()
            self.input_hashes[relative] = hashlib.sha256(content).hexdigest()
            documents[suffix] = json.loads(content)
        receipt = documents["receipt"]
        for suffix, key in (("data", "response_sha256"), ("metadata", "metadata_sha256"),
                            ("query", "query_sha256")):
            if self.input_hashes[RAW + "_" + suffix + ".json"] != receipt[key]:
                raise ValueError("Child-family source hash mismatch: " + suffix)
        docs_relative = "research/rich_personas/family_followup/raw/documents_receipt.json"
        docs_bytes = (self.root / docs_relative).read_bytes()
        self.input_hashes[docs_relative] = hashlib.sha256(docs_bytes).hexdigest()
        for filename, evidence in json.loads(docs_bytes).items():
            if Path(filename).name != filename:
                raise ValueError("Child-family documentation path must be a filename")
            relative = str(Path(docs_relative).parent / filename)
            actual = hashlib.sha256((self.root / relative).read_bytes()).hexdigest()
            if actual != evidence["sha256"]:
                raise ValueError("Child-family definition hash mismatch: " + filename)
            self.input_hashes[relative] = actual
        self.table = JsonStatTable(documents["data"])
        if (tuple(self.table.indices["Familjetyp"]) != STATES or
                self.table.labels["Familjetyp"] != VALUE_LABELS or
                set(self.table.indices["Tid"]) != {"2025"} or
                set(self.table.indices["ContentsCode"]) != {"000000UJ"}):
            raise ValueError("Changed child-family source definition")
        self.sources = {SOURCE_ID: {
            "id": SOURCE_ID, "title": documents["metadata"]["title"], "publisher": "SCB",
            "reference_year": SOURCE_YEAR, "reference_period": PERIOD,
            "unit": "home_living_child_or_young_person",
            "url": "https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0102__LE0102B/LE0102T17/",
            "cache": RAW + "_data.json", "sha256": self.input_hashes[RAW + "_data.json"],
            "limitations": list(ASSUMPTIONS),
        }}

    def registry_metadata(self):
        return {"version": VERSION, "source_ids": [SOURCE_ID],
                "input_hashes": dict(self.input_hashes), "assumptions": list(ASSUMPTIONS),
                "rng_scope": "rich-child-family:{seed}:{persona_uuid}",
                "components": [{"id": COMPONENT_ID, "enabled": True, "unit": "person",
                    "label_sv": "Barnets registrerade familjetyp", "source_ids": [SOURCE_ID],
                    "states": list(STATES), "value_labels": dict(VALUE_LABELS),
                    "reference_year": SOURCE_YEAR, "reference_period": PERIOD,
                    "measurement_semantics_version": MEASUREMENT_SEMANTICS_VERSION,
                    "eligible_population": {"minimum_age": 0, "maximum_age": 17,
                        "household_position": "BBarn", "household_types": list(COMPATIBLE),
                        "current_age_parental_loss": "none"},
                    "narrative_policy": NARRATIVE_POLICY}]}

    def distribution(self, age, registered_sex_code, background):
        if type(age) is not int or not 0 <= age <= 17:
            raise ValueError("Only exact ages 0–17 are activated; no extrapolation")
        if registered_sex_code not in ("1", "2") or background not in BACKGROUND:
            raise ValueError("Unknown registered sex or SCB background; no inferred category")
        coords = {"Kon": "5" if registered_sex_code == "1" else "6", "Alder": str(age),
                  "UtlBakgrund": BACKGROUND[background], "UtbNivaForalder": "30",
                  "ContentsCode": "000000UJ", "Tid": "2025"}
        counts = {state: self.table.get(**coords, Familjetyp=state) for state in STATES}
        if any(v is None for v in counts.values()):
            raise ValueError("Missing/suppressed family count; no zero imputation or pooled fallback")
        total = sum(counts.values())
        if total <= 0:
            raise ValueError("Empty child-family source population")
        return {"states": list(STATES), "state_counts": counts, "source_denominator": total,
                "empirical_probabilities": {k: v / total for k, v in counts.items()},
                "source_coordinates": coords,
                "source_denominator_population": "home-living children of this age, registered sex and background, across all six family types"}

    def sample(self, base, rng, existing_assignments=()):
        result = {"assignments": [], "unavailable": [], "assumptions": list(ASSUMPTIONS),
                  "receipt": {"adapter_version": VERSION, "source_ids": [SOURCE_ID],
                              "input_hashes": dict(self.input_hashes),
                              "rng_draws": 0}}
        known = list(existing_assignments)
        if any(a.get("id") == COMPONENT_ID for a in known):
            result["receipt"]["status"] = "preserved_existing_assignment"
            return result
        by_id = {a.get("id"): a for a in known}
        age = base.get("age")
        household = by_id.get("household_person_position", {})
        position = household.get("value", {})
        loss = by_id.get("parental_loss_by_current_age", {})
        kind = position.get("household_type") if isinstance(position, dict) else None
        reason = None
        if type(age) is not int or not 0 <= age <= 17:
            reason = "age_outside_activated_0_17_scope"
        elif base.get("grounded_dossier", {}).get("population_reference_year", SOURCE_YEAR) != SOURCE_YEAR:
            reason = "population_year_outside_2025_scope"
        elif (household.get("source_ids") != ["scb_household_position"] or
              household.get("reference_period") != PERIOD or
              not isinstance(position, dict) or position.get("position") != "BBarn" or
              kind not in COMPATIBLE):
            reason = "unsupported_or_unknown_household_child_position"
        elif (loss.get("source_ids") != ["scb_parent_loss_stock_2025"] or
              loss.get("event_age_window") != [0, age] or loss.get("value") != "none"):
            reason = "parent_identity_scope_unresolved"
        if reason is None:
            try:
                distribution = self.distribution(age, base.get("registered_sex_code"), base.get("background"))
            except (ValueError, KeyError, TypeError) as error:
                reason = str(error)
        if reason:
            result["unavailable"].append({"id": COMPONENT_ID, "source_ids": [SOURCE_ID], "reason": reason})
            result["receipt"].update(status="unavailable", reason=reason)
            return result
        counts = distribution["state_counts"]
        denominator = sum(counts[s] for s in COMPATIBLE[kind])
        if denominator <= 0:
            result["unavailable"].append({"id": COMPONENT_ID, "source_ids": [SOURCE_ID],
                                          "reason": "empty_compatible_family_pool"})
            result["receipt"].update(status="unavailable", reason="empty_compatible_family_pool")
            return result
        probabilities = {s: counts[s] / denominator if s in COMPATIBLE[kind] else 0.0 for s in STATES}
        uniform = rng.random()
        if isinstance(uniform, bool) or not isinstance(uniform, (float, int)) or not math.isfinite(uniform) or not 0 <= uniform < 1:
            raise ValueError("Child-family RNG must return a finite number in [0,1)")
        cumulative, value = 0.0, None
        for state, p in probabilities.items():
            cumulative += p
            if uniform < cumulative:
                value = state
                break
        if value is None:  # Float rounding at the upper endpoint only.
            value = next(s for s in reversed(STATES) if probabilities[s] > 0)
        distribution.update(probabilities=probabilities, model_denominator=denominator,
                            compatible_states=list(COMPATIBLE[kind]),
                            probability_basis="modeled compatibility restriction of published child-level family counts")
        result["assignments"].append({
            "id": COMPONENT_ID, "label_sv": "Barnets registrerade familjetyp", "value": value,
            "value_sv": VALUE_LABELS[value], "value_labels": dict(VALUE_LABELS), "unit": "person",
            "origin": "model_prior_assignment", "source_ids": [SOURCE_ID],
            "reference_year": SOURCE_YEAR, "reference_period": PERIOD,
            "measurement_semantics_version": MEASUREMENT_SEMANTICS_VERSION,
            "distribution": distribution, "draw": uniform, "notes": list(ASSUMPTIONS),
            "narrative_policy": NARRATIVE_POLICY,
            "conditioning": {"age": age, "registered_sex_code": base["registered_sex_code"],
                "scb_background": BACKGROUND[base["background"]], "household_type": kind,
                "household_position": "BBarn", "current_age_parental_loss": "none",
                "join_status": "model_prior_not_measured_joint"},
            "editable": False})
        result["receipt"].update(status="assigned", rng_draws=1, assignment_ids=[COMPONENT_ID])
        return result

    def enrich(self, components, base, rng, *, copy_components=True):
        result = copy.deepcopy(components) if copy_components else components
        if any(a.get("id") == COMPONENT_ID for a in result["assignments"]):
            result.setdefault("child_family_receipt", self.sample(base, rng, result["assignments"])["receipt"])
            return result
        sampled = self.sample(base, rng, result["assignments"])
        result["unavailable"] = [a for a in result["unavailable"] if a.get("id") != COMPONENT_ID]
        for key in ("assignments", "unavailable", "assumptions"):
            for value in sampled[key]:
                if value not in result[key]:
                    result[key].append(value)
        result["child_family_receipt"] = sampled["receipt"]
        return result
