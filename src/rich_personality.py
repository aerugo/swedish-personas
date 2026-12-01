"""Swedish adult Big Five model for the rich pipeline.

The ten age-by-reported-gender cells contain only survey-weighted moments, no
respondent records. A correlated normal draw is a model approximation; scores
are never presented as measurements of the fictional individual.
"""
import hashlib
import json
import math
import random
from pathlib import Path

VERSION = "rich-personality-piaac-0.1"
MODEL = Path(__file__).resolve().parents[1] / "research/rich_personas/personality/piaac_big_five_moments.json"
MODEL_SHA256 = "fd0fe1b92475b88af06c2363d3d9d82db26171441f3ff7b65f21825130040afb"
TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")
SOURCE_TRAITS = ("OPEM", "CONS", "EXTR", "AGRE", "EMOS")


def load_model(path=MODEL):
    path = Path(path)
    raw = path.read_bytes()
    if path == MODEL and MODEL_SHA256 and hashlib.sha256(raw).hexdigest() != MODEL_SHA256:
        raise ValueError("Frozen Swedish Big Five moments changed")
    model = json.loads(raw)
    if model.get("version") != "piaac-big-five-moments-0.1" or tuple(model.get("traits", ())) != SOURCE_TRAITS:
        raise ValueError("Unsupported Swedish Big Five moments")
    if set(model.get("cells", {})) != {f"{a}:{s}" for a in range(1, 6) for s in (1, 2)}:
        raise ValueError("Incomplete age/gender moment cells")
    return model


def age_cell(age):
    if type(age) is not int or age < 16:
        return None, None
    for code, maximum in ((1, 24), (2, 34), (3, 44), (4, 54), (5, 65)):
        if age <= maximum:
            return code, False
    return 5, True


def cholesky(matrix):
    if len(matrix) != 5 or any(len(row) != 5 for row in matrix):
        raise ValueError("Expected 5 by 5 covariance")
    out = [[0.0] * 5 for _ in range(5)]
    for i in range(5):
        for j in range(i + 1):
            residual = matrix[i][j] - sum(out[i][k] * out[j][k] for k in range(j))
            if i == j:
                if residual <= 0:
                    raise ValueError("Non-positive covariance")
                out[i][j] = math.sqrt(residual)
            else:
                out[i][j] = residual / out[j][j]
    return out


def sample(base, seed, model=None):
    """Return a numeric latent profile plus evidence and transport receipt.

    Under-16 people receive no unsupported adult Big Five numbers. For 66+
    the 55–65 cell is an explicitly marked modeled transport, not an observed
    older-adult distribution. Registered sex is a proxy for PIAAC reported sex.
    """
    age, transported = age_cell(base["age"])
    if age is None:
        return None
    model = model or load_model()
    sex = {"Man": 1, "Kvinna": 2}.get(base.get("sex"))
    if sex is None:
        raise ValueError("PIAAC binary survey-gender proxy not available for base sex")
    cell = model["cells"][f"{age}:{sex}"]
    # A separate ID-keyed stream cannot perturb demographics or other facts.
    scope = f"rich-personality:{seed}:{base['uuid']}"
    rng = random.Random(scope)
    z = [rng.gauss(0, 1) for _ in range(5)]
    lower = cholesky(cell["covariance"])
    scores_z = [cell["mean"][i] + sum(lower[i][j] * z[j] for j in range(i + 1)) for i in range(5)]
    # OECD EMOS is emotional stability; v3's neuroticism points the other way.
    scores_z[4] = -scores_z[4]
    scores = {trait: int(round(max(20, min(80, 50 + 10 * value))))
              for trait, value in zip(TRAITS, scores_z)}
    return {"version": VERSION, "scores": scores, "origin": "model_prior_assignment",
            "source_ids": [model["source_id"]], "source_year": model["source_year"],
            "population": "Swedish adults age 16–65 in PIAAC 2023",
            "age_cell": age, "source_reported_gender": sex,
            "age_transport": "55–65 proxy for older persona" if transported else None,
            "registered_sex_to_reported_gender_proxy": True,
            "model": "survey-weighted age/gender cell moments; multivariate normal approximation; T=50+10z, rounded/clipped 20–80",
            "rng_scope": scope,
            "interpretation": "Fictional latent tendency, not psychometric measurement of a person. No trait requires a prose mention. Volatility is not a separate measured facet."}


def source_metadata(model=None):
    model = model or load_model()
    return {"id": model["source_id"], "url": model["source_url"], "year": model["source_year"],
            "population": model["survey_scope"], "n": model["eligible_n"],
            "raw_sha256": model["source_sha256"], "limitations": model["limitations"]}


def assignment(profile):
    """One indivisible five-score constraint; it is not a five-item prose checklist."""
    if profile is None:
        return None
    return {"id": "personality_big_five", "label_sv": "Fem breda personlighetsdimensioner",
            "value": dict(profile["scores"]), "value_sv": None,
            "origin": profile["origin"], "unit": "person",
            "reference_period": "current modeled adult tendency; Swedish source 2023",
            "source_ids": list(profile["source_ids"]), "reference_year": profile["source_year"],
            "editable": False,
            "distribution": {"kind": "survey_weighted_multivariate_moment_model",
                             "conditioning": {"age_cell": profile["age_cell"],
                                              "source_reported_gender": profile["source_reported_gender"],
                                              "age_transport": profile["age_transport"],
                                              "registered_sex_proxy": True}},
            "notes": ["T-poäng relativt Sveriges vuxna 2023. Extraversion och samvetsgrannhet varierar; neuroticism är omvänd emotionell stabilitet. "
                      "Poängen är modellerade benägenheter hos en fiktiv person, inte kliniska omdömen eller uppmätta individvärden. "
                      "De fem talen är skrivbegränsningar, inte fem obligatoriska textämnen. "
                      "Separat volatilitet går inte att härleda ur Sveriges 15-frågeform.",
                      *( ["För person över 65 år används åldersgruppen 55–65 som uttryckligen modellerad proxy."]
                         if profile["age_transport"] else [])]}
