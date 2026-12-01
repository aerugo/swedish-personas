"""Experimental moment-calibrated occupation/education personality sampler.

Not enabled by any production recipe. Calibration is relative to the explicitly
supplied target mixture, not automatically to a future generated population.
All computations use PIAAC's source order (including emotional stability);
neuroticism reversal happens only when returning the five modeled T scores.
"""
import hashlib
import json
import math
import random
from pathlib import Path

import rich_personality as broad

VERSION = "rich-personality-joint-research-0.1"
HERE = Path(__file__).resolve().parents[1] / "research/rich_personas/personality"
FIT = HERE / "piaac_common_education_fit_2026-11-29.json"
FIT_SHA = "62722dcd2b9adefbb1867e8ac1ec55af219fb07943f39b7a41442f7c214bec33"
CROSSWALK = HERE / "ssyk_piaac_crosswalk_audit_2026-11-29.json"
CROSSWALK_SHA = "3ee1fa93b325d2d11f71aabd1b6c72b2b84fbac04ce49fca94a97f1875ad24c3"
SCB_EDUCATION = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 1, "6": 2, "7": 2}
FEATURES = (["intercept"] + [f"age_sex_{a}_{s}" for a in range(1, 6) for s in (1, 2)][1:]
            + ["education_common_1", "education_common_2"] + [f"occupation_{o}" for o in (2, 3, 4)])


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def read_frozen(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Frozen joint personality input changed: {path.name}")
    return json.loads(raw)


def parameter_draw(fit, seed=None):
    """One correlated parameter draw per population, not one per person."""
    beta = [list(row) for row in fit["coefficients"]]
    if (fit["features"] != FEATURES or tuple(fit["traits"]) != broad.SOURCE_TRAITS
            or len(beta) != len(FEATURES) or any(len(r) != 5 for r in beta)
            or any(not math.isfinite(v) for r in beta for v in r)):
        raise ValueError("Unsupported joint coefficient schema")
    if seed is None:
        return beta
    replicas = fit["replicate_coefficients"]
    if (len(replicas) != 80 or any(len(b) != len(beta) or any(len(r) != 5 for r in b) for b in replicas)
            or any(not math.isfinite(v) for b in replicas for r in b for v in r)):
        raise ValueError("Incomplete BRR coefficient draws")
    if fit["variance_method"] != {"method": "Fay BRR", "replicates": 80, "fay": .3, "factor": 1 / (80 * .7**2)}:
        raise ValueError("Unexpected BRR variance convention")
    rng = random.Random(f"joint-personality-parameters:{seed}")
    weights = [rng.gauss(0, 1) * math.sqrt(fit["variance_method"]["factor"]) for _ in replicas]
    return [[beta[i][t] + sum(w * (replica[i][t] - beta[i][t]) for w, replica in zip(weights, replicas))
             for t in range(5)] for i in range(len(beta))]


def contrast(beta, education, occupation):
    if type(education) is not int or education not in (0, 1, 2) or type(occupation) is not int or occupation not in (1, 2, 3, 4):
        raise ValueError("Invalid common education or occupation group")
    indices = ([] if education == 0 else [FEATURES.index(f"education_common_{education}")])
    indices += ([] if occupation == 1 else [FEATURES.index(f"occupation_{occupation}")])
    return [sum(beta[i][t] for i in indices) for t in range(5)]


def calibrate_cell(moment, groups, beta, strength):
    """Decompose total covariance into between-group and residual covariance."""
    if type(strength) not in (float, int) or not math.isfinite(strength) or not 0 <= strength <= 1:
        raise ValueError("Relationship strength must be explicit and within [0,1]")
    if not groups or any(not math.isfinite(w) or w <= 0 for w in groups.values()):
        raise ValueError("Target groups require positive finite weights")
    total = sum(groups.values())
    if not math.isfinite(total):
        raise ValueError("Target weight overflow")
    raw = {}
    for key in groups:
        e, o = map(int, key.split(":"))
        if key != f"{e}:{o}":
            raise ValueError("Noncanonical target group")
        raw[key] = contrast(beta, e, o)
    center = [sum(groups[k] * raw[k][t] for k in groups) / total for t in range(5)]
    offsets = {f"{e}:{o}": [strength * (v - center[t]) for t, v in enumerate(contrast(beta, e, o))]
               for e in range(3) for o in range(1, 5)}
    if any(not math.isfinite(v) for row in offsets.values() for v in row):
        raise ValueError("Non-finite group contrast")
    between = [[sum(groups[k] * offsets[k][i] * offsets[k][j] for k in groups) / total
                for j in range(5)] for i in range(5)]
    covariance = moment["covariance"]
    if (len(covariance) != 5 or any(len(r) != 5 for r in covariance)
            or len(moment["mean"]) != 5
            or any(not math.isfinite(v) for r in covariance for v in r)
            or any(not math.isfinite(v) for v in moment["mean"])
            or any(abs(covariance[i][j] - covariance[j][i]) > 1e-9 for i in range(5) for j in range(5))):
        raise ValueError("Invalid target moments")
    residual = [[covariance[i][j] - between[i][j] for j in range(5)] for i in range(5)]
    if any(not math.isfinite(v) for row in residual for v in row):
        raise ValueError("Residual covariance overflow")
    lower = broad.cholesky(residual)  # Fail visibly; no hidden rescaling.
    return {"target_weight": total, "group_weights": dict(groups), "center": center,
            "offsets": offsets, "between_covariance": between,
            "residual_covariance": residual, "residual_cholesky": lower,
            "target_mean": list(moment["mean"]), "target_covariance": covariance}


class JointPersonalitySampler:
    def __init__(self, target_weights, *, strength, parameter_seed=None, target_scope,
                 fit=None, crosswalk=None, moments=None):
        if not target_scope:
            raise ValueError("Name the calibration target population")
        self.fit = read_frozen(FIT, FIT_SHA) if fit is None else fit
        if self.fit.get("version") != "piaac-occupation-common-education-0.1":
            raise ValueError("Unsupported joint fit")
        key = read_frozen(CROSSWALK, CROSSWALK_SHA) if crosswalk is None else crosswalk
        self.mapping = key["mapping"]
        self.moments = broad.load_model() if moments is None else moments
        if set(target_weights) - set(self.moments["cells"]):
            raise ValueError("Unknown target age/sex cell")
        self.beta = parameter_draw(self.fit, parameter_seed)
        self.strength, self.parameter_seed = strength, parameter_seed
        self.cells = {k: calibrate_cell(self.moments["cells"][k], groups, self.beta, strength)
                      for k, groups in target_weights.items()}
        if not self.cells:
            raise ValueError("Empty target mixture")
        self.receipt = {"version": VERSION, "active_production_recipe": False,
            "fit_sha256": digest(self.fit), "crosswalk_sha256": digest(key),
            "moments_sha256": digest(self.moments), "strength": strength,
            "parameter_seed": parameter_seed, "coefficient_sha256": digest(self.beta),
            "target_weights_sha256": digest(target_weights), "target_scope": target_scope,
            "calibration_sha256": digest(self.cells),
            "calibration": "Preserves first two latent moments only under the supplied eligible-employee mixture.",
            "interpretation": "Modeled association, not causation. No employment/non-employment contrast. Not Swedish BFAS norms."}

    def resolve(self, base):
        if type(base.get("age")) is not int or not 16 <= base["age"] <= 64:
            return None, "outside_16_64_adapter_scope"
        if base.get("employment_status") != "anställd":
            return None, "not_current_employee"
        sex = {"Man": 1, "Kvinna": 2}.get(base.get("sex"))
        if sex is None:
            return None, "unsupported_reported_sex_proxy"
        cell = f"{broad.age_cell(base['age'])[0]}:{sex}"
        if cell not in self.cells:
            return None, "no_target_cell"
        occupation = self.mapping.get(base.get("occupation_code"))
        if occupation is None:
            return None, "occupation_unmapped"
        if occupation["status"] != "unique_coarse_group":
            return None, occupation["status"]
        candidates = occupation["possible_piaac_groups"]
        if len(candidates) != 1 or candidates[0] not in (1, 2, 3, 4):
            raise ValueError("Corrupt unique occupation mapping")
        education = [a["value"] for a in base.get("grounded_dossier", {}).get("assignments", []) if a["attribute"] == "education"]
        if len(education) != 1 or education[0] not in SCB_EDUCATION:
            return None, "education_unknown_or_nonunique"
        return (cell, f"{SCB_EDUCATION[education[0]]}:{candidates[0]}"), None

    def latent(self, cell, group, seed, uuid):
        """Unrounded source-order draw for diagnostics; callers must resolve scope."""
        calibration = self.cells[cell]
        rng = random.Random(f"rich-personality:{seed}:{uuid}")
        normal = [rng.gauss(0, 1) for _ in range(5)]
        return [calibration["target_mean"][t] + calibration["offsets"][group][t]
                + sum(calibration["residual_cholesky"][t][j] * normal[j] for j in range(t + 1))
                for t in range(5)]

    def sample(self, base, seed):
        original = broad.sample(base, seed, self.moments)
        if original is None:
            return None
        resolved, reason = self.resolve(base)
        # Exact fallback includes original metadata and randomness.
        if resolved is None or self.strength == 0:
            return original
        cell, group = resolved
        values = self.latent(cell, group, seed, base["uuid"])
        values[4] *= -1
        scores = {name: round(max(20, min(80, 50 + 10 * v))) for name, v in zip(broad.TRAITS, values)}
        return {**original, "version": VERSION, "scores": scores,
                "model": "PIAAC education/occupation contrasts; target-mixture moment calibration; normal individual residuals",
                "joint_relationship": {**self.receipt, "cell": cell, "common_education_occupation": group,
                    "relationship_origin": "Swedish source association plus explicit calibration/transport assumptions"}}
