"""Source-anchored life-history enrichment, with explicit scope transport.

This module adds parental loss, own registered-child parity, and personal
religious affiliation/importance. It never overwrites existing assignments.
Household children are context, not observations of the focal person's parity.
No inference or network calls occur here.
"""
import copy
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-life-history-0.1"
EVIDENCE_FILE = "research/rich_personas/identity/activation_evidence.json"
LOSS_LABELS = {
    "none": "ingen registrerad föräldraförlust under den angivna tiden",
    "mother_only": "modern avled under den angivna tiden",
    "father_only": "fadern avled under den angivna tiden",
    "both": "båda föräldrarna avled under den angivna tiden",
}
PARITY_LABELS = {"zero": "inga registrerade egna barn", "one": "ett registrerat eget barn",
                 "two": "två registrerade egna barn", "three": "tre registrerade egna barn",
                 "four_or_more": "fyra eller fler registrerade egna barn"}
AFFILIATION_LABELS = {
    "christian": "kristen", "muslim": "muslim", "jewish": "judisk religion",
    "buddhist": "buddhist", "hindu": "hindu", "other": "annan religion, inte specificerad",
    "unaffiliated": "ingen religiös tillhörighet", "not_stated": "inte uppgett religiös tillhörighet",
}
IMPORTANCE_LABELS = {"very": "mycket viktig", "somewhat": "ganska viktig",
                     "not_very": "inte särskilt viktig", "not_at_all": "inte alls viktig",
                     "not_stated": "inte uppgett religionens betydelse"}
RELIGION_CONTEXT_IDS = ("belief_in_god", "weekly_prayer", "monthly_religious_attendance",
                        "church_of_sweden_membership")
NEW_IDS = ("parental_loss_by_current_age", "parental_loss_by_age18",
           "registered_own_child_count_group", "personal_religious_affiliation",
           "religion_personal_importance")


def _normalize(weights):
    if not weights or any(isinstance(v, bool) or not isinstance(v, (float, int)) or
                          not math.isfinite(v) or v < 0 for v in weights.values()):
        raise ValueError("Weights must be finite and nonnegative")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Weights must have positive total")
    return {k: v/total for k, v in weights.items()}


def _draw(probabilities, rng):
    u = rng.random()
    if not isinstance(u, (int, float)) or not math.isfinite(u) or not 0 <= u < 1:
        raise ValueError("RNG must return a value in [0,1)")
    cumulative = 0.0
    for state, p in probabilities.items():
        cumulative += p
        if u < cumulative:
            return state, u
    return next(k for k in reversed(probabilities) if probabilities[k] > 0), u


def _sweden_born(base):
    background = str(base.get("background", ""))
    return background.startswith("inrikes född") or background in {"Sweden-born", "sweden_born"}


def religion_joint(evidence, rounded_zero_percent=.25):
    """Modeled joint preserving adjusted affiliation and normalized importance.

    A displayed zero supports [0,.5) percent under nearest-integer rounding.
    Four zero categories get the selected prior; each of four positive cells
    gives up the same amount. All cells still round to the published values.
    Importance conditionals for Christian/unaffiliated adults seed the joint;
    unreported minority conditionals start from the whole-sample marginal.
    Iterative proportional fitting reconciles rounded, incomplete tables.
    """
    z = rounded_zero_percent
    if isinstance(z, bool) or not isinstance(z, (int, float)) or not math.isfinite(z) or not 0 <= z < .5:
        raise ValueError("rounded_zero_percent must lie in [0,0.5)")
    raw = evidence["affiliation_percent"]
    affiliation = _normalize({k: z if v == 0 else v-z for k, v in raw.items()})
    importance = _normalize(dict(zip(evidence["importance_states"], evidence["importance_percent"])))
    joint = {}
    for aff, pa in affiliation.items():
        shape = evidence["importance_conditionals_percent"].get(aff, evidence["importance_percent"])
        conditional = _normalize(dict(zip(importance, shape)))
        joint[aff] = {imp: pa*p for imp, p in conditional.items()}
    for _ in range(10000):
        for imp, target in importance.items():
            actual = sum(row[imp] for row in joint.values())
            for row in joint.values():
                row[imp] *= target/actual
        for aff, target in affiliation.items():
            actual = sum(joint[aff].values())
            if target:
                joint[aff] = {k: v*target/actual for k, v in joint[aff].items()}
        if max(abs(sum(row[k] for row in joint.values())-p) for k, p in importance.items()) < 1e-12:
            break
    else:
        raise ValueError("Religion joint fitting did not converge")
    return affiliation, importance, joint


class LifeHistorySampler:
    def __init__(self, root=ROOT, population_year=2025, rounded_zero_percent=.25,
                 allow_scope_transport=True, positive_parity_tilt_years=8.0):
        """Scope transport is explicitly modeled, and can be disabled.

        With transport enabled: childlessness can extend to foreign-born and
        out-of-anchor ages; adult childhood loss can extend beyond observed
        birth cohorts. These are sensitivity priors, not measured subgroup rates.
        The supplied RNG controls all draws; no input record is mutated.
        """
        self.root = Path(root)
        if isinstance(population_year, bool) or not isinstance(population_year, int) or not 1900 <= population_year <= 2200:
            raise ValueError("Invalid population_year")
        if not isinstance(allow_scope_transport, bool):
            raise ValueError("allow_scope_transport must be boolean")
        if isinstance(positive_parity_tilt_years, bool) or not isinstance(positive_parity_tilt_years, (int, float)) or not math.isfinite(positive_parity_tilt_years) or positive_parity_tilt_years <= 0:
            raise ValueError("positive_parity_tilt_years must be positive and finite")
        self.population_year = population_year
        self.allow_scope_transport = allow_scope_transport
        self.parity_tilt_years = float(positive_parity_tilt_years)
        self.rounded_zero_percent = rounded_zero_percent
        self.evidence = json.loads((self.root/EVIDENCE_FILE).read_text())
        self.sources = {s["id"]: copy.deepcopy(s) for s in self.evidence["sources"]}
        self.input_hashes = {EVIDENCE_FILE: hashlib.sha256((self.root/EVIDENCE_FILE).read_bytes()).hexdigest()}
        for receipt in self.evidence.get("cache_receipts", []):
            digest = hashlib.sha256((self.root/receipt["file"]).read_bytes()).hexdigest()
            if digest != receipt["sha256"]:
                raise ValueError("Source query/receipt cache hash mismatch")
            self.input_hashes[receipt["file"]] = digest
        for source in self.sources.values():
            if not source.get("url", "").startswith("https://"):
                raise ValueError("Missing source URL")
            if source.get("local_file"):
                path = self.root/source["local_file"]
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if source.get("sha256") and source["sha256"] != digest:
                    raise ValueError("Source cache hash mismatch: "+source["id"])
                self.input_hashes[source["local_file"]] = digest
            for receipt in source.get("related_files", []):
                relative = "research/rich_personas/identity/raw/activation/"+receipt["file"]
                digest = hashlib.sha256((self.root/relative).read_bytes()).hexdigest()
                if digest != receipt["sha256"]:
                    raise ValueError("Related source cache hash mismatch")
                self.input_hashes[relative] = digest
        self.affiliation_probabilities, self.importance_probabilities, self.religion_joint = religion_joint(
            self.evidence["religion"], rounded_zero_percent)
        # Fail rather than accidentally subtracting both-parent deaths twice.
        for sexcells in self.evidence["parent_loss_stock"]["cells"].values():
            for cell in sexcells.values():
                c = cell["counts"]
                if all(v is not None for v in c.values()) and c["any"] != c["mother_only"]+c["father_only"]+c["both"]:
                    raise ValueError("Parental-loss source count partition no longer holds")

    def _assignment(self, ident, label, labels, probabilities, rng, source_ids, notes,
                    conditioning=None, origin="model_prior_assignment", **extra):
        probabilities = _normalize(probabilities)
        value, draw = _draw(probabilities, rng)
        periods = {sid: self.sources[sid].get("reference_year", self.sources[sid].get("year")) for sid in source_ids}
        return {"id": ident, "label_sv": label, "value": value, "value_sv": labels[value],
                "origin": origin, "source_ids": source_ids, "unit": "person",
                "reference_period": "; ".join(str(v) for v in periods.values()),
                "source_reference_periods": periods,
                "distribution": {"states": list(probabilities), "probabilities": probabilities},
                "draw": draw, "notes": notes, "conditioning": conditioning or {},
                "editable": sum(v > 0 for v in probabilities.values()) > 1, **extra}

    def _parent_loss(self, base, rng, existing):
        age = base["age"]
        if age <= 21:
            ident = "parental_loss_by_current_age"
            if ident in existing:
                return None, None
            band = next(b for b in ("0-5", "6-12", "13-17", "18-21") if int(b.split("-")[0]) <= age <= int(b.split("-")[1]))
            sex = self.evidence["parent_loss_stock"]["registered_sex_codes"].get(base.get("sex"), "5+6")
            cell = self.evidence["parent_loss_stock"]["cells"][sex][band]
            counts = cell["counts"]
            notes = ["Current-age lifetime-to-date stock in an age band, not annual risk. No cause, exact date, trauma, or present impairment is inferred.",
                     "The measured mother/father count columns form an exclusive partition with both-parent loss; both is not subtracted twice."]
            partition_sex = sex
            if any(v is None for v in counts.values()):
                counts = self.evidence["parent_loss_stock"]["cells"]["5+6"][band]["counts"]
                partition_sex = "5+6"
                notes.append("Suppressed girl0–5 both-parent cell: pooled-sex conditional partition used as model fallback; null was not treated as zero.")
            p = cell["any_per1000"]/1000
            probabilities = {"none": 1-p, **{k: p*counts[k]/counts["any"] for k in ("mother_only", "father_only", "both")}}
            return self._assignment(ident, "Föräldraförlust under livet hittills", LOSS_LABELS, probabilities, rng,
                                    ["scb_parent_loss_stock_2025"], notes,
                                    {"age_band": band, "registered_sex_code": sex, "partition_sex_code": partition_sex},
                                    origin="empirical_assignment" if sex == partition_sex else "model_prior_assignment",
                                    event_age_window=[0, age], source_any_probability=p), None
        ident = "parental_loss_by_age18"
        if ident in existing:
            return None, None
        birth_year = base.get("birth_year", self.population_year-age)
        if isinstance(birth_year, bool) or not isinstance(birth_year, int):
            raise ValueError("birth_year must be an integer")
        cohorts = self.evidence["adult_parent_loss"]["mother_father_alive_percent_at_age18"]
        outside = not _sweden_born(base) or not min(map(int, cohorts)) <= birth_year <= max(map(int, cohorts))
        if outside and not self.allow_scope_transport:
            return None, {"id": ident, "reason": "Outside Sweden-born1975–2005 cohort scope; explicit scope transport disabled, not a negative history."}
        cohort = min(cohorts, key=lambda y: abs(int(y)-birth_year))
        pm, pf = (1-v/100 for v in cohorts[cohort])
        probabilities = {"none": (1-pm)*(1-pf), "mother_only": pm*(1-pf), "father_only": (1-pm)*pf, "both": pm*pf}
        notes = ["Historical Sweden-born cohort mother/father survival marginals at age18; nearest birth-cohort assignment and independent-parent joint are explicit model assumptions.",
                 "Displayed whole-percent survival is rounded; mother loss1% denotes approximately0.5–1.5%, not an exact rate.",
                 "This concerns loss by age18 only. A none state permits later adult bereavement. It does not say both parents are alive now.",
                 "No cause or current trauma follows from bereavement. Event timing within0–18 may be fictional elaboration."]
        if outside:
            notes.append("OUTSIDE OBSERVED SCOPE: transported to an older/younger or foreign-born cohort as a sensitivity prior. Historical and migration differences are not estimated; do not report as measured subgroup prevalence.")
        return self._assignment(ident, "Föräldraförlust vid eller före18 års ålder", LOSS_LABELS, probabilities, rng,
                                ["scb_four_cohorts"], notes,
                                {"birth_year": birth_year, "source_birth_cohort": int(cohort), "scope_transport": outside,
                                 "joint_model": "independent_parent_loss_marginals"}, event_age_window=[0, 18]), None

    def _zero_probability(self, age, sex):
        rows = self.evidence["childlessness"]["age_rows"]
        column = 0 if sex == "Kvinna" else 1
        anchors = sorted(map(int, rows))
        if age in anchors:
            return rows[str(age)][column]/100, "exact_age_anchor"
        if age > anchors[-1]:
            return rows[str(anchors[-1])][column]/100, "age50_carried_forward_as_model_prior"
        if age < anchors[0]:
            # Extrapolate the observed25–30 log-odds slope. This is a declared
            # model, not a claimed18–24 fertility observation.
            p25, p30 = rows["25"][column]/100, rows["30"][column]/100
            logit = lambda p: math.log(p/(1-p))
            x = logit(p25)+(age-25)*(logit(p30)-logit(p25))/5
            return 1/(1+math.exp(-x)), "age18_to24_logit_extrapolation_from25_30"
        lower = max(a for a in anchors if a < age)
        upper = min(a for a in anchors if a > age)
        p = rows[str(lower)][column]+(age-lower)/(upper-lower)*(rows[str(upper)][column]-rows[str(lower)][column])
        return p/100, "linear_interpolation_between_age_anchors"

    def _parity(self, base, rng, existing):
        ident = "registered_own_child_count_group"
        if ident in existing:
            return None, None
        age, sex = base["age"], base.get("sex")
        if age < 18 or sex not in {"Man", "Kvinna"}:
            return None, {"id": ident, "reason": "No reviewed own-child parity model under18 or without a supported registered-sex stratum; not evidence of childlessness."}
        prior = existing.get("childlessness_by_age")
        if prior and prior["value"] not in {"yes", "no"}:
            raise ValueError("Unknown existing childlessness state")
        outside = not _sweden_born(base) or not 25 <= age <= 50
        if outside and not self.allow_scope_transport and not prior:
            return None, {"id": ident, "reason": "Own-child anchor requires Sweden-born25–50 or explicit scope transport; household child counts are not a replacement."}
        notes = ["Own registered-child count to date, not children living in the household, not children currently alive, and not completed lifetime fertility.",
                 "Positive parity is shaped by Sweden-born historical cohorts at43; rounded cells are normalized. Younger ages use a declared exponential tilt toward lower positive counts.",
                 "Four_or_more remains an open group. Any exact count, child ages, residence and contact are modeled narrative details subject to compatibility.",
                 "The parity chart concerns registry childbearing; its adoption coverage is not fully resolved. Stepchildren and wider social parenthood must not be silently counted as own registered births."]
        if prior:
            p0 = 1.0 if prior["value"] == "yes" else 0.0
            method = "conditioned_on_existing_childlessness"
            notes.append("Existing childlessness_by_age draw and its reference period are preserved; no replacement by the2025 marginal.")
        else:
            p0, method = self._zero_probability(age, sex)
        if outside:
            notes.append("OUTSIDE CURRENT ANCHOR SCOPE: Sweden-born childlessness is transported to a foreign-born or18–24/51+ person as an explicit model prior, not an observed subgroup rate.")
        background = base.get("background", "")
        parent_group = {
            "inrikes född med två inrikes födda föräldrar": "both_sweden",
            "inrikes född med en inrikes och en utrikes född förälder": "one_foreign",
            "inrikes född med två utrikes födda föräldrar": "both_foreign",
        }.get(background)
        source_rows = self.evidence["own_child_parity"]["rows"]["1975"][sex]
        if parent_group:
            shape = source_rows[parent_group][1:]
        else:
            shape = [sum(row[i] for row in source_rows.values())/len(source_rows) for i in range(1, 5)]
            notes.append("Unidentified source parent-origin stratum: equal mixture of the three Sweden-born parent-origin shapes is a model baseline; no parental birthplace is inferred.")
        tilt = max(0, 43-age)/self.parity_tilt_years
        positive = _normalize({k: w*math.exp(-tilt*j) for j, (k, w) in enumerate(zip(list(PARITY_LABELS)[1:], shape))})
        probabilities = {"zero": p0, **{k: (1-p0)*v for k, v in positive.items()}}
        source_ids = ["scb_parity_age43_2020", "scb_childlessness_2025"]
        if prior:
            source_ids = ["scb_parity_age43_2020"]
        context = {"registered_sex": sex, "age": age, "zero_probability_method": method,
                   "source_parent_origin_group": parent_group or "modeled_equal_mixture",
                   "positive_parity_tilt": tilt, "tilt_years": self.parity_tilt_years,
                   "scope_transport": outside}
        if prior:
            context["preserved_childlessness"] = {"value": prior["value"], "source_ids": prior.get("source_ids", []),
                                                 "reference_period": prior.get("reference_period")}
        if "household_resident_child_count_group" in existing:
            context["resident_children_context"] = existing["household_resident_child_count_group"]["value"]
            context["household_position_context"] = existing.get("household_person_position", {}).get("value")
            notes.append("Household resident-child count is compatibility context only: it may include the focal person, stepchildren or adult children. It did not supply the parity probability or force parenthood.")
        return self._assignment(ident, "Antal registrerade egna barn hittills", PARITY_LABELS, probabilities, rng,
                                source_ids, notes, context, source_zero_probability=p0), None

    def _religion(self, base, rng, existing):
        ids = ("personal_religious_affiliation", "religion_personal_importance")
        if base["age"] < 18:
            return [], [{"id": k, "reason": "Pew Swedish-language adult18+ survey does not anchor a child's personal religion."} for k in ids if k not in existing]
        notes = ["Pew2024 Swedish-language telephone adult sample, n1017; full-sample MoE4 points, minority cells substantially less precise. Not a precise all-language national census.",
                 "Affiliation is personal self-description, distinct from church membership, belief, prayer and attendance. Unaffiliated does not mean atheist.",
                 "Rounded-zero faith cells use an explicit prior in[0,0.5)percent; the default midpoint0.25% is not an observed prevalence.",
                 "Rounding bounds concern displayed survey estimates, not population confidence intervals. Minority sampling error and language undercoverage are much larger.",
                 "Importance7/14/30/49/1 totals101 and is normalized; Christian/unaffiliated conditionals seed a raked joint. Minority-faith conditional importance is unobserved and modeled.",
                 "Existing belief, prayer, attendance and church-membership assignments are retained. Their joint relation to this survey is not measured; unusual combinations may remain or receive a logged narrative plausibility edit. No religion is inferred from a name, neighbourhood, or ethnicity."]
        context = {"minimum_age": 18, "language_frame": "Swedish telephone interview",
                   "rounded_zero_percent_model_prior": self.rounded_zero_percent,
                   "unmodified_religious_context": {k: existing[k]["value"] for k in RELIGION_CONTEXT_IDS if k in existing}}
        result = []
        aff = existing.get(ids[0], {}).get("value")
        imp = existing.get(ids[1], {}).get("value")
        if aff is not None and aff not in self.affiliation_probabilities:
            raise ValueError("Unknown existing religious-affiliation state")
        if imp is not None and imp not in self.importance_probabilities:
            raise ValueError("Unknown existing religious-importance state")
        if aff is None:
            probabilities = self.affiliation_probabilities if imp is None else _normalize({a: row[imp] for a, row in self.religion_joint.items()})
            row = self._assignment(ids[0], "Egen religiös tillhörighet", AFFILIATION_LABELS, probabilities, rng,
                                   ["pew_sweden_religion_2024"], notes, context)
            aff = row["value"]
            result.append(row)
        if imp is None:
            row_weights = self.religion_joint[aff]
            # A preserved rare affiliation may have zero mass in the z=0
            # sensitivity. Retain it and use a disclosed whole-sample prior.
            fallback = sum(row_weights.values()) == 0
            probabilities = self.importance_probabilities if fallback else _normalize(row_weights)
            importance_context = {**context, "personal_affiliation": aff,
                                  "conditional_model": "raked_affiliation_importance_joint"}
            if fallback:
                importance_context["conditional_model"] = "whole_sample_prior_for_preserved_zero_weight_affiliation"
            result.append(self._assignment(ids[1], "Religionens betydelse i det egna livet", IMPORTANCE_LABELS,
                                           probabilities, rng, ["pew_sweden_religion_2024"], notes,
                                           importance_context))
        return result, []

    def sample(self, base, rng, assignments=()):
        """Return only enrichment assignments, plus unavailable and provenance.

        Existing IDs are preserved, including this module's own IDs on a second
        call. Source/household inputs are never rewritten. Pass the entire prior
        assignment list so existing childlessness and religious context survive.
        """
        age = base.get("age")
        if isinstance(age, bool) or not isinstance(age, int) or age < 0:
            raise ValueError("age must be a nonnegative integer")
        ids = [a["id"] for a in assignments]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate input assignment IDs")
        existing = {a["id"]: a for a in assignments}
        result = {"assignments": [], "unavailable": [],
                  "preserved_assignment_ids": [k for k in (*NEW_IDS, "childlessness_by_age", *RELIGION_CONTEXT_IDS) if k in existing],
                  "assumptions": [], "adapter_version": VERSION}
        for method in (self._parent_loss, self._parity):
            row, gap = method(base, rng, existing)
            if row:
                result["assignments"].append(row)
            if gap:
                result["unavailable"].append(gap)
        rows, gaps = self._religion(base, rng, existing)
        result["assignments"].extend(rows)
        result["unavailable"].extend(gaps)
        result["assumptions"] = list(dict.fromkeys(n for a in result["assignments"] for n in a["notes"]))
        errors = validate_life_history_constraints([*assignments, *result["assignments"]])
        if errors:
            raise ValueError("; ".join(errors))
        return result


def validate_life_history_constraints(assignments):
    """Semantic contradictions only; unusual religious lives are not invalid.

    Existing childlessness and parity must agree. Household residents do not
    impose a parity lower bound: they may be the focal person or stepchildren.
    This helper is suitable for checking proposed editor patches as a whole.
    """
    by_id = {a["id"]: a for a in assignments}
    errors = []
    if len(by_id) != len(assignments):
        errors.append("Duplicate assignment IDs in life-history validation")
    for ident, labels in (("parental_loss_by_current_age", LOSS_LABELS), ("parental_loss_by_age18", LOSS_LABELS),
                          ("registered_own_child_count_group", PARITY_LABELS),
                          ("personal_religious_affiliation", AFFILIATION_LABELS),
                          ("religion_personal_importance", IMPORTANCE_LABELS)):
        if ident in by_id and by_id[ident].get("value") not in labels:
            errors.append("Unknown life-history state for "+ident)
    if "parental_loss_by_current_age" in by_id and "parental_loss_by_age18" in by_id:
        # The adapter uses one age-appropriate history. No unmeasured temporal
        # relationship should be created by appending the other later.
        errors.append("Current-age and adult age18 parental-loss adapters must not both be assigned")
    if "registered_own_child_count_group" in by_id and "childlessness_by_age" in by_id:
        zero = by_id["registered_own_child_count_group"]["value"] == "zero"
        childless = by_id["childlessness_by_age"]["value"]
        if childless not in {"yes", "no"} or zero != (childless == "yes"):
            errors.append("Own registered-child parity conflicts with the preserved childlessness assignment")
    for ident in ("parental_loss_by_current_age", "parental_loss_by_age18"):
        if ident in by_id:
            window = by_id[ident].get("event_age_window")
            if window is not None and (len(window) != 2 or window[0] != 0 or window[1] < 0 or
                                       (ident == "parental_loss_by_age18" and window[1] != 18)):
                errors.append("Invalid parental-loss event-age window")
    return errors
