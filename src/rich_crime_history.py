"""Person-level recorded legal histories from Brå's Swedish birth cohorts.

The measured quantity is lagföring, not all offending, court convictions alone,
or a criminal disposition. Only the any-lagföring parent and its fraud subset
are activated. Published cumulative age checkpoints are never interpolated into
annual hazards or extrapolated into a complete lifetime history.
"""
import copy
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-crime-history-0.1"
EVIDENCE = "research/rich_personas/health_crime/crime_history_evidence.json"
PARENT = "crime_recorded_lagforing_history"
FRAUD = "crime_recorded_fraud_history"
SEX_MAP = {"Man": "Män", "Män": "Män", "man": "Män", "male": "Män", "1": "Män",
           "Kvinna": "Kvinnor", "Kvinnor": "Kvinnor", "woman": "Kvinnor", "female": "Kvinnor", "2": "Kvinnor"}
NARRATIVE_POLICY = (
    "Inget brottstema eller omnämnande krävs. Ett lagföringsbeslut är inte automatiskt en dom "
    "i domstol eller ett fängelsestraff. Ett negativt utfall gäller bara registrerade beslut "
    "under den angivna perioden; det betyder inte att personen aldrig begått brott. "
    "Tiden efter observationsgränsen är okänd. Exakt händelseår, påföljd, antal beslut och "
    "nuvarande brottslighet är inte fastställda. Vanliga omständigheter får utvecklas som "
    "märkt fiktion, men nya betydande brottsuppgifter behöver egen redovisad grund."
)


def _integer(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(name + " must be an integer >= " + str(minimum))
    return value


def _percentage(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError("missing or invalid percentage; not zero-imputed")
    return float(value)


def _odds_scale(probability, multiplier):
    return probability * multiplier / (1 - probability + probability * multiplier)


def _yes_no(probability):
    return {"yes": probability, "no": 1 - probability}


class CrimeHistorySampler:
    """Scope-aware adapter with explicit opt-in transport beyond measured cohorts.

    ``transport='none'`` leaves out-of-cohort and adult-migrant records unknown.
    ``transport='nearest_cohort'`` supplies an explicitly labeled model prior:
    nearest published birth cohort, same registered sex, same-or-lower attained
    age. This is NOT a measured older-person or migrant estimate.

    ``residence_proxy='born_in_sweden'`` treats Swedish birth as a declared proxy
    for residence at 15; it cannot establish that history. Pass an actual
    ``resident_at_15`` observation or use ``residence_proxy='none'`` to disable it.
    ``prior_odds_multiplier`` changes only model-prior proposals, for sensitivity
    runs; it is never presented as a fitted or empirically estimated adjustment.
    """
    def __init__(self, root=ROOT, evidence=None, transport="none",
                 residence_proxy="born_in_sweden", prior_odds_multiplier=1.0):
        if transport not in ("none", "nearest_cohort"):
            raise ValueError("unknown crime-history transport policy")
        if residence_proxy not in ("none", "born_in_sweden"):
            raise ValueError("unknown residence-at-15 proxy policy")
        if isinstance(prior_odds_multiplier, bool) or not isinstance(prior_odds_multiplier, (int, float)) or not math.isfinite(prior_odds_multiplier) or prior_odds_multiplier <= 0:
            raise ValueError("prior_odds_multiplier must be positive and finite")
        self.root = Path(root)
        if evidence is None:
            content = (self.root / EVIDENCE).read_bytes()
            self.evidence = json.loads(content)
        else:
            self.evidence = copy.deepcopy(evidence)
            content = json.dumps(evidence, ensure_ascii=False, sort_keys=True).encode()
        self.transport, self.residence_proxy = transport, residence_proxy
        self.prior_odds_multiplier = float(prior_odds_multiplier)
        source = self.evidence["source"]
        self.sources = {source["id"]: copy.deepcopy(source)}
        self.source_id = source["id"]
        self.input_hashes = {EVIDENCE: hashlib.sha256(content).hexdigest(),
                             "src/rich_crime_history.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        self.index = {}
        for kind in ("any_lagforing", "fraud_lagforing"):
            table = self.evidence["tables"][kind]
            cells = {}
            for cell in table["cells"]:
                key = (cell["birth_year"], cell["sex"], cell["through_age"])
                if key in cells:
                    raise ValueError("duplicate crime-history source cell")
                cells[key] = copy.deepcopy(cell)
            self.index[kind] = cells
        self.components = [
            {"id": PARENT, "label_sv": "Registrerad lagföringshistorik till angiven ålder", "kind": "any_lagforing"},
            {"id": FRAUD, "label_sv": "Registrerad lagföring för bedrägeri eller bidragsbrott till angiven ålder", "kind": "fraud_lagforing"},
        ]
        for spec in self.components:
            spec.update(adapter=VERSION, enabled=True, domain="recorded_legal_history", unit="person",
                        source_ids=[self.source_id], narrative_policy=NARRATIVE_POLICY,
                        eligible_population={"minimum_age": 15, "birth_cohorts": source["cohort_birth_years"],
                                             "residence": "registered in Sweden on the 15th birthday"},
                        reference_period="cumulative recorded decisions through an explicit published age checkpoint",
                        notes=copy.deepcopy(source["limitations"]))

    def registry_metadata(self):
        return {"version": VERSION, "components": copy.deepcopy(self.components),
                "source_ids": list(self.sources),
                "transport": self.transport, "residence_proxy": self.residence_proxy,
                "prior_odds_multiplier": self.prior_odds_multiplier,
                "parent_subset_method": "P(fraud | any lagföring) = P(fraud) / P(any lagföring), same source cell frame"}

    def _context(self, base, resident_at_15):
        age = _integer(base.get("age"), "age")
        if age < 15:
            raise ValueError("below age 15; outside criminal-responsibility and source universe, not a negative history")
        sex = SEX_MAP.get(base.get("sex"))
        if sex is None:
            raise ValueError("no applicable registered-sex source cell; not inferred from gender identity, name or origin")
        year = base.get("grounded_dossier", {}).get("population_reference_year", base.get("reference_year"))
        birth = base.get("birth_year")
        notes = []
        if birth is None:
            year = _integer(year, "population reference year", 1900)
            birth = year - age
            notes.append("Birth cohort derived as population reference year minus age; year-end-age convention, not an observed birthday.")
        else:
            birth = _integer(birth, "birth_year", 1900)
            if year is None:
                year = birth + age
                notes.append("Population reference year inferred from explicit birth year plus age.")
            else:
                year = _integer(year, "population reference year", 1900)
                if year - birth not in (age, age + 1):
                    raise ValueError("birth year, age and population reference year are inconsistent")
        if resident_at_15 is None:
            resident_at_15 = base.get("resident_in_sweden_at_15")
        if resident_at_15 is not None and not isinstance(resident_at_15, bool):
            raise ValueError("resident_at_15 must be true, false or unknown")
        prior_reasons = []
        if resident_at_15 is not True:
            swedish_birth = str(base.get("country_of_birth", "")).strip().lower() in {"sverige", "sweden", "se"}
            if resident_at_15 is None and self.residence_proxy == "born_in_sweden" and swedish_birth:
                prior_reasons.append("Swedish birth is used as a model proxy for residence at 15; emigration/return history is not observed.")
            elif self.transport == "nearest_cohort":
                prior_reasons.append("Source residence-at-15 eligibility is false or unknown. Transport to this person is a model prior, not a measured migrant or residence-history estimate.")
            else:
                raise ValueError("residence in Sweden at 15 is false or unknown; no applicable empirical history and residence transport disabled")
        first, last = self.evidence["source"]["cohort_birth_years"]
        source_birth = birth
        if not first <= birth <= last:
            if self.transport == "none":
                raise ValueError("birth cohort outside measured 1958–2007 cohorts; cohort transport disabled")
            source_birth = min(last, max(first, birth))
            prior_reasons.append("Nearest-cohort transport from birth year %s to %s is an unvalidated model prior; age, calendar period and cohort effects are not separated." % (source_birth, birth))
        end_year = self.evidence["source"]["observation_years"][1]
        eligible_ages = [a for b, s, a in self.index["any_lagforing"]
                         if b == source_birth and s == sex and a <= age and source_birth + a <= end_year
                         and (b, s, a) in self.index["fraud_lagforing"]]
        if not eligible_ages:
            raise ValueError("no common observed age checkpoint for parent and fraud; missing data is not zero")
        cutoff = max(eligible_ages)
        return {"age": age, "reference_year": year, "birth_year": birth, "source_birth_year": source_birth,
                "source_registered_sex": sex, "through_age": cutoff,
                "resident_at_15": resident_at_15,
                "source_decision_years": [source_birth + 15, source_birth + cutoff],
                "persona_history_years": [birth + 15, birth + cutoff],
                "unobserved_later_ages": [cutoff + 1, age] if cutoff < age else [],
                "prior_reasons": prior_reasons, "notes": notes,
                "origin": "model_prior_assignment" if prior_reasons else "empirical_assignment"}

    def _cell(self, kind, context):
        table = self.evidence["tables"][kind]
        key = (context["source_birth_year"], context["source_registered_sex"], context["through_age"])
        cell = copy.deepcopy(self.index[kind][key])
        _percentage(cell.get("percent"))
        cell.update(table=table["table_number"], sheet=context["source_registered_sex"],
                    file=table["file"], source_url=table["url"], unit=table["unit"], sha256=table["sha256"])
        return cell

    def sample(self, base, rng, existing_assignments=(), resident_at_15=None):
        result = {"assignments": [], "unavailable": [], "assumptions": []}
        known = {a["id"]: a for a in existing_assignments}
        if PARENT in known or FRAUD in known:
            # Never combine a new subset draw with an old, possibly edited parent
            # from a different observation window. Resuming preserves the bundle.
            for spec in self.components:
                result["unavailable"].append({"id": spec["id"], "source_ids": spec["source_ids"],
                    "reason": "history bundle already assigned; no duplicate or partial cross-window redraw"})
            return result
        try:
            context = self._context(base, resident_at_15)
            parent_cell = self._cell("any_lagforing", context)
            fraud_cell = self._cell("fraud_lagforing", context)
            any_p, fraud_p = (_percentage(c["percent"]) / 100 for c in (parent_cell, fraud_cell))
            if fraud_p > any_p:
                raise ValueError("fraud subset exceeds any-lagföring parent; inconsistent source cells")
            empirical_any, empirical_fraud = any_p, fraud_p
            if context["origin"] == "model_prior_assignment":
                any_p = _odds_scale(any_p, self.prior_odds_multiplier)
                fraud_p = _odds_scale(fraud_p, self.prior_odds_multiplier)
            notes = list(self.evidence["source"]["limitations"]) + context["notes"] + context["prior_reasons"]
            notes.append("Registered-sex source cells are used; gender identity, names, religion and ethnic background do not determine or edit crime-history eligibility or probability.")
            if context["through_age"] < context["age"]:
                notes.append("No information is assigned for ages %s–%s after the published cutoff; this is not a complete history to the persona's current age." % (context["through_age"] + 1, context["age"]))
            if context["origin"] == "model_prior_assignment":
                notes.append("Sensitivity parameter prior_odds_multiplier=%s; applied to both source marginals, not fitted to this target population." % self.prior_odds_multiplier)
            period = "recorded decisions from age 15 through age %s, source cohort %s (%s–%s); later history unknown" % (
                context["through_age"], context["source_birth_year"], *context["source_decision_years"])
            parent_value = None
            for spec, cell, empirical_p, target_p in zip(self.components, (parent_cell, fraud_cell),
                                                       (empirical_any, empirical_fraud), (any_p, fraud_p)):
                child = spec["id"] == FRAUD
                actual_p = (fraud_p / any_p if parent_value == "yes" and any_p else 0) if child else any_p
                draw = rng.random()
                if not 0 <= draw < 1:
                    raise ValueError("RNG must return a value in [0,1)")
                value = "yes" if draw < actual_p else "no"
                if not child:
                    parent_value = value
                cutoff = context["through_age"]
                noun = "för bedrägeri eller bidragsbrott " if child else ""
                labels = {"yes": "har minst ett registrerat lagföringsbeslut %sfrån 15 till och med %s års ålder" % (noun, cutoff),
                          "no": "har inget registrerat lagföringsbeslut %sfrån 15 till och med %s års ålder; faktisk brottslighet och senare historia är okända" % (noun, cutoff)}
                distribution = {"states": ["yes", "no"], "probabilities": _yes_no(actual_p),
                                "target_probabilities": _yes_no(target_p),
                                "raw_percent": {"yes": cell["percent"], "no": 100 - cell["percent"]},
                                "empirical_probabilities": _yes_no(empirical_p),
                                "conditioning": copy.deepcopy(context), "source_cells": [copy.deepcopy(cell)],
                                "source_locator": "Table %s, sheet %s, cell %s" % (cell["table"], cell["sheet"], cell["cell"]),
                                "probability_basis": "direct_cumulative_person_percentage" if not child else "derived_nested_subset_ratio",
                                "prior_odds_multiplier": self.prior_odds_multiplier if context["prior_reasons"] else None}
                if child:
                    distribution["source_cells"].insert(0, copy.deepcopy(parent_cell))
                    distribution["parent_conditioning"] = {"id": PARENT, "value": parent_value,
                        "method": "nested_subset_ratio", "derived_yes_given_parent_yes": fraud_p / any_p if any_p else 0}
                assignment = {k: copy.deepcopy(spec[k]) for k in ("id", "label_sv", "domain", "source_ids", "unit", "eligible_population", "narrative_policy")}
                assignment.update(value=value, value_sv=labels[value], value_labels=labels, origin=context["origin"],
                                  reference_year=2023, reference_period=period, distribution=distribution, draw=draw,
                                  probability_basis=distribution["probability_basis"], notes=notes + [NARRATIVE_POLICY])
                result["assignments"].append(assignment)
            result["assumptions"].extend(context["notes"] + context["prior_reasons"])
            result["assumptions"].append("Fixed age-15 cohort denominator is applied to currently living residents; selection from death/emigration is not adjusted.")
        except (ValueError, KeyError, TypeError) as error:
            result["assignments"] = []  # The two-component bundle is atomic.
            for spec in self.components:
                result["unavailable"].append({"id": spec["id"], "source_ids": spec["source_ids"], "reason": str(error)})
        return result

    def enrich(self, components, base, rng, resident_at_15=None):
        result = copy.deepcopy(components)
        extra = self.sample(base, rng, result.get("assignments", []), resident_at_15)
        for key in ("assignments", "unavailable", "assumptions"):
            result.setdefault(key, []).extend(extra[key])
        return result
