"""Ten BFAS aspects conditional on the existing Swedish five-domain draw.

The Swedish PIAAC file contains BFI-2-XS domains, not BFAS aspects. Swiss BFAS
correlations supply a *transported* conditional residual shape. In particular,
the resulting aspect scores are modeled fiction, not measured Swedish norms.
"""
import copy
import hashlib
import json
import math
import random
from pathlib import Path

from rich_personality import TRAITS as DOMAINS

VERSION = "rich-personality-bfas-0.2"
AGE_SCOPE_POLICY = "PIAAC domains: 16–65, labeled older proxy; Swiss BFAS: pooled 18+ covariance, explicit 16–17 extrapolation; no scores under 16"
MODEL = Path(__file__).resolve().parents[1] / "research/rich_personas/personality/swiss_bfas_aspect_model.json"
MODEL_SHA256 = "13e71bbccb5ea65119cfc5e58200ecd69c24aad709f7a4f4c34e603ba13c433e"
ASPECTS = ("compassion", "politeness", "industriousness", "orderliness",
           "assertiveness", "enthusiasm", "volatility", "withdrawal",
           "intellect", "openness")
DOMAIN_PAIRS = {"agreeableness": (0, 1), "conscientiousness": (2, 3),
                "extraversion": (4, 5), "neuroticism": (6, 7),
                "openness": (8, 9)}


def load_model(path=MODEL):
    path = Path(path)
    raw = path.read_bytes()
    if path == MODEL and MODEL_SHA256 and hashlib.sha256(raw).hexdigest() != MODEL_SHA256:
        raise ValueError("Frozen Swiss BFAS aspect table changed")
    model = json.loads(raw)
    if (model.get("version") != "swiss-bfas-ten-aspect-0.1" or
            tuple(model.get("aspects", ())) != ASPECTS or
            tuple(model.get("domain_order", ())) != tuple(DOMAIN_PAIRS)):
        raise ValueError("Unsupported BFAS aspect table")
    if len(model.get("standard_deviations", ())) != 10:
        raise ValueError("BFAS standard deviations missing")
    correlation_matrix(model)
    return model


def correlation_matrix(model):
    lower = model["correlations_lower_triangle"]
    if len(lower) != 10 or any(len(row) != i + 1 for i, row in enumerate(lower)):
        raise ValueError("BFAS correlation table must contain ten triangular rows")
    matrix = [[float(lower[max(i, j)][min(i, j)]) for j in range(10)] for i in range(10)]
    if any(abs(matrix[i][i] - 1) > 1e-9 for i in range(10)):
        raise ValueError("BFAS correlation diagonal must be one")
    cholesky(matrix)  # Reject transcription mistakes that destroy positive definiteness.
    return matrix


def cholesky(matrix):
    n = len(matrix)
    if not n or any(len(row) != n for row in matrix):
        raise ValueError("Expected a square matrix")
    result = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            rest = matrix[i][j] - sum(result[i][k] * result[j][k] for k in range(j))
            if i == j:
                if rest <= 1e-10:
                    raise ValueError("Non-positive BFAS covariance")
                result[i][j] = math.sqrt(rest)
            else:
                result[i][j] = rest / result[j][j]
    return result


def matvec(matrix, vector):
    return [sum(a * b for a, b in zip(row, vector)) for row in matrix]


def solve(matrix, vector):
    """Small Gaussian-elimination solve, with partial pivoting."""
    n = len(vector)
    work = [list(map(float, row)) + [float(vector[i])] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(work[row][col]))
        if abs(work[pivot][col]) < 1e-10:
            raise ValueError("Singular BFAS domain covariance")
        work[col], work[pivot] = work[pivot], work[col]
        divisor = work[col][col]
        work[col] = [v / divisor for v in work[col]]
        for row in range(n):
            if row != col:
                factor = work[row][col]
                work[row] = [a - factor * b for a, b in zip(work[row], work[col])]
    return [row[-1] for row in work]


def domain_matrix(model):
    """Standardized BFAS domain composites from two raw-scale aspect means."""
    sd = model["standard_deviations"]
    corr = correlation_matrix(model)
    rows = []
    for first, second in DOMAIN_PAIRS.values():
        denominator = math.sqrt(sd[first] ** 2 + sd[second] ** 2 +
                                2 * sd[first] * sd[second] * corr[first][second])
        row = [0.0] * 10
        row[first], row[second] = sd[first] / denominator, sd[second] / denominator
        rows.append(row)
    return rows


def conditional_aspects(domain_scores, scope, model=None):
    """Condition Swiss BFAS residuals on the Swedish five-domain T scores.

    This preserves each standardized BFAS domain composite exactly before
    rounding/clipping. We replace the Swiss composite distribution with PIAAC
    domains while retaining BFAS within-domain residual variation.
    """
    model = model or load_model()
    if set(domain_scores) != set(DOMAINS) or any(
            type(v) is not int or not 20 <= v <= 80 for v in domain_scores.values()):
        raise ValueError("Expected five modeled Swedish adult T scores")
    covariance = correlation_matrix(model)
    lower = cholesky(covariance)
    mapping = domain_matrix(model)
    rng = random.Random(scope)
    normal = [rng.gauss(0, 1) for _ in ASPECTS]
    initial = [sum(lower[i][j] * normal[j] for j in range(i + 1)) for i in range(10)]
    initial_domains = matvec(mapping, initial)
    target = [(domain_scores[name] - 50) / 10 for name in DOMAIN_PAIRS]
    # C = B R B^T; adjustment = R B^T C^-1 (target - B initial).
    rb = [[sum(covariance[i][k] * mapping[j][k] for k in range(10))
           for j in range(5)] for i in range(10)]
    domain_cov = [[sum(mapping[i][k] * rb[k][j] for k in range(10))
                   for j in range(5)] for i in range(5)]
    correction = solve(domain_cov, [a - b for a, b in zip(target, initial_domains)])
    aspects_z = [initial[i] + sum(rb[i][j] * correction[j] for j in range(5))
                 for i in range(10)]
    if max(abs(a - b) for a, b in zip(matvec(mapping, aspects_z), target)) > 1e-7:
        raise ValueError("BFAS composite failed Swedish domain calibration")
    scores = {name: int(round(max(20, min(80, 50 + 10 * value))))
              for name, value in zip(ASPECTS, aspects_z)}
    return scores


def sample(base, seed, broad_profile, model=None):
    if broad_profile is None:
        return None
    age = base["age"]
    if type(age) is not int or age < 16:
        raise ValueError("BFAS model requires an integer age of at least 16")
    scope = f"rich-personality-aspects:{seed}:{base['uuid']}"
    model = model or load_model()
    return {"version": VERSION,
            "scores": conditional_aspects(broad_profile["scores"], scope, model),
            "origin": "model_prior_assignment",
            "source_ids": [broad_profile["source_ids"][0], model["source_id"], model["bridge_source_id"]],
            "source_year": model["source_year"], "rng_scope": scope,
            "model": "Swedish PIAAC five-domain draw plus conditional Swiss BFAS aspect residuals",
            "bridge_assumption": model["assumption"],
            # Retain the legacy field: it describes only the domain source.
            "age_transport": broad_profile["age_transport"],
            "age_scope": {
                "persona_age": age,
                "domains": {"instrument": "BFI-2-XS", "source_age_min": 16,
                            "source_age_max": 65, "within_source_age_frame": age <= 65,
                            "age_cell": broad_profile["age_cell"],
                            "age_transport": broad_profile["age_transport"]},
                "aspects": {"instrument": "BFAS", "source_age_min": 18,
                            "source_population": model["population"],
                            "within_source_age_frame": age >= 18,
                            "age_conditioning": "pooled adult covariance; not age-specific norms",
                            "age_transport": ("Swiss adult 18+ covariance extrapolated to age 16–17; unvalidated modeling assumption"
                                              if age < 18 else None)}}}


def assignment(profile):
    if profile is None:
        return None
    return {"id": "personality_bfas_aspects", "label_sv": "Tio modellerade BFAS-aspekter",
            "value": dict(profile["scores"]), "value_sv": None,
            "origin": profile["origin"], "unit": "person",
            "reference_period": "current modeled tendency; Swedish source 2023; Swiss covariance 2025",
            "source_ids": list(profile["source_ids"]), "reference_year": profile["source_year"],
            "editable": False,
            "distribution": {"kind": "conditional_transported_bfas_covariance",
                             "conditioning": {"swedish_domains": "PIAAC BFI-2-XS modeled T scores",
                                              "bridge": "assumed standardized domain equality",
                                              "age_transport": profile["age_transport"],
                                              "age_scope": copy.deepcopy(profile["age_scope"])}},
            "notes": ["Tio aspekter är modellerade latenta möjligheter, inte uppmätta svenska normer eller ett personlighetsprov för individen.",
                      "Schweizisk BFAS-samvariation har förts över villkorat på de fem svenska PIAAC-domänerna. Instrumentkopplingen är ett uttryckligt modellantagande.",
                      "Ingen aspekt måste synas i porträttet eller avgöra yrke, tro, hälsa, brott eller en enskild händelse.",
                      *(["För 16–17-åringar extrapoleras schweizisk BFAS-samvariation för vuxna från 18 år. Detta är ett ovaliderat modellantagande; den svenska domänkällans ålderstäckning validerar inte denna extrapolering."]
                        if profile["age_scope"]["aspects"]["age_transport"] else [])]}
