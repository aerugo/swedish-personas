"""Research-only Bayes coupling of fixed history and occupational personality.

No generation recipe or exporter activates this module. The caller must provide
a versioned measurement mapping and declared effect; no foreign coefficient or
history prevalence is silently selected here. Gaussian measurement/transport
assumptions require separate evidence from numerical calibration.
"""
import copy
import math
import random

from rich_crime_history import PARENT, FRAUD
from rich_personality import TRAITS
from rich_personality_joint import digest

VERSION = "rich-personality-history-research-0.1"

# Positive half of 32-point Gauss-Hermite nodes/weights for a standard normal.
# Generated using hermgauss(32), x*sqrt(2), w/sqrt(pi). No runtime numpy needed.
QUADRATURE = (
    (0.27554641923027584, 0.21170556988047937),
    (0.82728490377976516, 0.15653899375759844),
    (1.3809801992721444, 0.085344808272080644),
    (1.9380049059257174, 0.034109847726092081),
    (2.4998404151873954, 0.0099034617023205894),
    (3.0681351690131216, 0.0020620510513078829),
    (3.6447812498808334, 0.00030255702581706242),
    (4.2320211099954097, 3.0559803060896336e-05),
    (4.8326046132444889, 2.0596221039534347e-06),
    (5.4500332736234292, 8.8812907131058956e-08),
    (6.0889643090769878, 2.3125184120742302e-09),
    (6.7559308305407049, 3.3475012398012279e-11),
    (7.4607557541215197, 2.3780648557777899e-13),
    (8.2197287653822464, 6.7552902236701258e-16),
    (9.0643992107024065, 5.2084495919608411e-19),
    (10.077422674229465, 4.1246074890182794e-23),
)


def finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(label + " must be a finite number")
    return float(value)


def logistic(x):
    if x >= 0:
        return 1 / (1 + math.exp(-x))
    exp_x = math.exp(x)
    return exp_x / (1 + exp_x)


def logistic_normal(mean, variance):
    """E[logistic(N(mean,variance))] in the explicitly tested variance range."""
    mean, variance = finite(mean, "mean"), finite(variance, "variance")
    if not 0 <= variance <= 1:
        raise ValueError("Logit variance outside validated quadrature range [0,1]")
    if variance == 0:
        return logistic(mean)
    sd = math.sqrt(variance)
    return sum(w * (logistic(mean + sd*x) + logistic(mean - sd*x)) for x, w in QUADRATURE)


def calibrate_intercept(target, predictor_mean, predictor_variance, beta):
    target = finite(target, "target probability")
    mean, variance, beta = (finite(x, name) for x, name in
                            [(predictor_mean, "predictor mean"),
                             (predictor_variance, "predictor variance"), (beta, "beta")])
    if not 0 <= target <= 1 or variance < 0:
        raise ValueError("Invalid target probability or predictor variance")
    if target in (0, 1):
        return None  # Structural target, never an infinite JSON number.
    v = beta * beta * variance
    logistic_normal(0, v)  # Validate even in the zero-mean symmetry case.
    center = math.log(target) - math.log1p(-target) - beta*mean
    lo, hi = center - 20, center + 20
    if not logistic_normal(lo+beta*mean, v) < target < logistic_normal(hi+beta*mean, v):
        raise ValueError("Calibration failed to bracket the target")
    for _ in range(100):
        mid = (lo+hi)/2
        value = logistic_normal(mid+beta*mean, v)
        if value < target:
            lo = mid
        else:
            hi = mid
        if hi-lo < 1e-12:
            break
    alpha = (lo+hi)/2
    if abs(logistic_normal(alpha+beta*mean, v)-target) > 1e-10:
        raise ValueError("History marginal calibration failed")
    return alpha


def group_moments(joint, resolved):
    """Use the exact q0 Gaussian from the occupation sampler; reverse EMOS."""
    cell, group = resolved
    c = joint.cells[cell]
    signs = (1, 1, 1, 1, -1)
    mean = [signs[i]*(c["target_mean"][i]+c["offsets"][group][i]) for i in range(5)]
    covariance = [[signs[i]*signs[j]*c["residual_covariance"][i][j]
                   for j in range(5)] for i in range(5)]
    lower = [[signs[i]*c["residual_cholesky"][i][j] for j in range(5)] for i in range(5)]
    return mean, covariance, lower


class CalibratedHistoryLink:
    """One calibrated binary likelihood; accepts only explicitly declared inputs."""
    def __init__(self, target, mean, covariance, mapping, beta):
        if tuple(mapping.get("domain_order", ())) != TRAITS:
            raise ValueError("Measurement mapping must use the five named Big Five domains")
        if not mapping.get("assumptions") or not mapping.get("source_id"):
            raise ValueError("Measurement source and assumptions must be explicit")
        self.loading = [finite(v, "mapping loading") for v in mapping["loading"]]
        if len(self.loading) != 5 or len(mean) != 5 or len(covariance) != 5 or any(len(r) != 5 for r in covariance):
            raise ValueError("Expected five-domain conditional model")
        self.residual = finite(mapping["residual_variance"], "mapping residual variance")
        if self.residual < 0:
            raise ValueError("Negative measurement residual variance")
        # Check supplied q0 covariance rather than hiding an inconsistent model.
        from rich_personality_aspects import cholesky
        if any(abs(covariance[i][j]-covariance[j][i]) > 1e-10 for i in range(5) for j in range(5)):
            raise ValueError("Asymmetric domain covariance")
        cholesky(covariance)
        self.beta = finite(beta, "beta")
        self.target = finite(target, "target probability")
        self.z_mean = sum(a*finite(b, "domain mean") for a, b in zip(self.loading, mean))
        self.z_variance = self.residual + sum(self.loading[i]*self.loading[j]*finite(covariance[i][j], "covariance") for i in range(5) for j in range(5))
        self.alpha = calibrate_intercept(self.target, self.z_mean, self.z_variance, self.beta)
        self.mapping_sha256 = digest(mapping)

    def probability(self, domains):
        if len(domains) != 5:
            raise ValueError("Expected five domain scores")
        d = [finite(v, "domain score") for v in domains]
        if self.target in (0, 1) or self.beta == 0:
            return self.target
        mean = self.alpha + self.beta*sum(a*b for a, b in zip(self.loading, d))
        return logistic_normal(mean, self.beta*self.beta*self.residual)

    def receipt(self):
        return {"target_probability": self.target, "alpha": self.alpha, "beta": self.beta,
                "mapping_sha256": self.mapping_sha256, "z_mean_in_group": self.z_mean,
                "z_variance_in_group": self.z_variance,
                "expected_probability": self.target if self.alpha is None else
                    logistic_normal(self.alpha+self.beta*self.z_mean, self.beta*self.beta*self.z_variance)}


class HistoryPersonalitySampler:
    def __init__(self, joint, mapping, *, coefficient, strength, effect_source,
                 assumptions, max_proposals=10000):
        if not assumptions or not effect_source:
            raise ValueError("Effect source and transport assumptions are required")
        self.joint, self.mapping = joint, copy.deepcopy(mapping)
        self.coefficient = finite(coefficient, "coefficient")
        self.strength = finite(strength, "strength")
        if not 0 <= self.strength <= 1:
            raise ValueError("Research strength must lie in [0,1]")
        if type(max_proposals) is not int or max_proposals < 1:
            raise ValueError("max_proposals must be a positive integer")
        self.max_proposals = max_proposals
        self.links = {}
        self.receipt = {"version": VERSION, "production_active": False,
                        "effect_source": effect_source, "coefficient": self.coefficient,
                        "strength": self.strength, "mapping_sha256": digest(self.mapping),
                        "mapping_source": mapping["source_id"],
                        "assumptions": list(assumptions) + list(mapping["assumptions"]),
                        "occupation_model_sha256": digest(joint.receipt)}

    def sample(self, base, seed, history_bundle):
        original = self.joint.sample(base, seed)
        fixed_hash = digest({"base": base, "history": history_bundle})
        resolved, reason = self.joint.resolve(base)

        def fallback(why):
            return {"profile": original, "receipt": {"status": "baseline_fallback", "reason": why,
                    "fixed_record_sha256": fixed_hash, "version": VERSION}}

        if not 20 <= base["age"] <= 64:
            return fallback("outside_20_64_research_scope")
        if resolved is None:
            return fallback(reason)
        assignments = history_bundle.get("assignments", [])
        items = [x for x in assignments if x.get("id") in (PARENT, FRAUD)]
        if not items:
            return fallback("no_history_bundle")
        if len(items) != 2 or {x["id"] for x in items} != {PARENT, FRAUD}:
            raise ValueError("Incomplete or duplicated history bundle")
        by_id = {x["id"]: x for x in items}
        parent, fraud = by_id[PARENT], by_id[FRAUD]
        if parent["value"] not in ("yes", "no") or fraud["value"] not in ("yes", "no"):
            raise ValueError("History must be yes/no")
        if fraud["value"] == "yes" and parent["value"] != "yes":
            raise ValueError("Fraud must remain a subset of parent history")
        p = finite(parent["distribution"]["target_probabilities"]["yes"], "history target")
        observed = parent["value"] == "yes"
        if not 0 <= p <= 1 or (p == 0 and observed) or (p == 1 and not observed):
            raise ValueError("History and target probability are inconsistent")
        if self.strength == 0 or self.coefficient == 0 or p in (0, 1):
            return {"profile": original, "receipt": {**self.receipt, "status": "unchanged_independent",
                    "target_probability": p, "fixed_record_sha256": fixed_hash, "proposals": 0}}
        mean, covariance, lower = group_moments(self.joint, resolved)
        key = (resolved, p)
        if key not in self.links:
            self.links[key] = CalibratedHistoryLink(p, mean, covariance, self.mapping,
                                                  self.strength*self.coefficient)
        link = self.links[key]
        # The first proposal is exactly the original unrounded q0 draw. The
        # acceptance RNG cannot perturb its Gaussian stream or other components.
        proposals = random.Random(f"rich-personality:{seed}:{base['uuid']}")
        accepts = random.Random(f"history-conditioning:{seed}:{base['uuid']}:{digest(self.receipt)}")
        for attempt in range(1, self.max_proposals+1):
            z = [proposals.gauss(0, 1) for _ in range(5)]
            d = [mean[i]+sum(lower[i][j]*z[j] for j in range(i+1)) for i in range(5)]
            probability = link.probability(d)
            if accepts.random() < (probability if observed else 1-probability):
                receipt = {**self.receipt, **link.receipt(), "status": "conditioned_research",
                           "observed_history": parent["value"], "source_history_origin": parent["origin"],
                           "source_history_period": parent["reference_period"],
                           "probability_at_accepted_domains": probability,
                           "conditioning_cell": list(resolved), "proposals": attempt,
                           "fixed_record_sha256": fixed_hash,
                           "fraud_policy": "fixed subset; no further personality effect conditional on parent history"}
                profile = {**original, "version": VERSION,
                           "scores": {name: int(round(max(20, min(80, 50+10*v)))) for name, v in zip(TRAITS, d)},
                           "history_relationship": receipt,
                           "source_ids": list(dict.fromkeys(original["source_ids"] + [self.mapping["source_id"], self.receipt["effect_source"]])),
                           "model": "Occupation/domain Gaussian conditioned on fixed history through a calibrated, transported measurement likelihood"}
                return {"profile": profile, "receipt": receipt, "latent_domains": d}
        raise RuntimeError("History conditioning exhausted its proposal cap; no unchanged or typical-person fallback")
